# 新版多代理系统说明文档

## 📋 概述

本项目已基于 **LangChain 1.0+** 和 **LangGraph 1.0+** 的最新规范进行了重构，采用了官方推荐的 **Supervisor 模式**。

## 🆕 新旧版本对比

### 旧版本（`all_agent.py`, `graph.py`）
- ❌ 使用手动构建的 `StateGraph`
- ❌ 使用 `MemorySaver`（旧版命名）
- ❌ 复杂的图结构手动管理
- ❌ 需要手动处理节点和边
- ❌ 代码冗长，难以维护

### 新版本（`agents_new.py`, `graph_new.py`）
- ✅ 使用 `create_agent` API（官方推荐）
- ✅ 使用 `InMemorySaver`（最新命名）
- ✅ 自动化的图结构管理
- ✅ 简洁的代码，易于理解
- ✅ 完全符合最新文档规范

## 📁 文件结构

```
graph_chat/
├── agents_new.py              # 新版多代理实现（无 HITL）
├── graph_new.py               # 新版图结构和交互式运行
├── agents_with_hitl.py        # 带 Human-in-the-Loop 的多代理实现
├── graph_with_hitl.py         # 带 HITL 的交互式运行
├── README_NEW_VERSION.md      # 本文档
│
├── all_agent.py               # 旧版（保留作为参考）
├── graph.py                   # 旧版（保留作为参考）
└── fetch_user_info_node.py    # 用户信息获取节点（通用）
```

## 🚀 快速开始

### 1. 基础版本（无人工审批）

```python
# 运行基础版本
python graph_chat/graph_new.py
```

**特点：**
- 所有操作自动执行
- 适合开发和测试
- 快速响应

### 2. 高级版本（带人工审批）

```python
# 运行带 HITL 的版本
python graph_chat/graph_with_hitl.py
```

**特点：**
- 敏感操作（预订、更新、取消）需要人工审批
- 支持批准（approve）、编辑（edit）、拒绝（reject）
- 适合生产环境

## 🏗️ 架构设计

### Supervisor 模式

```
                    ┌─────────────────┐
                    │   Supervisor    │
                    │     Agent       │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
      ┌───────────┐  ┌───────────┐  ┌───────────┐
      │ Research  │  │  Flight   │  │  Hotel    │
      │  Agent    │  │  Agent    │  │  Agent    │
      └───────────┘  └───────────┘  └───────────┘
              │              │              │
              ▼              ▼              ▼
      ┌───────────┐  ┌───────────┐  ┌───────────┐
      │ Car Rental│  │ Excursion │  │           │
      │  Agent    │  │  Agent    │  │           │
      └───────────┘  └───────────┘  └───────────┘
```

### 核心组件

#### 1. **Supervisor Agent**
- 协调所有子代理
- 理解用户意图
- 路由请求到合适的子代理
- 整合响应

#### 2. **子代理（Specialized Agents）**
- **Research Agent**: 搜索旅行信息
- **Flight Booking Agent**: 管理航班
- **Hotel Booking Agent**: 管理酒店
- **Car Rental Agent**: 管理租车
- **Excursion Booking Agent**: 管理旅行项目

## 🔧 关键技术点

### 1. 使用 `create_agent` API

```python
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

agent = create_agent(
    model=qwen3_max,
    tools=[tool1, tool2],
    system_prompt="你的提示词",
    checkpointer=InMemorySaver(),  # 最新命名
)
```

### 2. Human-in-the-Loop 中间件

```python
from langchain.agents.middleware import HumanInTheLoopMiddleware

agent = create_agent(
    model=qwen3_max,
    tools=[sensitive_tool],
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "sensitive_tool": True,  # 需要审批
                "safe_tool": False,      # 不需要审批
            },
            description_prefix="操作等待审批",
        ),
    ],
    checkpointer=InMemorySaver(),  # HITL 必须使用 checkpointer
)
```

### 3. 中断恢复机制

```python
from langgraph.types import Command

# 检查是否有中断
current_state = agent.get_state(config)
if current_state.next:
    # 恢复执行
    agent.stream(
        Command(resume={"decisions": [{"type": "approve"}]}),
        config=config
    )
```

## 📊 与最新文档的符合性

| 特性 | 旧版本 | 新版本 | 官方文档 |
|------|--------|--------|----------|
| Agent 创建 | ❌ 手动 | ✅ `create_agent` | ✅ |
| Checkpointer | ⚠️ `MemorySaver` | ✅ `InMemorySaver` | ✅ |
| HITL 中间件 | ❌ 无 | ✅ `HumanInTheLoopMiddleware` | ✅ |
| Command 恢复 | ⚠️ 部分支持 | ✅ 完整支持 | ✅ |
| Supervisor 模式 | ⚠️ 自定义 | ✅ 标准实现 | ✅ |

## 🎯 使用示例

### 示例 1: 搜索航班（只读操作）

```
用户：搜索从北京到上海的航班

AI: 好的，我来帮您搜索从北京到上海的航班...
[自动执行，无需审批]
```

### 示例 2: 取消机票（敏感操作）

```
用户：取消我的机票，票号是0005432000987

⚠️  需要审批: cancel_ticket
参数: {
  "ticket_no": "0005432000987"
}
请输入决策 (approve/edit/reject): approve

✅ 已批准
机票已成功取消。
```

### 示例 3: 编辑操作参数

```
用户：预订酒店ID为123的酒店

⚠️  需要审批: book_hotel
参数: {
  "hotel_id": 123
}
请输入决策 (approve/edit/reject): edit

请输入修改后的参数（JSON格式）:
当前参数: {"hotel_id": 123}
新参数: {"hotel_id": 456}

✏️ 已修改为: {"hotel_id": 456}
酒店 456 成功预订。
```

## 🔍 代码对比

### 旧版本创建 Agent

```python
# 旧版：复杂的手动构建
from langgraph.graph import StateGraph, MessagesState

graph = StateGraph(MessagesState)
graph.add_node('agent1', agent1_function)
graph.add_node('agent2', agent2_function)
graph.add_edge(START, 'agent1')
graph.add_edge('agent1', 'agent2')
graph = graph.compile(checkpointer=MemorySaver())
```

### 新版本创建 Agent

```python
# 新版：简洁的 API 调用
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

agent = create_agent(
    model=qwen3_max,
    tools=[tool1, tool2],
    system_prompt="提示词",
    checkpointer=InMemorySaver(),
)
```

## 📚 参考文档

- [LangChain Agents 官方文档](https://docs.langchain.com/oss/python/langchain/agents)
- [Supervisor 模式教程](https://docs.langchain.com/oss/python/langchain/supervisor)
- [Human-in-the-Loop 指南](https://docs.langchain.com/oss/python/langchain/human-in-the-loop)
- [LangGraph 持久化](https://docs.langchain.com/oss/python/langgraph/persistence)

## 🚨 重要注意事项

### 1. Checkpointer 命名变更
- ❌ 旧版：`MemorySaver`
- ✅ 新版：`InMemorySaver`

### 2. HITL 必须使用 Checkpointer
```python
# ❌ 错误：HITL 没有 checkpointer
agent = create_agent(
    model=model,
    tools=[tool],
    middleware=[HumanInTheLoopMiddleware(...)],
    # 缺少 checkpointer！
)

# ✅ 正确：HITL 必须有 checkpointer
agent = create_agent(
    model=model,
    tools=[tool],
    middleware=[HumanInTheLoopMiddleware(...)],
    checkpointer=InMemorySaver(),  # 必须！
)
```

### 3. 只在 Supervisor 添加 Checkpointer
根据官方最佳实践，只需要在顶层 Supervisor Agent 添加 checkpointer，子 agent 会自动继承。

## 🎓 学习路径

1. **基础理解**：先运行 `graph_new.py`，理解基本流程
2. **HITL 学习**：运行 `graph_with_hitl.py`，体验人工审批
3. **代码研读**：对比 `agents_new.py` 和旧版 `all_agent.py`
4. **自定义扩展**：基于新版本添加自己的 agent 和工具

## 💡 最佳实践

1. **使用 `create_agent` 而非手动构建图**
2. **敏感操作添加 HITL 中间件**
3. **只在 Supervisor 使用 checkpointer**
4. **使用 `InMemorySaver` 而非 `MemorySaver`**
5. **工具描述要清晰明确**
6. **Prompt 要包含完整的职责说明**

## 🐛 常见问题

### Q1: 为什么要重构？
A: 旧版本使用了过时的 API 和模式，新版本完全符合 LangChain 1.0+ 的最新规范，更简洁、更易维护。

### Q2: 旧版本还能用吗？
A: 可以，但建议迁移到新版本。旧版本文件保留作为参考。

### Q3: 如何添加新的 Agent？
A: 在 `agents_new.py` 中使用 `create_agent` 创建，然后包装为工具添加到 Supervisor。

### Q4: HITL 如何工作？
A: 当工具被标记为需要审批时，执行会暂停，等待人工决策（approve/edit/reject），然后恢复执行。

## 📝 更新日志

### v2.0.0 (2025-10-26)
- ✨ 基于 LangChain 1.0+ 完全重构
- ✨ 采用 Supervisor 模式
- ✨ 添加 Human-in-the-Loop 支持
- ✨ 使用 `create_agent` API
- ✨ 更新为 `InMemorySaver`
- 📚 完善文档和示例

---

**作者**: AI Assistant  
**最后更新**: 2025-10-26  
**版本**: 2.0.0

