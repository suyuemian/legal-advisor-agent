"""
Agent 工作流 — 公共工厂函数

提供 build_agent_graph() 和 compile_agent() 两个入口：
- build_agent_graph() → 返回未编译的 StateGraph
- compile_agent()   → 返回带 MemorySaver 的编译后图（开箱即用）

工作流（线性 pipeline）：
    START → classify_intent → retrieve → generate → END
"""
import logging

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from agent.graph import AgentState
from agent.nodes import classify_intent, retrieve, generate

logger = logging.getLogger(__name__)


def build_agent_graph() -> StateGraph:
    """
    构建法律顾问 Agent 工作流图。

    这是一个线性流水线，不是 ReAct 循环。法律问答场景下：
    用户问题 → 识别领域 → 检索法条 → 生成回答，无需多步推理。
    """
    workflow = StateGraph(AgentState)

    # 注册节点
    workflow.add_node("classify_intent", classify_intent)
    workflow.add_node("retrieve", retrieve)
    workflow.add_node("generate", generate)

    # 线性流转
    workflow.set_entry_point("classify_intent")
    workflow.add_edge("classify_intent", "retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", END)

    return workflow


def compile_agent():
    """
    编译 Agent 工作流，内置 MemorySaver 支持多轮对话。

    MemorySaver 为每个 thread_id 维护独立的对话状态，
    重启服务后记忆丢失（如需持久化可换 SqliteSaver）。
    """
    graph = build_agent_graph()
    memory = MemorySaver()
    logger.info("[Agent] 工作流已编译 (checkpointer=MemorySaver)")
    return graph.compile(checkpointer=memory)


# ==================== 模块级实例 ====================

# 启动时由 app.py lifespan 调用 compile_agent() 初始化
agent_app = None


def get_agent():
    """获取或创建 Agent 全局实例"""
    global agent_app
    if agent_app is None:
        agent_app = compile_agent()
    return agent_app
