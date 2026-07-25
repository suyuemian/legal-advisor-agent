"""
法智 Legal Advisor Agent — FastAPI 应用与路由

提供如下端点：
    GET  /            聊天界面
    POST /ask         法律问答（支持多轮对话）
    POST /new_session 生成新会话 ID
    GET  /health      健康检查
"""
import uuid
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

# ⚠️ 网络配置必须在 agent 模块导入之前调用
from config import setup_network
setup_network()

from config import DOMAIN_CONFIG
from agent.tools import retriever
from web_ui import HTML_TEMPLATE

logger = logging.getLogger(__name__)


# ==================== Models ====================

class AskRequest(BaseModel):
    query: str
    session_id: str = "default"


class AgentResponse(BaseModel):
    answer: str
    domain: str
    domain_label: str
    articles: list = []
    articles_detail: list = []  # 结构化法条数据，供前端法条卡片渲染
    session_id: str


# ==================== Lifespan ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 50)
    logger.info("[Startup] Initializing Legal Advisor Agent...")
    retriever.load_all_indexes()
    available = retriever.get_available_domains()
    logger.info(f"[Startup] Available domains: {available}")
    global agent_app
    from agent.agent import compile_agent
    agent_app = compile_agent()
    logger.info("[Startup] Agent ready!")
    logger.info("=" * 50)
    yield
    logger.info("[Shutdown] Agent shutting down...")


app = FastAPI(
    title="Legal Advisor Agent - FaZhi",
    description="Multi-law-domain intelligent Q&A system powered by LangGraph + DeepSeek + FAISS",
    lifespan=lifespan,
)

agent_app = None

DOMAIN_LABELS = {k: v["law_name"] for k, v in DOMAIN_CONFIG.items()}


# ==================== API Endpoints ====================

@app.post("/ask", response_model=AgentResponse)
async def ask(req: AskRequest):
    """Single-turn: ask a legal question, get structured answer with article cards."""
    session_id = req.session_id or str(uuid.uuid4())[:8]

    logger.info(f"[Ask] session={session_id}, query={req.query[:60]}...")

    try:
        result = await agent_app.ainvoke(
            {"messages": [{"role": "user", "content": req.query}]},
            config={"configurable": {"thread_id": session_id}},
        )

        domain = result.get("domain", "other")
        domain_label = DOMAIN_LABELS.get(domain, result.get("law_name", "综合法律"))
        articles = result.get("articles", [])
        articles_detail = result.get("retrieved_articles_detail", [])
        answer = result.get("final_answer", "")

        if not answer:
            answer = "抱歉，未能生成回答，请稍后重试。"

        return AgentResponse(
            answer=answer,
            domain=domain,
            domain_label=domain_label,
            articles=articles,
            articles_detail=articles_detail,
            session_id=session_id,
        )
    except Exception as e:
        logger.error(f"[Ask] Error: {e}", exc_info=True)
        return AgentResponse(
            answer=f"处理请求时出错：{str(e)}",
            domain="other",
            domain_label="未知",
            session_id=session_id,
        )


@app.post("/new_session")
async def new_session():
    """Generate a new session ID for fresh conversation."""
    return {"session_id": str(uuid.uuid4())[:8]}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "available_domains": retriever.get_available_domains(),
    }


@app.get("/", response_class=HTMLResponse)
async def get_frontend():
    """Return the interactive chat UI."""
    return HTML_TEMPLATE
