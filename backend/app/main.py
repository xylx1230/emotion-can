"""FastAPI 入口 —— /api/chat、/api/open-can、/api/extract-memory"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import AsyncIterator, List, Optional, Union

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from .config import ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, ANTHROPIC_MODEL, HOST, IMAGE_DIR, MAX_IMAGE_BYTES, PORT
from .db import exec_write, fetch_all, init_db
from .llm_client import LLM_LOCK, llm_generate, llm_stream, vision_describe
from .prompts import (
    CHAT_USER_TEMPLATE,
    HABIT_TAG_SYSTEM,
    MEMORY_EXTRACT_SYSTEM,
    MEMORY_EXTRACT_USER_TEMPLATE,
    OPEN_CAN_USER_TEMPLATE,
    build_can_system,
)

app = FastAPI(title="情绪罐头 Backend")

logger = logging.getLogger("emotion_can")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup():
    await init_db()


def _today() -> str:
    d = datetime.now()
    return f"{d.year}-{d.month}-{d.day}"


def _now_hour() -> int:
    return datetime.now().hour


def _is_night() -> bool:
    h = _now_hour()
    return h >= 19 or h < 5


def _is_birthday(birthday: str) -> bool:
    if not birthday:
        return False
    try:
        today = datetime.now()
        bd = datetime.strptime(birthday, "%Y-%m-%d")
        return today.month == bd.month and today.day == bd.day
    except Exception:
        return False


def _sse(event: str, data: str) -> str:
    """RFC-compliant SSE data frame"""
    return f"event: {event}\ndata: {data}\n\n"


def _normalize_log_blocks(logs: Optional[list]) -> List[dict]:
    """兼容旧版 string[] logs 与新版 dict[]/LogBlockReq logs，统一归一化为块结构。"""
    out: List[dict] = []
    for item in logs or []:
        if not item:
            continue

        if isinstance(item, BaseModel):
            item = item.model_dump()

        if isinstance(item, dict):
            block_type = item.get("type")
            role = item.get("role")
            if block_type == "text":
                text = str(item.get("text", "")).strip()
                if text:
                    block = {"type": "text", "text": text}
                    if role:
                        block["role"] = str(role)
                    out.append(block)
            elif block_type == "image_path":
                path = str(item.get("path", "")).strip()
                if path:
                    block = {"type": "image_path", "path": path}
                    if role:
                        block["role"] = str(role)
                    out.append(block)
            continue

        # 兼容旧前端传来的纯字符串 logs
        if isinstance(item, str):
            s = item.strip()
            if not s:
                continue
            out.append({"type": "text", "text": s})
            continue

        # 兜底：任何其它类型都转成文本
        s = str(item).strip()
        if s:
            out.append({"type": "text", "text": s})
    return out


# =========================================================
# 上下文辅助
# =========================================================
async def _fetch_habits(user_id: str = "default") -> List[str]:
    rows = await fetch_all(
        "SELECT tag FROM habits WHERE user_id=? ORDER BY update_time DESC LIMIT 10",
        (user_id,),
    )
    return [r["tag"] for r in rows]


async def _fetch_profile() -> dict:
    """从数据库读取用户资料（目前前端通过 localStorage 管理，后端暂无 profile 表，
    这里返回空，后续如需可扩展）。"""
    return {"birthday": ""}


async def _collect_today_logs() -> List[dict]:
    """收集今日用户记录，返回混合块列表（文本或图片路径）。
    每个元素: {"type": "text", "text": str} 或 {"type": "image_path", "path": str}
    """
    rows = await fetch_all(
        "SELECT type,content,vision_desc FROM messages WHERE day=? AND role='user' AND is_archived=0 ORDER BY id ASC",
        (_today(),),
    )
    out: List[dict] = []
    for r in rows:
        if r["type"] == "text":
            out.append({"type": "text", "text": r["content"]})
        else:
            out.append({"type": "image_path", "path": r["content"]})
    return out


# =========================================================
# 1. /api/chat  —— 保存 + 流式回复
# =========================================================
@app.post("/api/chat")
async def api_chat(
    text: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
):
    if not text and image is None:
        raise HTTPException(400, "text 或 image 至少提供一个")

    day = _today()
    now = time.time()
    result: dict = {"day": day, "created_at": now}

    if text:
        mid = await exec_write(
            "INSERT INTO messages(day,role,type,content,created_at) VALUES(?,?,?,?,?)",
            (day, "user", "text", text, now),
        )
        result["text_id"] = mid

    if image is not None:
        raw = await image.read()
        size = len(raw)
        if size > MAX_IMAGE_BYTES:
            raise HTTPException(413, f"图片超过 2MB 限制（{size} bytes）")
        ext = Path(image.filename or "img").suffix.lower() or ".jpg"
        if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            ext = ".jpg"
        fname = f"{day}_{uuid.uuid4().hex}{ext}"
        fpath = IMAGE_DIR / fname
        with open(fpath, "wb") as f:
            f.write(raw)
        abs_path = str(fpath.resolve())

        try:
            desc = await vision_describe(abs_path)
        except Exception as e:
            desc = f"[vision_error:{type(e).__name__}]"

        mid = await exec_write(
            "INSERT INTO messages(day,role,type,content,vision_desc,created_at) "
            "VALUES(?,?,?,?,?,?)",
            (day, "user", "image", abs_path, desc, now),
        )
        result["image_id"] = mid
        result["image_path"] = abs_path
        result["vision_desc"] = desc

    result["sealed"] = True
    return result


class LLMConfigReq(BaseModel):
    apiKey: str
    baseUrl: str
    apiProtocol: str
    model: str


class LogBlockReq(BaseModel):
    type: str
    text: Optional[str] = None
    path: Optional[str] = None
    role: Optional[str] = None


LogInput = Union[str, LogBlockReq, dict]


class ChatStreamReq(BaseModel):
    user_msg: str
    logs: Optional[List[LogInput]] = None
    llm_config: Optional[LLMConfigReq] = None


async def _build_chat_logs_from_db() -> List[dict]:
    """从数据库读取今日完整对话，返回混合块列表。
    文本块: {"type": "text", "text": str, "role": "user"|"can"}
    图片块: {"type": "image_path", "path": str, "role": "user"}
    """
    rows = await fetch_all(
        "SELECT role,content,type,vision_desc FROM messages WHERE day=? AND is_archived=0 ORDER BY id ASC",
        (_today(),),
    )
    out: List[dict] = []
    for r in rows:
        if r["role"] == "user":
            if r["type"] == "text":
                out.append({"type": "text", "text": f"用户说：{r['content']}", "role": "user"})
            else:
                out.append({"type": "image_path", "path": r["content"], "role": "user"})
        elif r["role"] == "can":
            out.append({"type": "text", "text": f"罐罐说：{r['content']}", "role": "can"})
    return out


async def _chat_stream_generator(user_msg: str, logs: List[dict], llm_config: Optional[dict] = None) -> AsyncIterator[str]:
    """流式对话生成器：注入上下文 + habits + 生日 + 时间
    logs 格式: [{"type": "text", "text": str, "role": str}, {"type": "image_path", "path": str, "role": "user"}, ...]
    """
    profile = await _fetch_profile()
    habits = await _fetch_habits()

    system = build_can_system(
        is_birthday=_is_birthday(profile.get("birthday", "")),
        is_night=_is_night(),
        habits=habits,
        is_chat_mode=True,
    )

    # 将混合块列表拼装为文本 + 图片路径的多模态 prompt
    prompt_text_parts: List[str] = []
    prompt_image_paths: List[str] = []
    for block in logs:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            prompt_text_parts.append(block["text"])
        elif block.get("type") == "image_path":
            prompt_image_paths.append(block["path"])

    prompt_text = "\n".join(prompt_text_parts)
    prompt = CHAT_USER_TEMPLATE.format(
        logs=prompt_text,
        user_msg=user_msg,
    )

    model_name = (llm_config or {}).get('model') if llm_config else None
    logger.info("[chat-stream] system 长度: %d, prompt 长度: %d, model: %s", len(system), len(prompt), model_name or 'default')

    buf: list[str] = []
    try:
        stream_timeout = 90.0 if model_name and 'minimax' in str(model_name).lower() else 60.0
        async for ch in llm_stream(
            prompt,
            image_paths=prompt_image_paths,
            system=system,
            temperature=0.7,
            max_tokens=1024,
            llm_config=llm_config,
            timeout=stream_timeout,
        ):
            buf.append(ch)
            yield _sse("message", ch)
    except Exception as e:
        logger.warning("[chat-stream] 生成异常: %s: %r", type(e).__name__, e)
        yield _sse("error", str(type(e).__name__))
    finally:
        full = "".join(buf).strip()
        if full:
            try:
                await exec_write(
                    "INSERT INTO messages(day,role,type,content,created_at) VALUES(?,?,?,?,?)",
                    (_today(), "can", "text", full, time.time()),
                )
            except Exception as e:
                logger.error("[chat_save] failed: %s", e)
        yield _sse("done", "")


@app.post("/api/chat-stream")
async def api_chat_stream(req: ChatStreamReq):
    # 优先从数据库读取完整对话历史（多模态混合块）
    logs = await _build_chat_logs_from_db()
    if not logs:
        logs = [{"type": "text", "text": "用户说：（今天几乎没有留下文字）", "role": "user"}]

    llm_config = req.llm_config.model_dump() if req.llm_config else None

    return StreamingResponse(
        _chat_stream_generator(req.user_msg, logs, llm_config),
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# =========================================================
# 3. /api/open-can
# =========================================================
class OpenCanReq(BaseModel):
    logs: Optional[List[LogInput]] = None
    llm_config: Optional[LLMConfigReq] = None


async def _extract_habit_tag(day: str, logs: List[dict], llm_config: Optional[dict] = None):
    if not logs:
        return
    if LLM_LOCK.locked():
        logger.info("[habit_tag] skipped: LLM busy")
        return
    # 只取文本块拼装给 habit_tag 模型
    text_parts = [b["text"] for b in logs if isinstance(b, dict) and b.get("type") == "text"]
    joined = "\n".join(f"- {x}" for x in text_parts)
    try:
        raw = await llm_generate(
            f"用户今日记录：\n{joined}\n\n只输出 JSON：",
            system=HABIT_TAG_SYSTEM,
            temperature=0.3,
            max_tokens=80,
            llm_config=llm_config,
            timeout=30.0,
        )
        raw = raw.strip()
        match = re.search(r'(\{.*\})', raw, re.DOTALL)
        if match:
            raw = match.group(1)
        obj = json.loads(raw)
        tag = str(obj.get("tag", "")).strip()
        conf = float(obj.get("confidence", 0.0))
        if tag:
            await exec_write(
                "INSERT INTO habit_tags(day,tag,confidence,created_at) VALUES(?,?,?,?)",
                (day, tag, conf, time.time()),
            )
    except Exception as e:
        logger.warning("[habit_tag] failed: %s", e)


async def _open_can_stream_generator(logs: List[dict], llm_config: Optional[dict] = None) -> AsyncIterator[str]:
    """开罐流式生成器：注入上下文 + habits + habit_tags + 生日 + 时间
    logs 格式: [{"type": "text", "text": str}, {"type": "image_path", "path": str}, ...]
    """
    day = _today()
    profile = await _fetch_profile()
    habits = await _fetch_habits()

    # 获取当天行为标签
    today_tag_rows = await fetch_all("SELECT tag FROM habit_tags WHERE day=?", (day,))
    today_habit_tag = today_tag_rows[0]["tag"] if today_tag_rows else ""

    system = build_can_system(
        is_birthday=_is_birthday(profile.get("birthday", "")),
        is_night=_is_night(),
        habits=habits,
        today_habit_tag=today_habit_tag,
        is_chat_mode=False,
    )

    # 将混合块列表拼装为文本 + 图片路径的多模态 prompt
    prompt_text_parts: List[str] = []
    prompt_image_paths: List[str] = []
    for block in logs:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            prompt_text_parts.append(block["text"])
        elif block.get("type") == "image_path":
            prompt_image_paths.append(block["path"])

    prompt_text = "\n".join(f"- {x}" for x in prompt_text_parts)
    prompt = OPEN_CAN_USER_TEMPLATE.format(logs=prompt_text)

    model_name = (llm_config or {}).get('model') if llm_config else None
    logger.info("[open-can] 开始生成，日志条数: %d, habits: %d", len(logs), len(habits))
    logger.info("[open-can] system 长度: %d, prompt 长度: %d, model: %s", len(system), len(prompt), model_name or 'default')

    buf: list[str] = []
    try:
        stream_timeout = 90.0 if model_name and 'minimax' in str(model_name).lower() else 60.0
        async for ch in llm_stream(
            prompt,
            image_paths=prompt_image_paths,
            system=system,
            temperature=0.8,
            max_tokens=1024,
            llm_config=llm_config,
            timeout=stream_timeout,
        ):
            buf.append(ch)
            logger.debug("[open-can] 收到字符: %r", ch)
            yield _sse("message", ch)
    except Exception as e:
        logger.warning("[open-can] 生成异常: %s: %r", type(e).__name__, e)
        yield _sse("error", str(type(e).__name__))
    finally:
        full = "".join(buf).strip()
        logger.info("[open-can] 生成完成，总长度: %d", len(full))
        if full:
            try:
                await exec_write(
                    "INSERT INTO night_logs(day,content,created_at) VALUES(?,?,?)",
                    (day, full, time.time()),
                )
            except Exception as e:
                logger.error("[night_logs] save failed: %s", e)
        yield _sse("done", "")


@app.post("/api/open-can")
async def api_open_can(req: OpenCanReq, background: BackgroundTasks):
    raw_logs = req.logs if req.logs is not None else await _collect_today_logs()
    logs = _normalize_log_blocks(raw_logs)
    if not logs:
        logs = [{"type": "text", "text": "（今天几乎没有留下文字）"}]

    day = _today()
    llm_config = req.llm_config.model_dump() if req.llm_config else None

    # 响应完成后静默触发长期记忆任务
    background.add_task(_extract_habit_tag, day, logs, llm_config)

    return StreamingResponse(
        _open_can_stream_generator(logs, llm_config),
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# =========================================================
# 4. /api/extract-memory  —— 长效记忆提取
# =========================================================
class ExtractMemoryReq(BaseModel):
    logs: Optional[List[LogInput]] = None
    llm_config: Optional[LLMConfigReq] = None


class LLMTestReq(BaseModel):
    apiKey: str
    baseUrl: str
    apiProtocol: str
    model: str


@app.post("/api/extract-memory")
async def api_extract_memory(req: ExtractMemoryReq):
    """
    读取当天对话，提取 1-3 个关键记忆标签，存入 habits 表。
    受全局防爆锁保护。
    """
    raw_logs = req.logs if req.logs is not None else await _collect_today_logs()
    logs = _normalize_log_blocks(raw_logs)
    if not logs:
        return {"tags": []}

    # 只取文本块拼装给记忆提取模型
    text_parts = [b["text"] for b in logs if isinstance(b, dict) and b.get("type") == "text"]
    joined = "\n".join(f"- {x}" for x in text_parts)
    prompt = MEMORY_EXTRACT_USER_TEMPLATE.format(logs=joined)

    llm_config = req.llm_config.model_dump() if req.llm_config else None

    if LLM_LOCK.locked():
        logger.info("[extract-memory] skipped: LLM busy")
        return {"tags": []}

    try:
        raw = await llm_generate(
            prompt,
            system=MEMORY_EXTRACT_SYSTEM,
            temperature=0.5,
            max_tokens=120,
            llm_config=llm_config,
            timeout=20.0,
        )
    except Exception as e:
        raise HTTPException(502, f"llm error: {e}")

    # 解析 JSON 数组
    s = raw.strip()
    match = re.search(r'(\[.*\])', s, re.DOTALL)
    if match:
        s = match.group(1)
    tags: List[str] = []
    try:
        tags = json.loads(s)
        if not isinstance(tags, list):
            tags = []
    except json.JSONDecodeError:
        tags = []

    # 入库（去重：存在则更新时间，不存在则插入）
    now = time.time()
    for tag in tags[:3]:
        tag = str(tag).strip()
        if not tag:
            continue
        rows = await fetch_all("SELECT id FROM habits WHERE user_id=? AND tag=?", ("default", tag))
        if rows:
            await exec_write("UPDATE habits SET update_time=? WHERE id=?", (now, rows[0]["id"]))
        else:
            await exec_write(
                "INSERT INTO habits(user_id,tag,update_time) VALUES(?,?,?)",
                ("default", tag, now),
            )

    return {"tags": tags[:3]}


# =========================================================
# 5. /api/clear-today  —— 清空今日临时日志
# =========================================================
@app.post("/api/clear-today")
async def api_clear_today():
    day = _today()
    await exec_write("UPDATE messages SET is_archived=1 WHERE day=?", (day,))
    await exec_write("UPDATE night_logs SET is_archived=1 WHERE day=?", (day,))
    return {"ok": True}


# =========================================================
# 调试 / 健康检查
# =========================================================
@app.get("/api/health")
async def health():
    return {"ok": True, "time": time.time()}


@app.post("/api/test-llm")
async def api_test_llm(req: LLMTestReq):
    api_key = (req.apiKey or '').strip() or ANTHROPIC_API_KEY
    base_url = (req.baseUrl or '').strip().rstrip('/') or ANTHROPIC_BASE_URL
    model = (req.model or '').strip() or ANTHROPIC_MODEL
    protocol = (req.apiProtocol or 'anthropic').strip().lower()

    if protocol != 'anthropic':
        raise HTTPException(400, '当前仅支持 anthropic 协议测试')

    payload = {
        'model': model,
        'max_tokens': 16,
        'temperature': 0,
        'stream': False,
        'messages': [
            {
                'role': 'user',
                'content': [
                    {
                        'type': 'text',
                        'text': 'hi',
                    }
                ],
            }
        ],
    }

    headers = {
        'x-api-key': api_key,
        'anthropic-version': '2023-06-01',
        'content-type': 'application/json',
        'accept': 'application/json',
    }

    logger.info('[test-llm] 测试模型: %s, base_url: %s, protocol: %s', model, base_url, protocol)

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=8.0, read=12.0, write=12.0, pool=5.0)) as client:
            res = await client.post(f'{base_url}/messages', headers=headers, json=payload)
            logger.info('[test-llm] 响应状态: %d', res.status_code)
            if res.status_code >= 400:
                detail = res.text[:300] if res.text else f'HTTP {res.status_code}'
                raise HTTPException(res.status_code, f'模型连接失败：{detail}')
            data = res.json()
            content = data.get('content', []) or []
            has_text = any(isinstance(block, dict) and block.get('type') == 'text' for block in content)
            if not isinstance(content, list):
                raise HTTPException(502, '模型连接失败：返回 content 结构异常')
            return {
                'ok': True,
                'model': model,
                'message': '连接成功' if has_text or isinstance(content, list) else '已连通',
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error('[test-llm] 测试异常: %s', e)
        raise HTTPException(502, f'模型连接失败：{e}')


@app.get("/api/today")
async def today_logs():
    rows = await fetch_all(
        "SELECT id,role,type,content,vision_desc,created_at FROM messages WHERE day=? ORDER BY id ASC",
        (_today(),),
    )
    tags = await fetch_all(
        "SELECT tag,confidence,created_at FROM habit_tags WHERE day=? ORDER BY id DESC",
        (_today(),),
    )
    habits = await fetch_all(
        "SELECT tag,update_time FROM habits ORDER BY update_time DESC LIMIT 10",
    )
    return {"day": _today(), "messages": rows, "habit_tags": tags, "habits": habits}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=HOST, port=PORT, reload=False)
