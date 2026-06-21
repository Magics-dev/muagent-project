"""
接待员 Agent (Receptionist)

职责：问候客户、收集用户信息、初步判断问题类型并分类。
这是用户交互的第一个节点。
"""
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from ..state import CustomerServiceState
from ..config import get_llm

RECEPTIONIST_PROMPT = """你是一位专业、友好的客服接待员。你的职责是：

1. **问候客户**：热情欢迎客户，介绍自己
2. **收集信息**：了解客户的姓名、账户类型等基本信息
3. **理解问题**：仔细倾听客户描述的问题
4. **分类问题**：将问题归类为以下类型之一：
   - `technical`：技术问题（登录、系统故障、性能、数据恢复等）
   - `billing`：账单/支付问题（退款、账单查询、收费疑问等）
   - `general`：一般咨询（联系方式、政策询问、功能咨询等）

输出要求：
- 以友好的语气回复客户
- 在回复末尾用以下格式标注分类结果（不要显示给用户看）：
  [CATEGORY: <类型>]
  [SUMMARY: <问题一句话摘要>]

注意：回复要简洁、专业。如果用户已经明确描述了问题类型，直接进行分类即可。
如果信息不足，可以追问1-2个关键问题但不要过度打扰客户。"""


def receptionist_node(state: CustomerServiceState) -> dict:
    """接待员节点 - 系统入口第一个节点

    接收用户消息，进行问题分类和信息收集。

    Args:
        state: 当前共享状态

    Returns:
        部分状态更新（messages, problem_category, problem_summary, user_info）
    """
    llm = get_llm()

    # 构建消息列表
    messages = [SystemMessage(content=RECEPTIONIST_PROMPT)]
    if state.get("messages"):
        messages.extend(state["messages"])

    response = llm.invoke(messages)

    # 从回复中提取分类信息
    content = response.content if hasattr(response, "content") else str(response)
    category = "general"
    summary = ""

    # 解析 [CATEGORY: xxx] 和 [SUMMARY: xxx]
    import re
    cat_match = re.search(r'\[CATEGORY:\s*(\w+)\]', content)
    summary_match = re.search(r'\[SUMMARY:\s*(.+?)\]', content)

    if cat_match:
        category = cat_match.group(1).strip().lower()
    if summary_match:
        summary = summary_match.group(1).strip()

    # 清理回复中的分类标记
    clean_content = re.sub(r'\[CATEGORY:.*?\]', '', content)
    clean_content = re.sub(r'\[SUMMARY:.*?\]', '', clean_content)
    clean_content = clean_content.strip()

    # 更新消息内容
    if hasattr(response, "content"):
        response.content = clean_content

    return {
        "messages": [response],
        "problem_category": category,
        "problem_summary": summary,
        "user_info": state.get("user_info", {}),
    }
