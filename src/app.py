"""
Streamlit Web UI - 多角色协作智能客服系统

运行方式：
  streamlit run src/app.py
"""
import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
_project_root = Path(__file__).parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

import streamlit as st
import uuid
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.types import Command

from src.graph import compile_graph, create_sqlite_checkpointer


# ─── 页面配置 ────────────────────────────────────────────

st.set_page_config(
    page_title="智能客服系统",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🤖 多角色协作智能客服系统")
st.caption("基于 LangGraph · 接待员 → 分析师 → 专家 → 合成师")


# ─── 初始化图（缓存）─────────────────────────────────────

@st.cache_resource
def init_graph():
    db_path = Path(__file__).parent / "customer_service.db"
    checkpointer = create_sqlite_checkpointer(str(db_path))
    graph = compile_graph(checkpointer=checkpointer, use_human_in_the_loop=True)
    return graph, db_path


graph, db_path = init_graph()

# ─── 会话状态初始化 ──────────────────────────────────────

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]
    st.session_state.thread_id = st.session_state.session_id
    st.session_state.messages = []

if "messages" not in st.session_state:
    st.session_state.messages = []

config = {"configurable": {"thread_id": st.session_state.thread_id}}


# ─── 侧边栏 ──────────────────────────────────────────────

with st.sidebar:
    st.header("⚙️ 控制面板")

    st.subheader("📝 会话信息")
    st.metric("会话 ID", st.session_state.session_id)

    if st.button("🆕 新建会话", use_container_width=True):
        st.session_state.session_id = str(uuid.uuid4())[:8]
        st.session_state.thread_id = st.session_state.session_id
        st.session_state.messages = []
        st.rerun()

    st.divider()

    # 实时状态面板
    st.subheader("📊 实时状态")
    try:
        current_state = graph.get_state(config)
        if current_state and current_state.values:
            state_data = current_state.values
            st.info(f"**问题分类**: {state_data.get('problem_category', 'N/A')}")
            st.info(f"**置信度**: {state_data.get('analysis_notes', {}).get('confidence', 'N/A')}")

            needs_human = state_data.get('needs_human', False)
            st.info(f"**需人工介入**: {'🟡 是' if needs_human else '🟢 否'}")
            st.info(f"**处理状态**: {state_data.get('resolution_status', 'pending')}")

            if current_state.next:
                pending = ", ".join(current_state.next)
                st.warning(f"⏸️ 等待: {pending}")
        else:
            st.info("尚无状态信息")
    except Exception as e:
        st.info(f"状态加载中...")

    st.divider()

    # 示例问题
    st.subheader("💡 示例问题")
    examples = [
        "我无法登录系统，一直提示密码错误",
        "如何申请退款？需要什么流程？",
        "系统页面加载太慢了怎么办",
        "我的文件突然找不到了",
        "怎么联系人工客服？",
    ]
    for example in examples:
        if st.button(example, use_container_width=True):
            st.session_state.pending_input = example
            st.rerun()


# ─── 聊天显示区域 ────────────────────────────────────────

chat_container = st.container()

with chat_container:
    for msg in st.session_state.messages:
        avatar = "👤" if msg["role"] == "user" else "🤖"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])


# ─── 输入处理 ────────────────────────────────────────────

# 检查是否有来自示例按钮的待处理输入
pending = st.session_state.pop("pending_input", None)
user_input = pending or st.chat_input("请输入您的问题...")


if user_input:
    # 添加用户消息
    st.session_state.messages.append({"role": "user", "content": user_input})
    with chat_container:
        with st.chat_message("user", avatar="👤"):
            st.markdown(user_input)

    # 检查图是否处于中断状态
    current_state = graph.get_state(config)
    is_interrupted = (
        current_state is not None
        and current_state.next
        and "human_approval" in current_state.next
    )

    try:
        with st.spinner("🔄 AI 正在处理..."):
            if is_interrupted:
                # 用户输入作为审批反馈
                result = graph.invoke(Command(resume=user_input), config)
            else:
                # 新问题
                input_data = {"messages": [HumanMessage(content=user_input)]}
                result = graph.invoke(input_data, config)

            # 显示最后一条 AI 回复
            if result and result.get("messages"):
                last_msg = result["messages"][-1]
                content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                st.session_state.messages.append({"role": "assistant", "content": content})
                with chat_container:
                    with st.chat_message("assistant", avatar="🤖"):
                        st.markdown(content)

    except Exception as e:
        st.error(f"处理错误: {str(e)}")

    # 检查是否需要人工审批（执行后被中断）
    current_state = graph.get_state(config)
    if current_state and current_state.next and "human_approval" in current_state.next:
        st.divider()
        st.subheader("🔔 方案审核")

        st.warning("⚠️ 系统已暂停，等待您审核解决方案。请批准或提供修改意见：")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("✅ 批准方案", use_container_width=True, type="primary"):
                result = graph.invoke(Command(resume="approve"), config)
                if result.get("messages"):
                    last_msg = result["messages"][-1]
                    content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                    st.session_state.messages.append({"role": "assistant", "content": content})
                st.rerun()

        with col2:
            feedback = st.text_area("修改意见", placeholder="输入您的修改建议...", key="approval_feedback")
            if st.button("📝 提交修改意见", use_container_width=True) and feedback:
                result = graph.invoke(Command(resume=feedback), config)
                if result.get("messages"):
                    last_msg = result["messages"][-1]
                    content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                    st.session_state.messages.append({"role": "assistant", "content": content})
                st.rerun()

        with col3:
            if st.button("❌ 拒绝方案", use_container_width=True):
                result = graph.invoke(Command(resume="reject - 请重新生成方案"), config)
                if result.get("messages"):
                    last_msg = result["messages"][-1]
                    content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                    st.session_state.messages.append({"role": "assistant", "content": content})
                st.rerun()


# ─── 底部信息 ────────────────────────────────────────────

st.divider()
st.caption(
    f"💾 持久化: {db_path} | "
    "🧠 SQLite Checkpointer | "
    "🔀 条件路由 | "
    "👤 Human-in-the-Loop"
)
