"""法智 Web 聊天界面 — HTML 模板"""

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

/* ---- 法条卡片组件 ---- */
.articles-section{margin-top:16px}
.articles-section__title{font-size:13px;font-weight:600;color:#5e6f7e;margin-bottom:8px}
.article-card{background:#f8fafd;border-left:3px solid #2c7be5;border-radius:6px;margin-bottom:8px;overflow:hidden;transition:box-shadow .2s}
.article-card:hover{box-shadow:0 2px 8px rgba(44,123,229,.1)}
.article-card__header{cursor:pointer;padding:10px 14px;display:flex;align-items:center;justify-content:space-between;user-select:none}
.article-card__header:hover{background:#eef3fb}
.article-card__label{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:600;color:#1a2a3a}
.article-card__label .law-icon{font-size:16px}
.article-card__toggle{font-size:12px;color:#8a9aa8;transition:transform .2s}
.article-card__toggle.open{transform:rotate(180deg)}
.article-card__body{padding:0 14px;max-height:0;overflow:hidden;transition:max-height .3s ease,padding .3s ease}
.article-card__body.expanded{max-height:500px;padding:12px 14px;border-top:1px solid #e0e8f0}
.article-card__body pre{white-space:pre-wrap;font-family:'PingFang SC','Microsoft YaHei',sans-serif;font-size:13px;line-height:1.7;color:#3a4a5a;margin:0}
/* ---- 法条卡片组件 END ---- */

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

/* ---- 法条卡片折叠/展开 ---- */
function toggleArticle(header) {
    const body = header.nextElementSibling;
    const toggle = header.querySelector('.article-card__toggle');
    body.classList.toggle('expanded');
    toggle.classList.toggle('open');
}

function renderArticleCards(articlesDetail) {
    if (!articlesDetail || articlesDetail.length === 0) return '';
    let html = '<div class="articles-section">';
    html += '<div class="articles-section__title">📜 引用法条（点击展开查看原文）</div>';
    for (const a of articlesDetail) {
        html += '<div class="article-card">';
        html += '<div class="article-card__header" onclick="toggleArticle(this)">';
        html += '<span class="article-card__label"><span class="law-icon">⚖️</span>';
        html += '《' + escapeHtml(a.law_name || '') + '》' + escapeHtml(a.article || '');
        html += '</span>';
        html += '<span class="article-card__toggle">▼</span>';
        html += '</div>';
        html += '<div class="article-card__body"><pre>' + escapeHtml(a.content || '') + '</pre></div>';
        html += '</div>';
    }
    html += '</div>';
    return html;
}
/* ---- 法条卡片 END ---- */

function addMessage(role, content, domain, domainLabel, articles, articlesDetail){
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
        // 法条卡片（结构化数据渲染，可展开查看原文）
        html += renderArticleCards(articlesDetail);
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
        addMessage('assistant', data.answer, data.domain, data.domain_label, data.articles, data.articles_detail);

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
