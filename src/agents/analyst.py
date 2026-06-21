"""
问题分析师 Agent (Problem Analyst)

职责：深入分析客户问题，调用外部工具获取信息，提炼关键发现。
这是系统的核心分析节点，负责信息收集和问题诊断准备。
"""
from langchain_core.messages import SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from ..state import CustomerServiceState
from ..tools import ALL_TOOLS
from ..config import get_llm

ANALYST_PROMPT = """你是一位经验丰富的问题分析师。你的职责是：

1. **深入分析**：基于接待员收集的信息，深入理解客户问题的本质
2. **信息收集**：使用可用工具获取帮助信息：
   - `search_knowledge_base`：搜索内部知识库（FAQ、政策文档）
   - `web_search`：搜索互联网上的最新信息
   - `calculator`：执行数学计算（账单核算等）
3. **提炼关键发现**：将分析结果整理成结构化的笔记

工作原则：
- 优先使用知识库工具搜索内部信息
- 对于超出知识库范围的问题，使用网页搜索
- 涉及金额计算时使用计算器工具
- 分析结果要具体、准确、有针对性

输出格式：
在回复末尾用以下格式输出分析结论：
[ANALYSIS_DONE]
[CONFIDENCE: high/medium/low]
[NEEDS_HUMAN: true/false]
"""


def analyst_node(state: CustomerServiceState) -> dict:
    """问题分析师节点

    使用工具进行深度分析，收集相关信息。

    Args:
        state: 当前共享状态

    Returns:
        部分状态更新（messages, analysis_notes, needs_human）
    """
    llm = get_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    # 构建分析上下文
    context = f"""
当前分析任务：
- 问题分类：{state.get('problem_category', 'general')}
- 问题摘要：{state.get('problem_summary', '未提供')}
- 用户信息：{state.get('user_info', {})}

请使用可用工具搜索相关信息，然后给出分析结论。
"""
    messages = [
        SystemMessage(content=ANALYST_PROMPT),
        SystemMessage(content=context),
    ]
    if state.get("messages"):
        messages.extend(state["messages"])

    # 第一轮：调用 LLM + 工具
    response = llm_with_tools.invoke(messages)

    # 检查是否需要调用工具
    if hasattr(response, "tool_calls") and response.tool_calls:
        tool_messages = []
        for tool_call in response.tool_calls:
            tool_name = tool_call.get("name", "")
            tool_args = tool_call.get("args", {})
            tool_id = tool_call.get("id", "")

            # 查找并执行工具
            tool_func = None
            for t in ALL_TOOLS:
                if t.name == tool_name:
                    tool_func = t
                    break

            if tool_func:
                try:
                    result = tool_func.invoke(tool_args)
                except Exception as e:
                    result = f"工具执行错误: {str(e)}"
            else:
                result = f"未知工具: {tool_name}"

            tool_messages.append(
                ToolMessage(content=str(result), tool_call_id=tool_id or tool_name)
            )

        # 第二轮：基于工具结果进行总结分析
        all_messages = messages + [response] + tool_messages
        final_response = llm.invoke(all_messages)
    else:
        all_messages = messages
        final_response = response
        tool_messages = []

    # 解析分析结果
    content = final_response.content if hasattr(final_response, "content") else str(final_response)

    import re
    confidence = "medium"
    needs_human = False

    conf_match = re.search(r'\[CONFIDENCE:\s*(\w+)\]', content)
    human_match = re.search(r'\[NEEDS_HUMAN:\s*(true|false)\]', content)

    if conf_match:
        confidence = conf_match.group(1).strip().lower()
    if human_match:
        needs_human = human_match.group(1).strip().lower() == "true"

    # 清理标记
    clean_content = re.sub(r'\[ANALYSIS_DONE\]', '', content)
    clean_content = re.sub(r'\[CONFIDENCE:.*?\]', '', clean_content)
    clean_content = re.sub(r'\[NEEDS_HUMAN:.*?\]', '', clean_content)
    clean_content = clean_content.strip()

    if hasattr(final_response, "content"):
        final_response.content = clean_content

    analysis_notes = {
        "confidence": confidence,
        "category": state.get("problem_category", "general"),
        "raw_analysis": clean_content[:500],  # 截取前500字
    }

    return {
        "messages": [final_response],
        "analysis_notes": analysis_notes,
        "needs_human": needs_human,
    }
