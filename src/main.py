"""
CLI 入口 - 多角色协作智能客服系统

运行方式：
  cd src && python main.py
  # 或
  python -m src.main  (从项目根目录)
"""
import sys
import uuid
from pathlib import Path

# 确保项目根目录在 sys.path 中（兼容多种运行方式）
_project_root = Path(__file__).parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from langchain_core.messages import HumanMessage
from langgraph.types import Command
from src.graph import compile_graph, create_sqlite_checkpointer


def print_banner():
    """打印欢迎横幅"""
    print("\n" + "=" * 60)
    print("   🤖 多角色协作智能客服系统 (LangGraph)")
    print("   Agent: 接待员 → 分析师 → 专家 → 合成师")
    print("=" * 60)
    print("  输入 'quit' 退出 | 'new' 新会话 | 'help' 帮助")
    print("=" * 60 + "\n")


def print_state_info(state: dict):
    """打印当前状态信息（调试用）"""
    print("\n" + "-" * 50)
    print("📊 当前状态:")
    print(f"   分类: {state.get('problem_category', 'N/A')}")
    print(f"   置信度: {state.get('analysis_notes', {}).get('confidence', 'N/A')}")
    print(f"   需人工: {state.get('needs_human', False)}")
    print(f"   已批准: {state.get('human_approved', False)}")
    print(f"   状态: {state.get('resolution_status', 'N/A')}")
    print("-" * 50 + "\n")


def handle_graph_interaction(graph, config, user_input: str, is_interrupted: bool = False):
    """处理与图的交互

    Args:
        graph: 编译后的 LangGraph
        config: 配置（含 thread_id）
        user_input: 用户输入
        is_interrupted: 图是否处于中断状态（等待人工审批）

    Returns:
        执行后的状态
    """
    if is_interrupted:
        # 处理人工审批：将用户输入作为审批结果
        print("🔔 处理您的审批反馈...")
        result = graph.invoke(Command(resume=user_input), config)
    else:
        # 正常的新问题
        print("🔄 处理中...")
        input_data = {"messages": [HumanMessage(content=user_input)]}
        result = graph.invoke(input_data, config)

    # 显示最后一条回复
    if result.get("messages"):
        last_msg = result["messages"][-1]
        content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
        print(f"\n🤖 客服: {content}\n")

    return result


def main():
    """主函数：CLI 交互循环"""
    print_banner()

    # 初始化图（带 SQLite 持久化）
    db_path = _project_root / "src" / "customer_service.db"
    checkpointer = create_sqlite_checkpointer(str(db_path))
    graph = compile_graph(checkpointer=checkpointer, use_human_in_the_loop=True)

    # 会话管理
    session_id = str(uuid.uuid4())[:8]
    config = {"configurable": {"thread_id": session_id}}

    print(f"📝 会话 ID: {session_id}")
    print(f"💾 持久化: {db_path}")
    print()

    while True:
        try:
            user_input = input("👤 您: ").strip()

            if not user_input:
                continue

            # ── 命令处理 ──
            if user_input.lower() == "quit":
                print("\n👋 感谢使用智能客服系统，再见！\n")
                break

            if user_input.lower() == "new":
                session_id = str(uuid.uuid4())[:8]
                config = {"configurable": {"thread_id": session_id}}
                print(f"\n🆕 新会话已创建: {session_id}\n")
                continue

            if user_input.lower() == "help":
                print("""
┌──────────────────────────────────────┐
│ 📖 帮助                              │
├──────────────────────────────────────┤
│ quit  - 退出系统                     │
│ new   - 开始新会话                   │
│ info  - 查看当前状态                 │
│ help  - 显示此帮助                   │
│                                      │
│ 💡 试试这些例子：                    │
│ • 我无法登录系统，一直提示密码错误   │
│ • 我想申请退款，要怎么操作？         │
│ • 系统页面加载太慢了                 │
│ • 我的文件突然找不到了               │
│ • 我想联系人工客服                   │
└──────────────────────────────────────┘
""")
                continue

            if user_input.lower() == "info":
                current_state = graph.get_state(config)
                if current_state and current_state.values:
                    print_state_info(current_state.values)
                else:
                    print("\n📊 暂无状态信息\n")
                continue

            # ── 核心交互逻辑 ──
            try:
                # 检查图状态：是否在等待人工审批
                current_state = graph.get_state(config)
                is_interrupted = (
                    current_state is not None
                    and current_state.next
                    and "human_approval" in current_state.next
                )

                if is_interrupted:
                    print("\n⏸️  系统等待方案审核中...")
                    print("   您可以输入 'approve' 批准, 'reject' 拒绝, 或输入修改意见")

                result = handle_graph_interaction(
                    graph, config, user_input, is_interrupted
                )

                # 检查执行后是否触发新的中断
                current_state = graph.get_state(config)
                if current_state and current_state.next and "human_approval" in current_state.next:
                    print("⏸️  系统已暂停，等待方案审核...")
                    print("   输入 'approve' 批准 / 修改意见 / 'reject' 拒绝:")
                    approval = input("🔔 审批: ").strip()
                    if approval:
                        result = graph.invoke(Command(resume=approval), config)
                        if result.get("messages"):
                            last_msg = result["messages"][-1]
                            content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                            print(f"\n🤖 客服: {content}\n")

                # 打印状态摘要
                if result:
                    print_state_info(result)

            except Exception as e:
                print(f"\n❌ 处理错误: {str(e)}\n")
                import traceback
                traceback.print_exc()

        except KeyboardInterrupt:
            print("\n\n👋 再见！\n")
            break
        except EOFError:
            break


if __name__ == "__main__":
    main()
