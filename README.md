# ⚖️ 法智 — 法律顾问智能体

基于 **LangGraph + LLM + FAISS** 的多法律领域智能问答系统，支持任意 OpenAI 兼容接口。

## 架构概览

```
用户交互层    →  Web UI（FastAPI 内嵌聊天界面 + 法条卡片组件）
Agent 核心层  →  意图识别 + 领域路由 + 检索增强生成（LangGraph 工作流）
模型抽象层    →  统一 LLM 调用接口，切换模型无需改代码
知识检索层    →  多法律向量库（FAISS + 按法条分割 + 结构化输出）
推理生成层    →  LLM + 法条引用 + 免责声明
```

**工作流**: `意图识别 → 领域路由 → 多库检索 → 结构化生成`

## 核心特性

- 🔍 **意图识别**：LLM 自动判断用户问题所属法律领域（民法/刑法/劳动法/公司法/行政法）
- 📚 **多法律库**：按领域路由 FAISS 向量检索，每条法条独立索引
- 📜 **法条卡片**：检索结果以可展开卡片形式展示，点击查看法条原文（不再只靠正则高亮）
- 🔌 **模型可换**：通用 OpenAI 兼容接口，改 `.env` 即可切换 DeepSeek / OpenAI / 本地模型
- 📝 **引用溯源**：回答标注法条来源（《民法典》第X条）
- 🛡️ **安全边界**：五段式结构化输出 + 强制免责声明
- 💬 **多轮对话**：LangGraph MemorySaver checkpoint 支持上下文记忆
- 🎨 **聊天界面**：现代化 Web UI，领域标签 + 法条卡片 + 引用高亮
- 🐳 **容器化**：Dockerfile 多阶段构建，开箱即用

## 快速启动

### 环境要求

- Python 3.10+
- API Key（DeepSeek 或任意 OpenAI 兼容接口）

### 安装

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境
cp .env.example .env
# 编辑 .env，填入你的 API Key（以及想用的模型和地址）

# 3. 构建法律向量库（首次使用）
python knowledge/build_index.py

# 4. 启动服务
python main.py
```

访问 http://localhost:8000

### 模型配置

`.env` 中设置三个变量即可切换任意模型：

```bash
# DeepSeek（默认）
LLM_API_KEY=sk-your-key
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-v4-pro

# OpenAI
# LLM_BASE_URL=https://api.openai.com/v1
# LLM_MODEL=gpt-4o

# 本地 vLLM / Ollama
# LLM_BASE_URL=http://localhost:8000/v1
# LLM_MODEL=qwen2.5-7b
```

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
├── main.py                  # 入口文件
├── app.py                   # FastAPI 路由 + 应用生命周期
├── web_ui.py                # 聊天界面 HTML 模板（含法条卡片组件）
├── config.py                # 配置管理（LLM / Embedding / 领域）
├── requirements.txt         # 依赖清单
├── .env.example             # 环境变量模板
├── langgraph.json           # LangGraph Studio 调试配置
├── Dockerfile               # 容器化部署
├── .dockerignore
├── agent/                   # Agent 核心
│   ├── agent.py             # 工作流封装（build + compile 入口）
│   ├── graph.py             # AgentState 状态定义
│   ├── nodes.py             # 意图识别 / 检索 / 生成节点
│   ├── model.py             # 统一 LLM 调用接口
│   ├── prompts.py           # 三层 Prompt 模板
│   └── tools.py             # 法条分割 + 多库检索器
├── knowledge/               # 知识库
│   ├── build_index.py       # 向量库构建脚本
│   ├── laws/                # 法律原文（TXT）
│   └── indexes/             # FAISS 索引文件（.faiss + .pkl）
└── README.md
```

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 聊天界面 |
| `/ask` | POST | 法律问答（`{"query":"...", "session_id":"..."}`），响应含结构化法条数据 |
| `/new_session` | POST | 生成新会话 ID |
| `/health` | GET | 健康检查 + 已加载领域列表 |

### `/ask` 响应示例

```json
{
  "answer": "【问题分析】……",
  "domain": "civil",
  "domain_label": "中华人民共和国民法典",
  "articles": ["第一千零六十二条", "第一千零六十三条"],
  "articles_detail": [
    {
      "law_name": "中华人民共和国民法典",
      "article": "第一千零六十二条",
      "content": "夫妻在婚姻关系存续期间所得的下列财产，为夫妻的共同财产……"
    }
  ],
  "session_id": "a1b2c3d4"
}
```

`articles_detail` 为结构化法条数据，前端自动渲染为可展开的法条卡片。

## 技术栈

| 组件 | 技术 |
|------|------|
| Agent 框架 | LangGraph |
| LLM | DeepSeek / OpenAI / 任意 OpenAI 兼容接口 |
| 向量检索 | FAISS |
| Embedding | sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2) |
| Web 框架 | FastAPI |
| 文本分割 | 正则按"第X条"分割 |
| 部署 | Docker 多阶段构建 |

## Prompt 体系

三层 Prompt 分离设计：

1. **意图识别 Prompt**：强制 JSON 输出 `{domain, reason, keywords}`
2. **系统角色 Prompt**：定义「法智」身份、能力边界、五段式回答规范
3. **检索增强 Prompt**：组装法条 + 用户问题，生成最终回答

## 可视化调试

```bash
langgraph dev --host 0.0.0.0 --port 2024
# 浏览器打开 LangGraph Studio 查看工作流执行轨迹
```

## Docker 部署

```bash
docker build -t fazhi .
docker run -p 8000:8000 -e LLM_API_KEY=sk-your-key fazhi
```

## 许可

本项目为个人作品，仅供学习交流使用。未经作者授权，禁止用于商业用途。
