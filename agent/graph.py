"""
Agent 工作流定义 — LangGraph 图结构

工作流（线性）：
    classify_intent → retrieve → generate

State：
    messages:        对话历史（HumanMessage / AIMessage 列表）
    domain:          识别的法律领域
    reason:          领域识别理由
    keywords:        提取的关键词
    retrieved_docs:  检索到的法条文本列表
    articles:        引用的法条编号列表
    law_name:        适用的法律名称
    final_answer:    最终生成的回答
"""
from typing import TypedDict, List, Optional, Annotated
import operator

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from agent.nodes import classify_intent, retrieve, generate


# ==================== Agent State ====================

class AgentState(TypedDict):
    """Agent 工作流状态"""
    messages: Annotated[List, operator.add]  # 对话历史，operator.add 用于追加
    domain: str
    reason: str
    keywords: List[str]
    retrieved_docs: List[str]
    articles: List[str]
    law_name: str
    final_answer: str


# ==================== 构建图 ====================

def build_agent_graph() -> StateGraph:
    """
    构建法律顾问 Agent 工作流图。

    工作流：
        START → classify_intent → retrieve → generate → END

    这是一个线性流水线，不是 ReAct 循环。法律问答场景下，
    用户问一个问题 → 识别领域 → 检索法条 → 生成回答，不需要多步推理。
    """
    # 创建状态图
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("classify_intent", classify_intent)
    workflow.add_node("retrieve", retrieve)
    workflow.add_node("generate", generate)

    # 设置入口点
    workflow.set_entry_point("classify_intent")

    # 添加边：线性流转
    workflow.add_edge("classify_intent", "retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", END)

    return workflow


# ==================== 编译应用 ====================

def compile_agent():
    """
    编译 Agent 工作流，使用内存 Checkpointer 支持多轮对话。

    MemorySaver 会在内存中保存每个 thread_id 的对话状态，
    实现多轮对话记忆。重启服务后记忆会丢失（如需持久化可换 SqliteSaver）。
    """
    graph = build_agent_graph()
    memory = MemorySaver()
    return graph.compile(checkpointer=memory)


# ==================== 模块级实例 ====================

# 启动时由 main.py 调用 compile_agent() 初始化
agent_app = None


def get_agent():
    """获取或创建 Agent 实例"""
    global agent_app
    if agent_app is None:
        agent_app = compile_agent()
    return agent_app
