"""
法律顾问智能体「法智」— FastAPI Web 服务

基于 LangGraph 的多法律领域智能体，支持：
- 意图识别与领域路由（民法/刑法/劳动法/公司法/行政法）
- 多法律向量库检索（FAISS）
- 结构化法律回答（五段式输出 + 法条引用 + 免责声明）
- 多轮对话记忆

启动：python main.py
访问：http://localhost:8000
"""
import uuid
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

# ⚠️ SSL 和网络配置必须在 agent 模块导入之前调用
from config import setup_network
setup_network()

from config import DOMAIN_CONFIG
from agent.graph import compile_agent
from agent.tools import retriever

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%H:%M:%S',
)
logger = logging.getLogger(__name__)

# Models
class AskRequest(BaseModel):
    query: str
    session_id: str = "default"

class AgentResponse(BaseModel):
    answer: str
    domain: str
    domain_label: str
    articles: list = []
    session_id: str

# Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 50)
    logger.info("[Startup] Initializing Legal Advisor Agent...")
    retriever.load_all_indexes()
    available = retriever.get_available_domains()
    logger.info(f"[Startup] Available domains: {available}")
    global agent_app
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

# Domain label mapping
DOMAIN_LABELS = {k: v["law_name"] for k, v in DOMAIN_CONFIG.items()}


# ==================== API Endpoints ====================

@app.post("/ask", response_model=AgentResponse)
async def ask(req: AskRequest):
    """Single-turn: ask a legal question, get structured answer."""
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
        answer = result.get("final_answer", "抱歉，未能生成回答。")

        if not answer:
            answer = "抱歉，未能生成回答，请稍后重试。"

        return AgentResponse(
            answer=answer,
            domain=domain,
            domain_label=domain_label,
            articles=articles,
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


# ==================== Frontend ====================

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>法智 - 法律顾问智能体</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;background:#f0f4f8;display:flex;flex-direction:column;height:100vh}
.header{background:#1a2a3a;color:#fff;padding:14px 24px;display:flex;align-items:center;justify-content:space-between}
.header h1{font-size:1.3em;display:flex;align-items:center;gap:10px}
.header h1 small{font-size:.55em;font-weight:400;color:#8a9aa8}
.header-actions{display:flex;gap:10px}
.header-actions button{padding:8px 16px;border:1px solid #3a4a5a;background:transparent;color:#b0c0d0;border-radius:6px;cursor:pointer;font-size:13px;transition:all .2s}
.header-actions button:hover{background:#2a3a4a;color:#fff}
.chat-container{flex:1;overflow-y:auto;padding:20px;max-width:860px;width:100%;margin:0 auto}
.welcome{text-align:center;padding:60px 20px;color:#5e6f7e}
.welcome h2{font-size:1.8em;color:#1a2a3a;margin-bottom:12px}
.welcome p{font-size:1em;line-height:1.6}
.welcome .tips{margin-top:20px;display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
.welcome .tips span{background:#e8f0fe;color:#2c7be5;padding:6px 14px;border-radius:20px;font-size:13px;cursor:pointer;transition:all .2s}
.welcome .tips span:hover{background:#2c7be5;color:#fff}
.message{margin-bottom:20px;animation:fadeIn .3s}
.message.user{text-align:right}
.message.user .bubble{background:#2c7be5;color:#fff;display:inline-block;max-width:80%;padding:12px 18px;border-radius:16px 16px 4px 16px;text-align:left;line-height:1.6;font-size:15px}
.message.assistant .bubble{background:#fff;border:1px solid #e0e8f0;max-width:90%;padding:16px 20px;border-radius:4px 16px 16px 16px;line-height:1.7;font-size:15px;box-shadow:0 2px 8px rgba(0,0,0,.04)}
.domain-tag{display:inline-block;background:#e8f0fe;color:#2c7be5;padding:3px 10px;border-radius:4px;font-size:12px;margin-bottom:10px;font-weight:600}
.articles-tag{margin-top:12px;font-size:12px;color:#8a9aa8}
.articles-tag span{background:#f0f4f8;padding:2px 8px;border-radius:4px;margin:0 2px}
.input-area{background:#fff;border-top:1px solid #d8e0ea;padding:16px 20px;display:flex;gap:12px;max-width:860px;width:100%;margin:0 auto}
.input-area textarea{flex:1;padding:12px 16px;border:1px solid #ccd7e6;border-radius:10px;font-size:15px;resize:none;outline:none;font-family:inherit;line-height:1.5;min-height:48px;max-height:150px;transition:border .2s}
.input-area textarea:focus{border-color:#2c7be5;box-shadow:0 0 0 3px rgba(44,123,229,.15)}
.input-area button{padding:12px 28px;background:#2c7be5;color:#fff;border:none;border-radius:10px;font-size:15px;font-weight:600;cursor:pointer;white-space:nowrap;transition:background .2s}
.input-area button:hover{background:#1a5bbf}
.input-area button:disabled{background:#a0b8d0;cursor:not-allowed}
.footer{text-align:center;padding:8px;font-size:12px;color:#8a9aa8;background:#fff;border-top:1px solid #e8ecf0}
.loading-msg{color:#5e6f7e;font-size:14px;padding:10px 0}
.error-msg{color:#d93025;font-size:14px;padding:10px 0}
@keyframes fadeIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:600px){.header h1{font-size:1.1em}.message .bubble{max-width:95%}.input-area{padding:12px}}
</style>
</head>
<body>
<div class="header">
<h1>⚖️ 法智 <small>法律顾问智能体 · LangGraph + DeepSeek</small></h1>
<div class="header-actions">
<button onclick="newSession()" title="开始新对话">＋ 新对话</button>
</div>
</div>
<div class="chat-container" id="chatContainer">
<div class="welcome" id="welcomeMsg">
<h2>👋 您好，我是法智</h2>
<p>一位专业的中国法律顾问智能体，覆盖民法、刑法、劳动法、公司法等领域。</p>
<p style="color:#8a9aa8;margin-top:8px">请输入您的法律问题，我将为您检索相关法条并提供专业分析。</p>
<div class="tips">
<span onclick="askTip('夫妻共同债务如何认定？')">夫妻共同债务</span>
<span onclick="askTip('劳动合同解除需要什么条件？')">劳动合同解除</span>
<span onclick="askTip('正当防卫的界限是什么？')">正当防卫</span>
<span onclick="askTip('公司股权转让有哪些限制？')">股权转让</span>
</div>
</div>
</div>
<div class="input-area">
<textarea id="queryInput" rows="1" placeholder="输入您的法律问题，Ctrl+Enter 发送..."></textarea>
<button id="sendBtn" onclick="sendMessage()">发送</button>
</div>
<div class="footer">⚠️ 以上内容仅供参考，不构成法律意见。具体法律事务请咨询专业律师。</div>

<script>
let sessionId = 'default';
const chatContainer = document.getElementById('chatContainer');
const queryInput = document.getElementById('queryInput');
const sendBtn = document.getElementById('sendBtn');
const welcomeMsg = document.getElementById('welcomeMsg');

async function newSession(){
    try{
        const resp = await fetch('/new_session',{method:'POST'});
        const data = await resp.json();
        sessionId = data.session_id;
        chatContainer.innerHTML = '';
        chatContainer.appendChild(welcomeMsg);
        welcomeMsg.style.display = '';
    }catch(e){
        console.error(e);
    }
}

function askTip(text){
    queryInput.value = text;
    sendMessage();
}

function addMessage(role, content, domain, domainLabel, articles){
    if(welcomeMsg.style.display !== 'none') welcomeMsg.style.display = 'none';
    const div = document.createElement('div');
    div.className = 'message ' + role;

    if(role === 'user'){
        div.innerHTML = '<div class="bubble">' + escapeHtml(content) + '</div>';
    } else {
        let html = '<div class="bubble">';
        if(domain && domain !== 'other'){
            html += '<div class="domain-tag">📁 ' + escapeHtml(domainLabel || domain) + '</div>';
        }
        html += formatAnswer(content);
        if(articles && articles.length > 0){
            html += '<div class="articles-tag">📜 引用法条：' + articles.slice(0,5).map(a => '<span>' + escapeHtml(a) + '</span>').join('') + '</div>';
        }
        html += '</div>';
        div.innerHTML = html;
    }
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function escapeHtml(text){
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
}

function formatAnswer(text){
    let html = escapeHtml(text);
    html = html.replace(/【([^】]+)】/g, '<strong style="color:#1a2a3a;">【$1】</strong>');
    html = html.replace(/《([^》]+)》/g, '<span style="color:#2c7be5;font-weight:600;">《$1》</span>');
    html = html.replace(/第([一二三四五六七八九十百千零\\d]+)条/g, '<span style="color:#c0392b;font-weight:600;">第$1条</span>');
    html = html.replace(/\\n/g, '<br>');
    return html;
}

function addLoading(text){
    const div = document.createElement('div');
    div.className = 'loading-msg';
    div.id = 'loadingMsg';
    div.textContent = '⏳ ' + text;
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function removeLoading(){
    const el = document.getElementById('loadingMsg');
    if(el) el.remove();
}

async function sendMessage(){
    const query = queryInput.value.trim();
    if(!query) return;

    sendBtn.disabled = true;
    queryInput.value = '';

    addMessage('user', query);
    addLoading('正在识别法律领域并检索法条...');

    try{
        const resp = await fetch('/ask',{
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({query:query, session_id:sessionId})
        });
        if(!resp.ok){
            const errData = await resp.json().catch(()=>({}));
            throw new Error(errData.detail || 'Server error (' + resp.status + ')');
        }
        const data = await resp.json();
        removeLoading();
        addMessage('assistant', data.answer, data.domain, data.domain_label, data.articles);

        if(sessionId === 'default' && data.session_id){
            sessionId = data.session_id;
        }
    }catch(e){
        removeLoading();
        const div = document.createElement('div');
        div.className = 'error-msg';
        div.textContent = '❌ ' + e.message;
        chatContainer.appendChild(div);
    }finally{
        sendBtn.disabled = false;
        queryInput.focus();
    }
}

queryInput.addEventListener('keydown',function(e){
    if(e.key === 'Enter' && (e.ctrlKey || e.metaKey)){
        e.preventDefault();
        sendMessage();
    }
});

queryInput.addEventListener('input',function(){
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 150) + 'px';
});

// Init: get a fresh session
newSession();
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def get_frontend():
    """Return the interactive chat UI."""
    return HTML_TEMPLATE


# ==================== Startup ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
