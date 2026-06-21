# 多角色协作智能客服系统 - 架构设计文档

## 1. 概述

本系统基于 **LangGraph** 框架构建，实现了一个多角色协作的智能客服系统。系统通过 StateGraph 将有状态的多 Agent 协作以图结构编排，实现了从问题接收到解决的全流程自动化。

## 2. 设计目标

- **多角色协作**：不同 Agent 各司其职，形成流水线式的问题处理流程
- **状态可追溯**：所有对话和处理状态通过 LangGraph Checkpointer 持久化
- **智能路由**：根据问题类型和分析结果动态选择处理路径
- **人机协同**：关键决策点支持人工介入和审批

## 3. 核心技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| LangGraph | ≥1.2.0 | Agent 编排框架 |
| langgraph-checkpoint-sqlite | ≥3.1.0 | SQLite 持久化 |
| LangChain | ≥1.3.0 | LLM 调用抽象 |
| langchain-openai | ≥0.3.0 | OpenAI 模型集成 |
| Streamlit | ≥1.35.0 | Web UI |
| DuckDuckGo Search | ≥6.0.0 | 网页搜索工具 |

## 4. 系统架构

### 4.1 整体架构图

```
┌─────────────────────────────────────────────────────────┐
│                      表示层 (Presentation)                │
│  ┌──────────────┐              ┌────────────────────┐    │
│  │  CLI (main.py)│              │ Streamlit (app.py) │    │
│  └──────┬───────┘              └────────┬───────────┘    │
│         │                               │                │
├─────────┼───────────────────────────────┼────────────────┤
│         │        应用层 (Application)     │                │
│  ┌──────▼───────────────────────────────▼──────────┐     │
│  │              LangGraph StateGraph                 │     │
│  │  ┌────────────────────────────────────────────┐  │     │
│  │  │  节点: Receptionist → Analyst → Expert →   │  │     │
│  │  │        Synthesizer                          │  │     │
│  │  │  路由: conditional_edges (动态决策)          │  │     │
│  │  │  中断: Human-in-the-Loop (审批断点)          │  │     │
│  │  └────────────────────────────────────────────┘  │     │
│  └─────────────────────────────────────────────────┘     │
│                                                          │
├──────────────────────────────────────────────────────────┤
│                      基础设施层 (Infrastructure)           │
│  ┌───────────┐  ┌────────────┐  ┌──────────────────┐    │
│  │  SQLite   │  │  DuckDuckGo │  │  Knowledge Base  │    │
│  │ Checkpoint│  │   Search    │  │   (JSON)         │    │
│  └───────────┘  └────────────┘  └──────────────────┘    │
└──────────────────────────────────────────────────────────┘
```

### 4.2 数据流

```
User Input
    │
    ▼
[Receptionist] ──→ 分类问题, 提取摘要
    │
    ▼
[Analyst] ──→ 调用工具, 深入分析
    │            ├── search_knowledge_base()
    │            ├── web_search()
    │            └── calculator()
    │
    ▼
[Router] ──→ condition: problem_category + confidence
    │              ├── general + high = skip expert
    │              └── technical/billing/low = go expert
    ▼
[Solution Expert] ──→ 生成专业解决方案
    │
    ▼
[Human Approval] ──→ interrupt() 等待人工确认
    │
    ▼
[Synthesizer] ──→ 整合输出, 格式化最终回复
    │
    ▼
Final Response
```

## 5. 核心模块设计

### 5.1 状态管理 (`state.py`)

使用 `TypedDict` 定义共享状态，通过 `Annotated[list, add_messages]` 实现消息的自动累积：

```python
class CustomerServiceState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]  # 对话历史（累积）
    session_id: str          # 会话ID
    user_info: dict          # 用户信息
    problem_category: str    # 问题分类
    problem_summary: str     # 问题摘要
    analysis_notes: dict     # 分析笔记
    expert_finding: str      # 专家诊断
    final_solution: str      # 最终方案
    resolution_status: str   # 处理状态
    needs_human: bool        # 是否需要人工
    human_approved: bool     # 人工是否批准
```

### 5.2 条件路由 (`graph.py`)

使用 `add_conditional_edges` 实现基于状态的路由决策：

```python
def router_after_analyst(state) -> Literal["solution_expert", "synthesizer"]:
    """基于分析结果决定下一步"""
    if state.get("needs_human"):
        return "solution_expert"       # 低置信度 → 专家深度处理
    if category == "general" and confidence == "high":
        return "synthesizer"           # 简单问题 → 直接合成
    return "solution_expert"           # 技术/账单 → 专家处理
```

### 5.3 记忆持久化

使用 `SqliteSaver` 实现对话状态的持久化：

- **存储引擎**: SQLite（本地文件 `customer_service.db`）
- **隔离机制**: 通过 `thread_id` 隔离不同会话
- **恢复能力**: 同一 `thread_id` 下多轮对话自动累积上下文
- **历史回溯**: 支持 `get_state_history()` 查看历史状态

### 5.4 Human-in-the-Loop

使用 LangGraph `interrupt()` 机制在方案合成前暂停：

```python
def human_approval_node(state):
    approval = interrupt({
        "message": "方案已生成，请审核",
        "solution_preview": expert_finding[:300],
    })
    # 用户输入 approve/reject/修改意见
```

恢复方式：
- CLI: 用户输入 `approve`/`reject`/修改意见
- Web: 点击按钮 + 输入反馈

## 6. Agent 设计

### 6.1 接待员 (Receptionist)
- **定位**: 客户交互的第一触点
- **输入**: 用户原始消息
- **输出**: 分类标签 + 问题摘要
- **策略**: 友好问候 → 信息收集 → 快速分类

### 6.2 问题分析师 (Analyst)
- **定位**: 核心分析引擎
- **工具**: 全部 3 个外部工具
- **流程**: 搜索知识库 → 必要时搜索网络 → 计算相关 → 输出分析结论
- **决策**: 评估置信度，标记是否需要人工介入

### 6.3 路由器 (Router)
- **定位**: 纯逻辑决策节点（非 LLM Agent）
- **输入**: 问题分类 + 置信度
- **逻辑**: if-else 条件判断
- **输出**: 下一个节点名称

### 6.4 解决方案专家 (Solution Expert)
- **定位**: 专业方案制定
- **输入**: 分析结果 + 问题上下文
- **输出**: 分步骤的可执行解决方案

### 6.5 方案合成师 (Synthesizer)
- **定位**: 最终输出格式化
- **输入**: 全流程信息汇总
- **输出**: 结构化的最终客服回复
- **特点**: 包含问题确认、方案、后续支持、注意事项

## 7. 外部工具

| 工具 | 类型 | 说明 |
|------|------|------|
| `web_search` | 搜索 | DuckDuckGo 免费网页搜索 |
| `search_knowledge_base` | 知识库 | 本地 JSON 关键词匹配检索 |
| `calculator` | 计算 | 安全表达式求值（仅数学运算） |

## 8. 部署与扩展

### 8.1 本地运行
```bash
# CLI
python src/main.py

# Web
streamlit run src/app.py
```

### 8.2 扩展方向
- 知识库升级为向量数据库（ChromaDB/Pinecone）
- 接入 MCP Server 获取更多工具
- 升级为 PostgresSaver 用于生产环境
- 增加更多专家角色（退换货专家、投诉处理专家等）
- 集成语音转文字和文字转语音

## 9. 技术亮点

1. **状态驱动**: 所有节点间通过统一的 TypedDict 状态传递数据
2. **条件路由**: 基于分析结果动态选择处理路径，提升效率
3. **持久记忆**: SQLite Checkpointer 实现对话的持久化和恢复
4. **人机协同**: interrupt 机制在关键决策点暂停等待人工确认
5. **工具集成**: 分析师可自主决策使用哪个工具
6. **双界面**: CLI 方便调试，Streamlit 提供友好的用户体验
