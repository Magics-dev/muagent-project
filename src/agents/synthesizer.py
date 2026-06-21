"""
方案合成师 Agent (Synthesizer)

职责：整合所有前置节点的输出，形成最终的客服回复。
这是面向用户的最后一个处理节点，负责格式化最终输出。
"""
from langchain_core.messages import SystemMessage
from ..state import CustomerServiceState
from ..config import get_llm

SYNTHESIZER_PROMPT = """你是一位客服质量保证专家。你的职责是整合前面所有环节的信息，形成一份完整、专业、友好的最终客服回复。

你的回复应包含以下结构：

## 📋 问题确认
简要重述客户的问题，确认你理解正确。

## 🔍 诊断分析
总结分析师的发现（如果相关）。

## 💡 解决方案
清晰列出解决方案步骤（引用解决方案专家的建议）。

## 📞 后续支持
- 如果问题已解决，告知客户如何确认
- 如果需要进一步帮助，提供联系方式
- 如果是复杂问题（需要人工），说明下一步流程

## ⚠️ 注意事项
- 任何需要客户注意的细节

风格要求：
- 专业但友好，使用适当的表情符号增强可读性
- 条理清晰，信息完整
- 如果 needs_human 为 true，明确告知客户将转接人工客服
"""


def synthesizer_node(state: CustomerServiceState) -> dict:
    """方案合成师节点 - 最终输出节点

    整合所有信息，生成最终客服回复。

    Args:
        state: 当前共享状态

    Returns:
        部分状态更新（messages, final_solution, resolution_status）
    """
    llm = get_llm()

    # 构建完整上下文
    context = f"""
请整合以下信息生成最终客服回复：

━━━━━━━━━━━━━━━━━━━━━━
客户信息：{state.get('user_info', {})}
问题分类：{state.get('problem_category', 'general')}
问题摘要：{state.get('problem_summary', '未提供')}
分析置信度：{state.get('analysis_notes', {}).get('confidence', 'medium')}
需要人工介入：{state.get('needs_human', False)}
专家方案：
{state.get('expert_finding', '暂无专家方案')}
人工已确认：{state.get('human_approved', False)}
━━━━━━━━━━━━━━━━━━━━━━

请生成最终的客服回复。"""

    messages = [
        SystemMessage(content=SYNTHESIZER_PROMPT),
        SystemMessage(content=context),
    ]
    if state.get("messages"):
        messages.extend(state["messages"])

    response = llm.invoke(messages)
    content = response.content if hasattr(response, "content") else str(response)

    return {
        "messages": [response],
        "final_solution": content,
        "resolution_status": "resolved" if not state.get("needs_human", False) else "escalated",
    }
