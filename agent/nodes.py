"""
Agent 节点逻辑 — LangGraph 工作流的三个核心节点

节点 1: classify_intent — 意图识别 + 领域路由
节点 2: retrieve      — 多法律库检索
节点 3: generate      — 检索增强生成
"""
import json
import re
import logging
from typing import Any, Dict, List

import openai

from config import (
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL,
    LLM_TEMPERATURE, LLM_MAX_TOKENS,
)
from agent.prompts import (
    INTENT_CLASSIFIER_PROMPT, SYSTEM_PROMPT, RAG_GENERATION_PROMPT,
)
from agent.tools import retriever

logger = logging.getLogger(__name__)

# ==================== DeepSeek 客户端 ====================

_client: openai.AsyncOpenAI = None


def get_client() -> openai.AsyncOpenAI:
    global _client
    if _client is None:
        _client = openai.AsyncOpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
        )
    return _client


# ==================== JSON 提取工具 ====================

def _extract_json(text: str) -> Dict[str, Any]:
    """从 LLM 输出中安全提取 JSON。兼容 markdown 代码块包裹和多行 JSON。"""
    if not text:
        return {"domain": "other", "reason": "空响应", "keywords": []}

    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 尝试从 markdown 代码块中提取
    match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # 尝试匹配 JSON 对象（支持多行和嵌套）
    # 找到第一个 { 和最后一个 } 之间的内容
    start = text.find('{')
    end = text.rfind('}')
    if start >= 0 and end > start:
        json_str = text[start:end + 1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

    # 尝试单行匹配（fallback）
    match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    logger.warning(f"无法从输出中提取 JSON: {text[:200]}...")
    return {"domain": "other", "reason": "JSON解析失败", "keywords": []}


# ==================== 节点 1：意图识别 ====================

async def classify_intent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    节点 1 — 意图识别
    输入：用户问题
    输出：domain, reason, keywords
    """
    # 获取最新用户消息
    messages = state.get("messages", [])
    if not messages:
        return {"domain": "other", "reason": "无用户消息", "keywords": []}

    # 提取最后一条用户消息
    user_query = ""
    for msg in reversed(messages):
        if isinstance(msg, dict) and msg.get("role") == "user":
            user_query = msg["content"]
            break
        elif hasattr(msg, "type") and msg.type == "human":
            user_query = msg.content
            break

    if not user_query:
        return {"domain": "other", "reason": "无法提取用户问题", "keywords": []}

    logger.info(f"[意图识别] 用户问题: {user_query[:80]}...")

    # 调用 DeepSeek 做意图分类
    client = get_client()
    prompt = INTENT_CLASSIFIER_PROMPT.replace("{user_query}", user_query)

    try:
        response = await client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,  # 低温度，确保分类稳定
            max_tokens=256,
        )
        raw_output = response.choices[0].message.content.strip()
        result = _extract_json(raw_output)

        domain = result.get("domain", "other")
        reason = result.get("reason", "")
        keywords = result.get("keywords", [])

        logger.info(f"[意图识别] domain={domain}, reason={reason[:50]}..., keywords={keywords}")
        return {
            "domain": domain,
            "reason": reason,
            "keywords": keywords,
        }

    except Exception as e:
        logger.error(f"[意图识别] 调用失败: {e}")
        return {"domain": "other", "reason": f"分类失败: {str(e)}", "keywords": []}


# ==================== 节点 2：法律检索 ====================

async def retrieve(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    节点 2 — 多法律库检索
    输入：domain, keywords, messages
    输出：retrieved_docs, law_name
    """
    domain = state.get("domain", "civil")
    keywords = state.get("keywords", [])

    # 提取用户问题
    user_query = ""
    for msg in reversed(state.get("messages", [])):
        if isinstance(msg, dict) and msg.get("role") == "user":
            user_query = msg["content"]
            break
        elif hasattr(msg, "type") and msg.type == "human":
            user_query = msg.content
            break

    logger.info(f"[检索] domain={domain}, keywords={keywords}")

    # 执行检索
    docs = retriever.retrieve_with_keywords(
        query=user_query,
        keywords=keywords,
        domain=domain,
    )

    # 提取法条文本和元数据
    retrieved_chunks = []
    articles = []
    law_name = ""

    for doc in docs:
        retrieved_chunks.append(doc.page_content)
        meta = doc.metadata
        if meta.get("law_name") and not law_name:
            law_name = meta["law_name"]
        if meta.get("article"):
            articles.append(meta["article"])

    logger.info(f"[检索] 命中 {len(docs)} 条结果, 涉及法条: {articles[:5]}...")

    return {
        "retrieved_docs": retrieved_chunks,
        "articles": articles,
        "law_name": law_name,
    }


# ==================== 节点 3：检索增强生成 ====================

async def generate(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    节点 3 — 检索增强生成
    输入：retrieved_docs, messages
    输出：final_answer
    """
    retrieved_docs = state.get("retrieved_docs", [])
    domain = state.get("domain", "other")
    law_name = state.get("law_name", "")

    # 提取用户问题
    user_query = ""
    for msg in reversed(state.get("messages", [])):
        if isinstance(msg, dict) and msg.get("role") == "user":
            user_query = msg["content"]
            break
        elif hasattr(msg, "type") and msg.type == "human":
            user_query = msg.content
            break

    # 组装检索结果
    if retrieved_docs:
        chunks_text = "\n\n---\n\n".join(retrieved_docs)
        # 截断过长的上下文
        if len(chunks_text) > 8000:
            chunks_text = chunks_text[:8000] + "\n\n……（检索结果过长，已截断）"
    else:
        chunks_text = "（未检索到相关法律条文）"

    logger.info(f"[生成] 检索到 {len(retrieved_docs)} 条，总长度 {len(chunks_text)} 字符")

    # 调用 DeepSeek 生成回答
    client = get_client()
    rag_prompt = RAG_GENERATION_PROMPT.replace("{user_query}", user_query).replace(
        "{retrieved_chunks}", chunks_text
    )

    try:
        response = await client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": rag_prompt},
            ],
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
        answer = response.choices[0].message.content

        logger.info(f"[生成] 回答长度 {len(answer)} 字符")
        return {"final_answer": answer}

    except Exception as e:
        logger.error(f"[生成] 调用失败: {e}")
        return {"final_answer": f"抱歉，生成回答时出现错误：{str(e)}"}
