# 🚀 LangGraph 多角色协作智能客服系统

基于 **LangGraph** 构建的多角色协作智能体系统，实现智能客服场景下的自动化问题处理。

> 🎓 **课程作业**：多智能体协作系统

## ✨ 核心特性

| 特性 | 实现 |
|------|------|
| 🤖 **5 个角色 Agent** | 接待员 → 分析师 → 专家 → 合成师 + 条件路由 |
| 🔀 **条件路由** | 根据问题类别和置信度动态决策 |
| 🧠 **记忆持久化** | SQLite Checkpointer，支持多轮对话 |
| 👤 **人机协同** | Human-in-the-Loop 方案审核 |
| 🔧 **3 个外部工具** | 网页搜索、知识库检索、计算器 |
| 🖥️ **双界面** | CLI 命令行 + Streamlit Web UI |

## 🏗️ 系统架构

```
┌──────────────┐    ┌──────────┐    ┌──────────┐
│  Receptionist │───▶│  Analyst  │───▶│  Router  │
│    (接待员)    │    │  (分析师)  │    │  (路由器)  │
└──────────────┘    └──────────┘    └────┬─────┘
                                         │
                          ┌──────────────┤
                          ▼              ▼
                   ┌────────────┐ ┌────────────┐
                   │ Solution   │ │ Synthesizer│
                   │ Expert     │ │ (合成师)    │
                   │ (专家)      │ └─────┬──────┘
                   └─────┬──────┘       │
                         │       ┌──────▼──────┐
                         └──────▶│   Human     │
                                 │ Approval    │
                                 │ (人工审批)   │
                                 └─────────────┘
```

## 📋 Agent 角色说明

| 角色 | 职责 | 工具权限 |
|------|------|----------|
| **接待员** (Receptionist) | 问候客户、收集信息、问题分类 | 无 |
| **问题分析师** (Analyst) | 深入分析、调用工具、诊断问题 | ✅ 全部工具 |
| **路由器** (Router) | 根据分析结果条件路由决策 | 无（纯逻辑） |
| **解决方案专家** (Expert) | 制定具体可操作的解决方案 | 无 |
| **方案合成师** (Synthesizer) | 整合输出、格式化客服回复 | 无 |

## 🔧 外部工具

1. **网页搜索** (`web_search`) - DuckDuckGo 免费搜索
2. **知识库检索** (`search_knowledge_base`) - 本地 JSON FAQ/政策文档
3. **计算器** (`calculator`) - 安全表达式计算

## 📦 安装

### 1. 克隆仓库

```bash
git clone <your-github-repo-url>
cd muagentProject
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的 OpenAI API Key
# OPENAI_API_KEY=sk-your-api-key-here
# 如使用 DeepSeek 等国内模型：
# OPENAI_BASE_URL=https://api.deepseek.com/v1
# LLM_MODEL=deepseek-chat
```

### 环境变量说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `OPENAI_API_KEY` | API 密钥（**必填**） | - |
| `OPENAI_BASE_URL` | API 基础 URL | `https://api.openai.com/v1` |
| `LLM_MODEL` | 模型名称 | `gpt-4o-mini` |

## 🚀 运行

### CLI 命令行模式

```bash
cd src
python main.py
```

```
👤 您: 我无法登录系统，一直提示密码错误

🤖 客服: 您好！我是您的智能客服助手。我了解到您遇到了登录问题...
```

### Streamlit Web 界面

```bash
streamlit run src/app.py
```

浏览器访问 `http://localhost:8501`

## 🎬 演示流程

1. **启动系统** → 2. **输入问题** → 3. **观察多角色协作** → 4. **查看状态变化** → 5. **人工审批** → 6. **获得最终方案**

## 📁 项目结构

```
muagentProject/
├── README.md                    # 本文件
├── requirements.txt             # 依赖清单
├── .env.example                 # 环境变量模板
├── docs/
│   └── architecture.md          # 架构设计文档
├── data/
│   └── knowledge_base.json      # 知识库（FAQ + 政策）
├── src/
│   ├── main.py                  # CLI 入口
│   ├── app.py                   # Streamlit UI
│   ├── config.py                # LLM 配置
│   ├── state.py                 # 状态定义
│   ├── graph.py                 # LangGraph 图构建
│   ├── agents/
│   │   ├── receptionist.py      # 接待员
│   │   ├── analyst.py           # 问题分析师
│   │   ├── solution_expert.py   # 解决方案专家
│   │   └── synthesizer.py       # 方案合成师
│   └── tools/
│       ├── web_search.py        # 网页搜索
│       ├── knowledge_base.py    # 知识库检索
│       └── calculator.py        # 计算器
```

## 🎯 评分对照

| 评分项 | 占比 | 本项目实现 |
|--------|------|-----------|
| 功能完整性 | 40% | 5 Agent + 3 Tools + 条件路由 + 持久化 + HITL |
| 代码质量 | 20% | 模块化设计、类型注解、完整文档 |
| 架构设计 | 20% | LangGraph StateGraph、条件边、Checkpointer |
| 创新性 | 10% | 人机协同断点、双界面(CLI+Web) |
| 文档完善度 | 10% | README + 架构文档 + 代码注释 |

## 📄 许可

MIT License
