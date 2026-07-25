"""
Agent 状态定义 — LangGraph 图结构

State 字段说明：
    messages:                 对话历史（HumanMessage / AIMessage 列表）
    domain:                   识别的法律领域
    reason:                   领域识别理由
    keywords:                 提取的关键词
    retrieved_docs:           检索到的法条文本列表（供 LLM 生成使用）
    articles:                 引用的法条编号列表
    law_name:                 适用的法律名称
    final_answer:             最终生成的回答
    retrieved_articles_detail: 结构化法条数据（供前端法条卡片渲染）
"""
from typing import TypedDict, List, Dict, Annotated
import operator


class AgentState(TypedDict):
    """Agent 工作流状态"""
    messages: Annotated[List, operator.add]  # 对话历史，operator.add 追加模式
    domain: str
    reason: str
    keywords: List[str]
    retrieved_docs: List[str]
    articles: List[str]
    law_name: str
    final_answer: str
    retrieved_articles_detail: List[Dict[str, str]]
