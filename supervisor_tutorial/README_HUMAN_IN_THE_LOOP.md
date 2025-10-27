# Human-in-the-Loop 官方实现说明

## 📚 概述

本教程使用 LangChain 官方的 `HumanInTheLoopMiddleware` 中间件来实现人工审核功能。

## 🔑 关键组件

### 1. HumanInTheLoopMiddleware

```python
from langchain.agents.middleware import HumanInTheLoopMiddleware
```

这是 LangChain 提供的官方中间件，用于在 Agent 执行特定工具前暂停并等待用户审核。

### 2. 基本用法

```python
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import MemorySaver

# 创建带中间件的 Agent
agent = create_agent(
    model,
    tools=[tool1, tool2],
    system_prompt="...",
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"tool_name": True},  # 指定需要审核的工具
            description_prefix="Operation pending approval",  # 审核提示前缀
        ),
    ],
)

# Supervisor 需要添加 checkpointer
supervisor = create_agent(
    model,
    tools=[wrapped_tool1, wrapped_tool2],
    system_prompt="...",
    checkpointer=MemorySaver(),  # 必需！用于保存状态
)
```

## 📋 完整示例

### Step 1: 创建带中间件的子代理

```python
# 日历代理 - 在创建事件前需要审核
calendar_agent = create_agent(
    model,
    tools=[create_calendar_event, get_available_time_slots],
    system_prompt=CALENDAR_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"create_calendar_event": True},  # 只审核这个工具
            description_prefix="Calendar event pending approval",
        ),
    ],
)

# 邮件代理 - 在发送邮件前需要审核
email_agent = create_agent(
    model,
    tools=[send_email],
    system_prompt=EMAIL_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"send_email": True},
            description_prefix="Outbound email pending approval",
        ),
    ],
)
```

### Step 2: 包装为工具

```python
@tool
def schedule_event(request: str) -> str:
    """使用自然语言安排日历事件。"""
    result = calendar_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    return result["messages"][-1].content

@tool
def manage_email(request: str) -> str:
    """管理邮件发送。"""
    result = email_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    return result["messages"][-1].content
```

### Step 3: 创建 Supervisor（必须添加 checkpointer）

```python
from langgraph.checkpoint.memory import MemorySaver

supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email],
    system_prompt=SUPERVISOR_PROMPT,
    checkpointer=MemorySaver(),  # ⚠️ 必需！
)
```

### Step 4: 运行并处理中断

```python
from langgraph.types import Command

# 配置（必须包含 thread_id）
config = {"configurable": {"thread_id": "session-123"}}

# 第一阶段：执行到审核点
interrupts = []
for step in supervisor_agent.stream(
    {"messages": [{"role": "user", "content": query}]},
    config,
    stream_mode="updates"  # 使用 updates 模式
):
    for update in step.values():
        if isinstance(update, dict):
            # 正常消息
            for message in update.get("messages", []):
                message.pretty_print()
        else:
            # 中断事件
            interrupt_ = update[0]
            interrupts.append(interrupt_)
            print(f"⏸️ INTERRUPTED: {interrupt_.id}")

# 第二阶段：处理审核
if interrupts:
    # 检查待审核的操作
    for interrupt_ in interrupts:
        for request in interrupt_.value["action_requests"]:
            print(f"描述: {request['description']}")
            print(f"工具: {request['tool']}")
            print(f"参数: {request['arguments']}")
    
    # 用户决策
    resume = {}
    for interrupt_ in interrupts:
        # 选项 1: 批准
        resume[interrupt_.id] = {"decisions": [{"type": "approve"}]}
        
        # 选项 2: 拒绝
        # resume[interrupt_.id] = {"decisions": [{"type": "reject"}]}
        
        # 选项 3: 修改
        # edited_action = interrupt_.value["action_requests"][0].copy()
        # edited_action["arguments"]["subject"] = "新主题"
        # resume[interrupt_.id] = {
        #     "decisions": [{"type": "edit", "edited_action": edited_action}]
        # }
    
    # 继续执行
    for step in supervisor_agent.stream(
        Command(resume=resume),  # 使用 Command 传递决策
        config,
        stream_mode="updates"
    ):
        for update in step.values():
            if isinstance(update, dict):
                for message in update.get("messages", []):
                    message.pretty_print()
```

## 🎯 关键参数说明

### `interrupt_on`

```python
interrupt_on={"tool_name": True}
```

- **类型**: `dict[str, bool]`
- **作用**: 指定哪些工具需要在执行前中断
- **示例**:
  ```python
  # 只审核 send_email
  interrupt_on={"send_email": True}
  
  # 审核多个工具
  interrupt_on={
      "send_email": True,
      "delete_data": True,
      "make_payment": True
  }
  ```

### `description_prefix`

```python
description_prefix="Operation pending approval"
```

- **类型**: `str`
- **作用**: 中断时显示的描述前缀
- **示例**:
  ```python
  description_prefix="Calendar event pending approval"
  # 显示: "Calendar event pending approval\n\nTool: create_calendar_event\nArgs: {...}"
  ```

### `checkpointer`

```python
checkpointer=MemorySaver()
```

- **类型**: `BaseCheckpointSaver`
- **作用**: 保存 Agent 状态，支持中断和恢复
- **必需**: 在 Supervisor 中必须添加
- **选项**:
  - `MemorySaver()`: 内存存储（仅用于开发）
  - `SqliteSaver()`: SQLite 持久化存储
  - 自定义实现

### `config`

```python
config = {"configurable": {"thread_id": "session-123"}}
```

- **类型**: `dict`
- **作用**: 配置信息，必须包含 `thread_id`
- **thread_id**: 用于标识会话，支持多用户并发

## 🔄 用户决策类型

### 1. 批准 (Approve)

```python
resume[interrupt_id] = {"decisions": [{"type": "approve"}]}
```

执行原始操作，不做任何修改。

### 2. 拒绝 (Reject)

```python
resume[interrupt_id] = {"decisions": [{"type": "reject"}]}
```

取消操作，不执行。

### 3. 修改 (Edit)

```python
edited_action = interrupt_.value["action_requests"][0].copy()
edited_action["arguments"]["subject"] = "新主题"  # 修改参数
resume[interrupt_id] = {
    "decisions": [{"type": "edit", "edited_action": edited_action}]
}
```

修改参数后执行。

## 📁 文件结构

```
supervisor_tutorial/
├── step1_define_tools.py              # 定义基础工具
├── step2_create_sub_agents.py         # 创建子代理（无审核）
├── step3_wrap_as_tools.py             # 包装为工具
├── step4_create_supervisor.py         # 创建 Supervisor（无审核）
├── step5_human_in_the_loop_official.py # ⭐ 官方中间件实现
├── step6_advanced_context.py          # 高级功能（带中间件）
├── step7_complete_example.py          # 完整示例（带中间件）
└── README_HUMAN_IN_THE_LOOP.md        # 本文档
```

## ⚠️ 常见问题

### Q1: 为什么 Supervisor 必须添加 `checkpointer`？

**A**: 因为中断机制需要保存状态。当子代理中断时，Supervisor 需要记住当前的执行状态，等待用户决策后才能继续。

### Q2: `stream_mode="updates"` 是什么？

**A**: 这是 LangGraph 的流式模式：
- `"values"`: 返回完整状态（默认）
- `"updates"`: 只返回更新的部分（推荐用于中断）

### Q3: 如何在生产环境中使用？

**A**: 
1. 使用持久化存储：
   ```python
   from langgraph.checkpoint.sqlite import SqliteSaver
   checkpointer = SqliteSaver("checkpoints.db")
   ```

2. 实现真实的审核界面（Web/CLI）

3. 添加超时机制

4. 记录审核日志

### Q4: 可以选择性审核吗？

**A**: 可以！通过 `interrupt_on` 参数：
```python
# 只审核高风险操作
middleware=[
    HumanInTheLoopMiddleware(
        interrupt_on={
            "send_email": True,      # 审核
            "delete_data": True,     # 审核
            "read_data": False,      # 不审核
        },
    ),
]
```

## 🎓 学习顺序

1. ✅ `step1_define_tools.py` - 理解工具定义
2. ✅ `step2_create_sub_agents.py` - 理解子代理
3. ✅ `step3_wrap_as_tools.py` - 理解工具包装
4. ✅ `step4_create_supervisor.py` - 理解 Supervisor
5. ⭐ `step5_human_in_the_loop_official.py` - **官方中间件实现**
6. ✅ `step6_advanced_context.py` - 高级功能
7. ✅ `step7_complete_example.py` - 完整示例

## 📚 参考资料

- [LangChain 官方文档 - Supervisor Agent](https://docs.langchain.com/oss/python/langchain/supervisor)
- [LangGraph 官方文档 - Human-in-the-Loop](https://langchain-ai.github.io/langgraph/how-tos/human-in-the-loop/)
- [LangGraph Checkpointer 文档](https://langchain-ai.github.io/langgraph/concepts/persistence/)

## 🚀 快速开始

```bash
# 运行官方中间件示例
python supervisor_tutorial/step5_human_in_the_loop_official.py

# 运行完整示例
python supervisor_tutorial/step7_complete_example.py
```

---

**注意**: 本实现基于 LangChain 官方文档，使用官方推荐的 `HumanInTheLoopMiddleware` 中间件。


