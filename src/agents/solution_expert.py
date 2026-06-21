"""
解决方案专家 Agent (Solution Expert)

职责：基于分析师的结果，为具体问题生成专业、可操作的解决方案。
不同问题类别会有不同的解决策略。
"""
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from ..state import CustomerServiceState
from ..tools import ALL_TOOLS
from ..config import get_llm

SOLUTION_EXPERT_PROMPT = """你是一位资深的解决方案专家。你的职责是：

1. **理解分析结果**：仔细阅读分析师提供的问题诊断信息
2. **制定解决方案**：基于问题类型和严重程度，提供具体、可操作的解决步骤
3. **引用参考信息**：方案中引用知识库或搜索到的具体信息
4. **考虑升级路径**：如果问题超出你的处理范围，建议升级到人工客服

解决方案要求：
- **分步骤**：清晰列出操作步骤（3-5步为宜）
- **可执行**：每个步骤用户可以直接操作
- **有依据**：引用知识库或搜索到的信息来源
- **人性化**：用通俗易懂的语言，不要过于技术化
- **有备选**：提供至少一个备选方案

输出格式：
在回复末尾标注：
[SOLUTION_DONE]
"""


def solution_expert_node(state: CustomerServiceState) -> dict:
    """解决方案专家节点

    基于分析结果生成具体解决方案。

    Args:
        state: 当前共享状态

    Returns:
        部分状态更新（messages, expert_finding）
    """
    llm = get_llm()

    # 构建上下文
    context = f"""
请基于以下信息提供解决方案：

问题分类：{state.get('problem_category', 'general')}
问题摘要：{state.get('problem_summary', '未提供')}
分析笔记：{state.get('analysis_notes', {})}

请提供一个完整、可操作的解决方案。
"""

    messages = [
        SystemMessage(content=SOLUTION_EXPERT_PROMPT),
        SystemMessage(content=context),
    ]
    if state.get("messages"):
        messages.extend(state["messages"])

    response = llm.invoke(messages)

    content = response.content if hasattr(response, "content") else str(response)

    # 清理标记
    import re
    clean_content = re.sub(r'\[SOLUTION_DONE\]', '', content).strip()

    if hasattr(response, "content"):
        response.content = clean_content

    return {
        "messages": [response],
        "expert_finding": clean_content,
    }
