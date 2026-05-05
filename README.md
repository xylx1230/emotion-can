<h1 align="center">🫙 情绪罐头 / Emotion Can</h1>

<p align="center">
  <strong>一个有仪式感的 AI 情绪陪伴系统</strong><br/>
  <em>A ritual-based AI companion for your daily emotions</em>
</p>

<p align="center">
  <a href="#中文">中文</a> · <a href="#english">English</a>
</p>

---

> **白天记录情绪 → 夜晚开罐回收 → 罐罐越来越懂你**  
> Record your emotions by day → Open the can at night → The can learns who you are

## 📷 Screenshots / 截图

<p align="center">
  <img src="docs/screenshots/open-can.jpg" width="200" alt="开罐页" />
  <img src="docs/screenshots/chat01.jpg" width="200" alt="聊天页" />
  <img src="docs/screenshots/chat02.jpg" width="200" alt="聊天页" />
  <img src="docs/screenshots/coin.jpg" width="200" alt="抛硬币" />
  <img src="docs/screenshots/settings.jpg" width="200" alt="设置页" />
</p>

---

# 中文

## ✨ 功能亮点

| 功能 | 说明 |
|------|------|
|  随时记录 | 文字 + 图片多模态记录，白天随时往罐头里丢情绪 |
|  开罐仪式 | 每晚点击开罐，罐罐用温暖的文字为你总结一天 |
|  持续陪伴 | 开罐后进入聊天模式，罐罐会记住你说过的话 |
|  长期记忆 | 自动提取记忆标签，罐罐会随着时间越来越懂你 |
|  抛硬币决策 | 极简黑白灰 3D 硬币，纠结时帮你做选择 |
|  拍照记录 | 微信级多选相册 + 全屏自定义相机 |
|  随时换脑 | 支持本地配置任意 LLM API（Anthropic 协议），随时切换模型 |
|  移动端原生体验 | 刘海屏适配、键盘贴底、物理返回键、大点击热区 |

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | Vue 3 + TypeScript + Vite |
| 状态管理 | Pinia |
| 路由 | Vue Router |
| 样式 | Tailwind CSS |
| 移动端适配 | Capacitor (Keyboard / App / Preferences) |
| 后端框架 | FastAPI (Python) |
| 数据库 | SQLite (aiosqlite) |
| AI 协议 | Anthropic Messages API (SSE 流式) |
| HTTP 客户端 | httpx |
| 图片压缩 | browser-image-compression |

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/XYLX1230/emotion-can.git
cd emotion-can
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入你的大模型 API Key 和其他配置：

```env
# 前端
VITE_API_BASE_URL=http://localhost:8000
VITE_DEFAULT_LLM_API_KEY=sk-xxxxxxxxxxxxxxxx
VITE_DEFAULT_LLM_BASE_URL=https://api.example.com/v1
VITE_DEFAULT_LLM_MODEL=claude-sonnet-4-20250514

# 后端
ANTHROPIC_API_KEY=sk-xxxxxxxxxxxxxxxx
ANTHROPIC_BASE_URL=https://api.example.com/v1
ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

> 💡 本项目支持任何兼容 Anthropic Messages API 的大模型服务。

### 3. 启动后端

```bash
cd backend
pip install -r requirements.txt
python run.py
```

后端默认监听 `http://localhost:8000`。

### 4. 启动前端

```bash
# 回到项目根目录
npm install
npm run dev
```

前端默认运行在 `http://localhost:5173`。

### 5. 打开浏览器

访问 `http://localhost:5173`，开始使用。

## 📂 项目结构

```
emotion-can/
├── .env.example              # 环境变量模板
├── .gitignore
├── README.md
├── LICENSE
├── package.json
├── vite.config.ts
├── index.html
├── docs/
│   └── screenshots/          # 截图
├── src/
│   ├── main.ts
│   ├── api/                  # API 调用封装
│   ├── components/           # 通用组件（相机、滚轮选择器等）
│   ├── config/               # 网络配置
│   ├── router/               # 路由
│   ├── stores/               # Pinia 状态管理
│   └── views/                # 页面视图
│       ├── ChatView.vue      # 聊天页
│       ├── OpenCanView.vue   # 开罐页
│       ├── HistoryView.vue   # 开罐记录
│       └── CoinFlipView.vue  # 抛硬币
└── backend/
    ├── run.py                # 启动入口
    ├── requirements.txt      # Python 依赖
    └── app/
        ├── main.py           # FastAPI 入口 + 路由
        ├── config.py         # 配置（路径、API Key）
        ├── db.py             # SQLite 数据库
        ├── llm_client.py     # 大模型客户端
        └── prompts.py        # 系统 Prompt
```

## 💡 设计理念

情绪罐头不是另一个 ChatGPT 套壳。

它是一个有**仪式感**的个人情绪系统：

- **记录不是目的，被看见才是。** 每一条情绪都值得被认真对待。
- **开罐不是冰冷的总结，而是温柔的陪伴。** 罐罐有自己的人格，会记住你、理解你。
- **时间会让陪伴更有温度。** 随着记忆积累，罐罐会越来越懂你。
- **工具应该有温度。** 抛硬币、拍照、开罐——每个功能都带着生活气息。

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

# English

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📝 Record Anytime | Text + image multimodal input; drop your emotions into the can throughout the day |
| 🫙 Open the Can | Tap to open at night; the can summarizes your day with warm, personal words |
| 💬 Continuous Chat | After opening, enter chat mode; the can remembers what you've said |
| 🧠 Long-term Memory | Automatic memory tag extraction; the can learns who you are over time |
| 🪙 Coin Flip | Minimalist black & white 3D coin for when you can't decide |
| 📸 Photo Input | WeChat-style multi-select gallery + fullscreen custom camera |
| ⚙️ Swap Brains | Configure any LLM API (Anthropic protocol) locally; switch models anytime |
| 📱 Native Mobile Feel | Notch adaptation, keyboard-aware input, back button handling, large tap targets |

## 🛠 Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Vue 3 + TypeScript + Vite |
| State | Pinia |
| Routing | Vue Router |
| Styling | Tailwind CSS |
| Mobile | Capacitor (Keyboard / App / Preferences) |
| Backend | FastAPI (Python) |
| Database | SQLite (aiosqlite) |
| AI Protocol | Anthropic Messages API (SSE streaming) |
| HTTP | httpx |
| Image Compression | browser-image-compression |

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/XYLX1230/emotion-can.git
cd emotion-can

# 2. Configure
cp .env.example .env
# Edit .env with your API key and model settings

# 3. Start backend
cd backend
pip install -r requirements.txt
python run.py

# 4. Start frontend (new terminal)
npm install
npm run dev

# 5. Open http://localhost:5173
```

## 💡 Philosophy

Emotion Can is not another ChatGPT wrapper.

It's a **ritual-based** personal emotion system:

- **Recording isn't the goal — being seen is.** Every emotion deserves to be taken seriously.
- **Opening the can isn't a cold summary — it's warm companionship.** The can has its own personality and grows to understand you.
- **Time makes companionship warmer.** As memories accumulate, the can becomes more attuned to who you are.
- **Tools should have warmth.** Coin flips, photos, opening the can — every feature carries a touch of life.

## 📄 License

This project is licensed under the [MIT License](LICENSE).
