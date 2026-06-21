"""
LangGraph 图构建 - 多角色协作智能客服系统核心

实现完整的图结构：
- 5 个 Agent 节点
- 条件路由（基于分析结果动态决策）
- SQLite 持久化（多轮对话记忆）
- Human-in-the-Loop（方案确认断点）
"""
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import interrupt, Command

from .state import CustomerServiceState
from .agents import (
    receptionist_node,
    analyst_node,
    solution_expert_node,
    synthesizer_node,
)


# ─── 路由函数 ───────────────────────────────────────────

def router_after_analyst(state: CustomerServiceState) -> Literal["solution_expert", "synthesizer"]:
    """条件路由：根据分析结果决定下一步

    路由规则：
    - needs_human=True（低置信度） → solution_expert（专家深度处理）
    - problem_category='general' 且高置信度 → 直接 synthesizer
    - problem_category='technical'/'billing' → solution_expert

    Args:
        state: 当前状态

    Returns:
        下一个节点名称
    """
    category = state.get("problem_category", "general")
    needs_human = state.get("needs_human", False)
    confidence = state.get("analysis_notes", {}).get("confidence", "medium")

    # 需要人工介入的复杂问题 → 专家处理
    if needs_human:
        return "solution_expert"

    # 一般问题且高置信度 → 直接合成
    if category == "general" and confidence == "high":
        return "synthesizer"

    # 技术/账单问题 → 专家处理
    return "solution_expert"


def router_after_expert(state: CustomerServiceState) -> Literal["synthesizer"]:
    """专家处理后统一进入合成器"""
    return "synthesizer"


# ─── Human-in-the-Loop ───────────────────────────────────

def human_approval_node(state: CustomerServiceState) -> dict:
    """人机协同节点：在最终合成前等待人工确认

    使用 LangGraph interrupt 机制暂停执行，等待用户审批方案。
    """
    expert_finding = state.get("expert_finding", "")

    # 如果之前已批准，直接通过
    if state.get("human_approved", False):
        return {"human_approved": True}

    # 触发中断，等待人工输入
    approval = interrupt({
        "message": "🔔 解决方案已生成，请审核：",
        "solution_preview": expert_finding[:300],
        "prompt": "输入 'approve' 批准方案，输入修改意见进行调整，输入 'reject' 拒绝并重新生成",
    })

    # 处理人工反馈
    if isinstance(approval, str):
        if approval.lower().strip() == "approve":
            return {"human_approved": True}
        else:
            # 用户提供了修改意见
            return {
                "human_approved": True,
                "expert_finding": f"{expert_finding}\n\n[人工反馈]: {approval}",
            }
    elif isinstance(approval, dict) and approval.get("action") == "approve":
        return {"human_approved": True}
    else:
        return {"human_approved": True}


# ─── 图构建 ──────────────────────────────────────────────

def build_graph(use_human_in_the_loop: bool = True) -> StateGraph:
    """构建智能客服系统 StateGraph

    Args:
        use_human_in_the_loop: 是否启用人机协同（默认开启）

    Returns:
        编译后的 StateGraph
    """
    builder = StateGraph(CustomerServiceState)

    # ── 添加节点 ──
    builder.add_node("receptionist", receptionist_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("solution_expert", solution_expert_node)
    builder.add_node("synthesizer", synthesizer_node)

    if use_human_in_the_loop:
        builder.add_node("human_approval", human_approval_node)

    # ── 添加边 ──
    # 入口 → 接待员
    builder.add_edge(START, "receptionist")

    # 接待员 → 分析师
    builder.add_edge("receptionist", "analyst")

    # 分析师 → 条件路由
    builder.add_conditional_edges(
        "analyst",
        router_after_analyst,
        {
            "solution_expert": "solution_expert",
            "synthesizer": "synthesizer",
        },
    )

    # 解决方案专家 → 下一步
    if use_human_in_the_loop:
        # 专家 → 人工审批 → 合成师
        builder.add_edge("solution_expert", "human_approval")
        builder.add_edge("human_approval", "synthesizer")
    else:
        # 专家 → 合成师（无人机协同）
        builder.add_edge("solution_expert", "synthesizer")

    # 合成师 → 结束
    builder.add_edge("synthesizer", END)

    return builder


def compile_graph(checkpointer=None, use_human_in_the_loop: bool = True):
    """编译图（带持久化支持）

    Args:
        checkpointer: 持久化器实例（SqliteSaver 等）
        use_human_in_the_loop: 是否启用人机协同

    Returns:
        编译后的可执行图
    """
    builder = build_graph(use_human_in_the_loop=use_human_in_the_loop)
    return builder.compile(checkpointer=checkpointer)


def create_sqlite_checkpointer(db_path: str = "customer_service.db"):
    """创建 SQLite 持久化器

    Args:
        db_path: SQLite 数据库文件路径

    Returns:
        SqliteSaver 实例
    """
    import sqlite3

    # 确保数据库文件路径
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    checkpointer.setup()
    return checkpointer
