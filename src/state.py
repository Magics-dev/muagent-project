"""
多角色协作智能客服系统 - 状态定义

使用 TypedDict 定义共享状态，通过 LangGraph StateGraph 在节点间传递。
"""
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class CustomerServiceState(TypedDict):
    """智能客服系统共享状态

    所有 Agent 节点通过此状态进行数据传递。
    messages 使用 add_messages reducer 自动累积对话历史。
    """
    # 对话历史（自动累积，使用 add_messages reducer）
    messages: Annotated[list[BaseMessage], add_messages]

    # 会话标识（用于持久化和多轮对话）
    session_id: str

    # 用户信息（由接待员收集）
    user_info: dict

    # 问题分类：technical / billing / general
    problem_category: str

    # 问题摘要（由接待员/分析师提炼）
    problem_summary: str

    # 分析师笔记（分析过程中的发现）
    analysis_notes: dict

    # 解决方案专家的诊断结果
    expert_finding: str

    # 最终解决方案文本
    final_solution: str

    # 处理状态：pending / resolved / escalated
    resolution_status: str

    # 是否需要人工介入确认
    needs_human: bool

    # 人工是否已批准
    human_approved: bool
