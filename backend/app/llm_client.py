"""Anthropic API 客户端 + 全局串行锁
替换原有 Ollama 调用逻辑。
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import mimetypes
from pathlib import Path
from typing import AsyncIterator, List, Optional

import httpx

logger = logging.getLogger("emotion_can.llm")


STREAM_TIMEOUT = httpx.Timeout(60.0, connect=8.0, read=60.0, write=20.0, pool=10.0)
GENERATE_TIMEOUT = httpx.Timeout(45.0, connect=8.0, read=45.0, write=20.0, pool=10.0)

from .config import (
    ANTHROPIC_API_KEY,
    ANTHROPIC_BASE_URL,
    ANTHROPIC_MODEL,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
)

LLM_LOCK = asyncio.Lock()


def _normalize_llm_config(llm_config: Optional[dict] = None) -> dict:
    cfg = llm_config or {}
    return {
        "api_key": str(cfg.get("apiKey") or cfg.get("api_key") or ANTHROPIC_API_KEY).strip(),
        "base_url": str(cfg.get("baseUrl") or cfg.get("base_url") or ANTHROPIC_BASE_URL).strip().rstrip('/'),
        "model": str(cfg.get("model") or ANTHROPIC_MODEL).strip(),
        "api_protocol": str(cfg.get("apiProtocol") or cfg.get("api_protocol") or "anthropic").strip().lower(),
    }


def _headers(llm_config: Optional[dict] = None) -> dict:
    cfg = _normalize_llm_config(llm_config)
    return {
        "x-api-key": cfg["api_key"],
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
        "accept": "application/json",
    }


def _stream_headers(llm_config: Optional[dict] = None) -> dict:
    h = _headers(llm_config).copy()
    h["accept"] = "text/event-stream"
    return h


def _image_to_base64_block(path: str) -> Optional[dict]:
    """读取本地图片并转为 Anthropic 多模态 image block。"""
    try:
        p = Path(path)
        if not p.exists():
            return None
        data = p.read_bytes()
        if not data:
            return None
        media_type = mimetypes.guess_type(str(p))[0] or "image/jpeg"
        # Anthropic 只支持 image/jpeg, image/png, image/gif, image/webp
        if media_type not in {"image/jpeg", "image/png", "image/gif", "image/webp"}:
            media_type = "image/jpeg"
        b64 = base64.b64encode(data).decode("utf-8")
        return {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": b64,
            },
        }
    except Exception:
        return None


def _build_payload(
    prompt: str,
    *,
    image_paths: Optional[List[str]] = None,
    system: Optional[str] = None,
    model: str = ANTHROPIC_MODEL,
    max_tokens: int = LLM_MAX_TOKENS,
    temperature: float = LLM_TEMPERATURE,
    stream: bool = False,
    llm_config: Optional[dict] = None,
) -> dict:
    cfg = _normalize_llm_config(llm_config)

    # 组装多模态 content：先图片，后文本
    content: List[dict] = []
    for img_path in (image_paths or []):
        block = _image_to_base64_block(img_path)
        if block:
            content.append(block)
    content.append({"type": "text", "text": prompt})

    payload = {
        "model": cfg["model"] or model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [
            {
                "role": "user",
                "content": content,
            }
        ],
        "stream": stream,
    }
    if system:
        payload["system"] = system
    return payload


async def llm_generate(
    prompt: str,
    *,
    image_paths: Optional[List[str]] = None,
    system: Optional[str] = None,
    model: str = ANTHROPIC_MODEL,
    max_tokens: int = LLM_MAX_TOKENS,
    temperature: float = LLM_TEMPERATURE,
    timeout: float = 45.0,
    llm_config: Optional[dict] = None,
) -> str:
    cfg = _normalize_llm_config(llm_config)
    payload = _build_payload(
        prompt,
        image_paths=image_paths,
        system=system,
        model=cfg["model"] or model,
        max_tokens=max_tokens,
        temperature=temperature,
        stream=False,
        llm_config=cfg,
    )
    client_timeout = timeout if isinstance(timeout, httpx.Timeout) else GENERATE_TIMEOUT
    async with LLM_LOCK:
        async with httpx.AsyncClient(timeout=client_timeout) as client:
            r = await client.post(
                f"{cfg['base_url']}/messages",
                headers=_headers(cfg),
                json=payload,
            )
            r.raise_for_status()
            data = r.json()
            parts: list[str] = []
            for block in data.get("content", []) or []:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block.get("text", ""))
            return "".join(parts).strip()


async def llm_stream(
    prompt: str,
    *,
    image_paths: Optional[List[str]] = None,
    system: Optional[str] = None,
    model: str = ANTHROPIC_MODEL,
    max_tokens: int = LLM_MAX_TOKENS,
    temperature: float = LLM_TEMPERATURE,
    timeout: float = 60.0,
    llm_config: Optional[dict] = None,
) -> AsyncIterator[str]:
    cfg = _normalize_llm_config(llm_config)
    payload = _build_payload(
        prompt,
        image_paths=image_paths,
        system=system,
        model=cfg["model"] or model,
        max_tokens=max_tokens,
        temperature=temperature,
        stream=True,
        llm_config=cfg,
    )
    logger.info("[llm_stream] 请求模型: %s, max_tokens: %d, system长度: %d, prompt长度: %d", cfg['model'] or model, max_tokens, len(system) if system else 0, len(prompt))
    client_timeout = timeout if isinstance(timeout, httpx.Timeout) else STREAM_TIMEOUT
    async with LLM_LOCK:
        async with httpx.AsyncClient(timeout=client_timeout) as client:
            async with client.stream(
                "POST",
                f"{cfg['base_url']}/messages",
                headers=_stream_headers(cfg),
                json=payload,
            ) as resp:
                logger.info("[llm_stream] 响应状态: %d", resp.status_code)
                resp.raise_for_status()
                received_any_line = False
                async for line in resp.aiter_lines():
                    received_any_line = True
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if raw == "[DONE]":
                        break
                    try:
                        chunk = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    ctype = chunk.get("type")
                    text = ""

                    # Anthropic 标准流：content_block_delta / delta.text
                    if ctype == "content_block_delta":
                        delta = chunk.get("delta") or {}
                        text = delta.get("text") or delta.get("content") or ""

                    # 部分 Anthropic 兼容层会直接给 text/content
                    elif isinstance(chunk.get("text"), str):
                        text = chunk.get("text") or ""
                    elif isinstance(chunk.get("content"), str):
                        text = chunk.get("content") or ""

                    # OpenAI 兼容流：choices[0].delta.content
                    elif isinstance(chunk.get("choices"), list) and chunk["choices"]:
                        delta = chunk["choices"][0].get("delta") or {}
                        message = chunk["choices"][0].get("message") or {}
                        text = delta.get("content") or message.get("content") or ""

                    elif ctype in {"message_stop", "content_block_stop", "message_start", "content_block_start", "message_delta", "ping"}:
                        continue
                    elif ctype == "error":
                        err = chunk.get("error") or {}
                        logger.warning("[llm_stream] API 错误: %s", err)
                        raise RuntimeError(err.get("message") or "anthropic stream error")
                    else:
                        logger.debug("[llm_stream] 未识别流事件: %s", chunk)

                    if text:
                        logger.debug("[llm_stream] yield: %r", text)
                        yield text

                if not received_any_line:
                    raise RuntimeError("上游已连接但未返回任何流事件")
                logger.info("[llm_stream] 流结束，是否收到事件: %s", received_any_line)


async def vision_describe(path: str) -> str:
    """临时图片描述兜底。
    由于当前迁移目标仅要求文本模型 API，先返回稳定文本，避免破坏前端上传链路。
    后续若接入支持视觉的 Anthropic 兼容模型，可在此扩展。
    """
    p = Path(path)
    return f"用户上传了一张图片（文件名：{p.name}）"