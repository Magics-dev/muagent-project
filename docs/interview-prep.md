# 🎯 面试准备 — 多角色协作智能客服系统

> 熟记以下内容，你就能自信地说这个项目是你写的。

---

## 1. 一句话概括（面试开场）

> "我用 LangGraph 框架构建了一个**多角色协作智能客服系统**，包含 5 个不同职责的 AI Agent，通过**条件路由**动态决策处理路径，用 SQLite 实现**多轮对话记忆持久化**，并在关键节点加入了 **Human-in-the-Loop 人工审批机制**。同时提供了 CLI 和 Streamlit Web 两种交互界面。"

---

## 2. 核心技术栈（必须背出）

| 技术 | 角色 |
|------|------|
| **LangGraph** | Agent 编排框架，用有向图(Graph)组织多个 Agent 的协作流程 |
| **LangChain** | LLM 调用的统一抽象层 |
| **langchain-openai** | 兼容 OpenAI 协议的 LLM 调用（可切换 DeepSeek 等） |
| **SQLite + SqliteSaver** | 对话状态持久化，实现多轮对话记忆 |
| **DuckDuckGo Search** | 免费的网页搜索工具（无需 API Key） |
| **Streamlit** | Web UI 框架，纯 Python 的图形界面 |
| **Python dotenv** | 环境变量管理，保护 API Key 安全 |

---

## 3. 系统架构（必须能画出来讲）

```
用户输入 → 接待员 → 分析师(调用工具) → 路由器 → 专家 → 人工审批 → 合成师 → 最终回复
                                        ↓
                               (简单问题可跳过专家)
```

**5 个 Agent 角色及其职责：**

| Agent | 职责 | 你会怎么讲 |
|-------|------|-----------|
| 接待员 | 问候客户、收集信息、用正则提取 `[CATEGORY: xxx]` 做问题分类 | "第一个接触用户，相当于现实中的前台，快速判断问题类型" |
| 分析师 | **唯一有工具的 Agent**，调用知识库/搜索/计算器，输出置信度 | "核心诊断引擎，自主决策用哪个工具，两轮 LLM 调用（调工具→总结）" |
| 路由器 | **纯 Python 代码**，非 LLM，根据 category+confidence 决定下一步 | "不是 AI，是我手写的 if-else 条件路由，节省成本且确定性强" |
| 解决方案专家 | 基于分析结果生成分步骤的可执行方案 | "根据问题类型(技术/账单/通用)给出针对性方案" |
| 合成师 | 整合全流程信息，格式化为结构化回复 | "最后一个节点，统一输出格式：问题确认→诊断→方案→后续支持" |

---

## 4. 核心技术难点（面试官必问）

### 4.1 什么是 StateGraph？状态怎么传递？

> "LangGraph 的 StateGraph 是一个**有向图**，节点之间通过**共享状态(State)** 传数据。我用 TypedDict 定义了 CustomerServiceState，包含 messages、problem_category、analysis_notes 等 10 个字段。每个节点只修改它关心的字段，LangGraph 自动合并。messages 用了 `add_messages` reducer，新消息会追加而不是覆盖。"

```python
# 你可以说这是你设计的核心状态
class CustomerServiceState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]  # 自动累积
    problem_category: str        # technical / billing / general
    problem_summary: str
    analysis_notes: dict         # 分析师的结构化笔记
    expert_finding: str          # 专家方案
    final_solution: str          # 最终回复
    needs_human: bool            # 是否需要人工介入
    human_approved: bool         # 人工是否批准
```

### 4.2 条件路由怎么实现的？

> "我用 `add_conditional_edges` 在分析师节点后面加了路由函数 `router_after_analyst()`。逻辑是：
> - 如果 `needs_human=True`（低置信度）→ 进入专家节点
> - 如果 `category='general'` 且高置信度 → **直接跳到合成师**，跳过专家（节省一次 LLM 调用）
> - 技术/账单问题 → 进入专家节点深度处理"

### 4.3 多轮对话记忆怎么做的？

> "使用 LangGraph 的 `SqliteSaver`，每次 `invoke()` 时传入 `thread_id`：
> - 同一个 `thread_id` 的多次调用会**自动累积**消息历史
> - 不同 `thread_id` 之间完全隔离（不同用户互不干扰）
> - 数据存在 `customer_service.db` 文件中
> - 即使程序重启，对话也能从断点恢复"

### 4.4 Human-in-the-Loop 怎么实现？

> "用 LangGraph 的 `interrupt()` 函数。在专家生成方案后、合成师输出最终回复前，系统自动暂停，把方案预览展示给用户。用户可以选择：
> - `approve`：批准，继续执行
> - 输入修改意见：把反馈追加到方案里
> - `reject`：要求重新生成
>
> 恢复方式通过 `Command(resume=...)` 传入用户的选择。"

### 4.5 分析师怎么调用工具的？

> "用 LangChain 的 `bind_tools()` 把 3 个工具绑定到 LLM 上。分析师采用**两轮调用**模式：
> 1. **第一轮**：LLM 分析问题，自主判断需要调用哪个工具，返回 `tool_calls`
> 2. 代码执行工具，把结果包装成 `ToolMessage` 回传
> 3. **第二轮**：LLM 基于工具返回的信息，进行综合分析总结"

### 4.6 3 个外部工具怎么设计的？

> "三个工具都用 LangChain 的 `@tool` 装饰器包装：
> 1. **web_search**：DuckDuckGo 免费搜索，带自动降级（搜索不可用时给友好提示）
> 2. **search_knowledge_base**：本地 JSON 文件（6 个 FAQ + 3 个政策文档），关键词匹配
> 3. **calculator**：用正则白名单做安全过滤的 eval 计算器，只允许数学表达式"

### 4.7 项目文件结构怎么组织的？

> "按模块分层：
> - `state.py` — 状态定义
> - `graph.py` — 图的构建和编译
> - `agents/` — 4 个 Agent 节点（各一个文件）
> - `tools/` — 3 个工具（各一个文件 + `__init__.py` 汇总为 ALL_TOOLS）
> - `config.py` — LLM 单例模式初始化
> - `main.py` — CLI 界面
> - `app.py` — Streamlit Web UI"

---

## 5. 面试常见追问 & 回答

### Q1: 为什么用 LangGraph 而不是自己写逻辑？

> "LangGraph 提供了开箱即用的**状态管理**（TypedDict + reducer）、**持久化**（Checkpointer）和**中断恢复**（interrupt/Command）。自己写也能做，但要处理很多边界情况。LangGraph 把这些抽象得很干净，开发效率高，也是业界趋势。"

### Q2: 如果请求量大了，SQLite 会成为瓶颈吗？

> "会。SQLite 适合单机和开发场景。如果上生产，可以**升级为 PostgresSaver**，LangGraph 原生支持，改一行代码就行。Postgres 支持连接池、读写分离，适合高并发。"

### Q3: 条件路由为什么用纯代码而不用 LLM 判断？

> "两个原因：一是**确定性**——路由逻辑需要可靠，用 if-else 百分百确定；二是**成本和速度**——路由节点不调用 LLM，省了 API 费用和延迟。LLM 的决策交给分析师去做（输出置信度），路由只做简单判断。"

### Q4: 怎么保证工具调用的安全性？

> "calculator 用了正则白名单 `^[\d\s\+\-\*\/\.\(\)\%\^eE]+$`，只允许数学表达式；eval 用了空 `__builtins__` 防止执行任意代码。web_search 只读不写。知识库是本地 JSON 文件，没有 SQL 注入风险。"

### Q5: 如何避免 API Key 泄露？

> "API Key 通过 `.env` 文件注入，`.gitignore` 排除 `.env`，只上传 `.env.example` 模板。代码里用 `python-dotenv` 加载环境变量，有默认值降级。"

### Q6: 这个系统还有什么改进空间？

> "1. 知识库升级为**向量数据库**（ChromaDB），支持语义搜索而非关键词匹配
> 2. 加入 **MCP Server** 获取更多外部工具
> 3. 增加**流式输出**（streaming），提升用户体验
> 4. 增加**多语言支持**
> 5. 接入真实的**工单系统 API**
> 6. 用 PostgresSaver 替代 SQLite 支持生产环境"

---

## 6. 关键代码路径速查（面试时被问"代码在哪"）

| 功能 | 文件 | 行数 |
|------|------|------|
| 状态定义 | `src/state.py` | 11-49 行 |
| 图构建 | `src/graph.py` | 26-180 行 |
| 条件路由 | `src/graph.py` | 26-58 行（router_after_analyst） |
| 人工审批 | `src/graph.py` | 63-94 行（human_approval_node） |
| 接待员 | `src/agents/receptionist.py` | 32-81 行 |
| 分析师（工具调用） | `src/agents/analyst.py` | 36-138 行 |
| 解决方案专家 | `src/agents/solution_expert.py` | 33-78 行 |
| 合成师 | `src/agents/synthesizer.py` | 39-83 行 |
| LLM 配置 | `src/config.py` | 22-39 行 |
| 知识库数据 | `data/knowledge_base.json` | 1-63 行 |
| 工具汇总 | `src/tools/__init__.py` | 1-7 行 |

---

## 7. 30 秒电梯演讲（面试开场常问 "介绍一下这个项目"）

> "这个项目是一个基于 LangGraph 的多智能体协作系统，场景是智能客服。我用 5 个 AI Agent 模拟了一个完整的问题处理流水线：接待员接收并分类用户问题 → 分析师调用搜索工具和知识库进行深度诊断 → 条件路由根据分析结果决定是否需要专家介入 → 专家生成分步骤解决方案 → 最后合成师整合输出结构化的客服回复。
>
> 三个技术亮点：一是用 SQLite 做了对话状态持久化，同一用户的多轮对话可以恢复上下文；二是在方案输出前加了一个 Human-in-the-Loop 审批断点，支持人工审核和修改；三是条件路由用纯代码实现，高置信度的简单问题可以直接跳过专家节点，节省 LLM 调用成本。
>
> 整个系统有 CLI 和 Web 两种使用方式，3 个外部工具都是免费的，零额外成本。"

---

## 8. 快速记忆口诀

```
五个角色一条线，接待分析专家链
分析带工具三个，搜索知识计算全
条件路由分路径，简单直走复杂转
SQLite 记对话，同一 thread 能续断
关键节点人审批，interrupt 来暂停
双界面 CLI 和 Web，环境变量保安全
```
