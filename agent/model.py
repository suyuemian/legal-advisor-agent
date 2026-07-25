"""
模型层 — 统一 DeepSeek LLM 客户端与调用接口

将原先分散在 nodes.py 三个节点中的 LLM 初始化与调用逻辑集中管理，
切换模型或修改调用参数只需改此文件。
"""
from typing import List, Dict, Optional
import logging

import openai

from config import API_KEY, BASE_URL, MODEL

logger = logging.getLogger(__name__)

_client: Optional[openai.AsyncOpenAI] = None


def get_client() -> openai.AsyncOpenAI:
    """懒加载单例 AsyncOpenAI 客户端"""
    global _client
    if _client is None:
        _client = openai.AsyncOpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
        )
        logger.info(f"[Model] 客户端已初始化, model={MODEL}")
    return _client


async def llm_call(
    messages: List[Dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 2048,
    model: str | None = None,
) -> str:
    """
    统一 LLM 调用接口，返回第一个 choice 的文本内容。

    Args:
        messages:  标准 OpenAI 消息列表 [{"role": "user", "content": "..."}]
        temperature:  温度参数，意图分类建议 0.1，生成建议 0.3
        max_tokens:  最大输出 token 数
        model:  模型名，默认使用 config 中的 DEEPSEEK_MODEL

    Returns:
        LLM 返回的文本内容
    """
    client = get_client()
    model_name = model or MODEL

    response = await client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content
