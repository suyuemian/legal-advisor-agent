# ⚖️ 法智 — 法律顾问智能体

基于 **LangGraph + DeepSeek + FAISS** 的多法律领域智能问答系统。

## 架构概览

```
用户交互层    →  Web UI（FastAPI 内嵌聊天界面）
Agent 核心层  →  意图识别 + 领域路由 + 多步推理（LangGraph 工作流）
知识检索层    →  多法律向量库（FAISS + 按法条分割）
推理生成层    →  DeepSeek LLM + 法条引用 + 免责声明
```

**工作流**: `意图识别 → 领域路由 → 多库检索 → 结构化生成`

## 核心特性

- 🔍 **意图识别**：LLM 自动判断用户问题所属法律领域（民法/刑法/劳动法/公司法/行政法）
- 📚 **多法律库**：按领域路由 FAISS 向量检索，每条法条独立索引
- 📝 **引用溯源**：回答标注法条来源（《民法典》第X条）
- 🛡️ **安全边界**：五段式结构化输出 + 强制免责声明
- 💬 **多轮对话**：LangGraph MemorySaver checkpoint 支持上下文记忆
- 🎨 **聊天界面**：现代化 Web UI，领域标签 + 引用高亮

## 快速启动

### 环境要求
- Python 3.10+
- DeepSeek API Key

### 安装

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key（可选，默认使用内置 Key）
set DEEPSEEK_API_KEY=your_key_here

# 3. 构建法律向量库
python knowledge/build_index.py --law civil

# 4. 启动服务
python main.py
```

访问 http://localhost:8000

### 构建更多法律库

```bash
# 查看可构建的法律领域
python knowledge/build_index.py --list

# 构建全部已有法律的索引
python knowledge/build_index.py

# 添加新法律
# 1. 将法律 PDF 放入 knowledge/laws/
# 2. 在 config.py 的 DOMAIN_CONFIG 中添加配置
# 3. 运行 python knowledge/build_index.py --law <domain>
```

## 项目结构

```
legal-advisor-agent/
├── main.py                  # FastAPI 入口 + Web UI
├── config.py                # 配置管理
├── requirements.txt         # 依赖清单
├── agent/                   # Agent 核心
│   ├── graph.py             # LangGraph 工作流定义
│   ├── nodes.py             # 意图识别/检索/生成节点
│   ├── prompts.py           # 三层 Prompt 模板
│   └── tools.py             # 法条分割 + 多库检索器
├── knowledge/               # 知识库
│   ├── build_index.py       # 向量库构建脚本
│   ├── laws/                # 法律原文（PDF/TXT）
│   └── indexes/             # FAISS 索引文件
└── README.md
```

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 聊天界面 |
| `/ask` | POST | 法律问答（`{"query":"...", "session_id":"..."}`） |
| `/new_session` | POST | 生成新会话 ID |
| `/health` | GET | 健康检查 |

## 技术栈

| 组件 | 技术 |
|------|------|
| Agent 框架 | LangGraph |
| LLM | DeepSeek (deepseek-chat) |
| 向量检索 | FAISS |
| Embedding | sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2) |
| Web 框架 | FastAPI |
| 文本分割 | 正则按"第X条"分割 |

## Prompt 体系

三层 Prompt 分离设计：

1. **意图识别 Prompt**：强制 JSON 输出 `{domain, reason, keywords}`
2. **系统角色 Prompt**：定义「法智」身份、能力边界、五段式回答规范
3. **检索增强 Prompt**：组装法条 + 用户问题，生成最终回答


## 许可

本项目为个人作品，仅供学习交流使用。未经作者授权，禁止用于商业用途。
