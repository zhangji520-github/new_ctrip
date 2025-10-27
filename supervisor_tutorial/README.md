# Supervisor Agent 教程

## 📚 概述

本教程基于 [LangChain 官方文档](https://docs.langchain.com/oss/python/langchain/supervisor)，教你如何使用 LangChain 构建 Supervisor Agent 系统。

## 🎯 什么是 Supervisor Agent？

**Supervisor Agent（监督者代理）** 是一种多代理架构模式：
- 有一个**中央 Supervisor**负责协调
- 有多个**专业的 Worker Agents**负责执行具体任务
- Supervisor 理解用户请求，决定调用哪个 Worker，并整合结果

### 为什么使用 Supervisor 模式？

```
❌ 单一 Agent：
- 工具太多，选择困难
- 提示词复杂，难以维护
- 性能可能下降

✅ Supervisor 模式：
- 每个子代理专注单一领域
- 提示词简单清晰
- 易于测试和优化
- 支持并行处理
```

## 📖 教程结构

### 第一步：定义工具 (Define Tools)
**文件**: `step1_define_tools.py`

学习如何使用 `@tool` 装饰器定义工具。

```python
@tool
def create_calendar_event(
    title: str,
    start_time: str,
    end_time: str,
    attendees: list[str],
    location: str = ""
) -> str:
    """创建日历事件。需要精确的 ISO 日期时间格式。"""
    return f"✅ 事件已创建: {title}..."
```

**关键点**：
- 使用 `@tool` 装饰器
- 明确的参数类型
- 清晰的文档字符串

---

### 第二步：创建专业子代理 (Create Specialized Sub-Agents)
**文件**: `step2_create_sub_agents.py`

学习如何创建专注于特定领域的子代理。

```python
calendar_agent = create_agent(
    model,
    tools=[create_calendar_event, get_available_time_slots],
    system_prompt=CALENDAR_AGENT_PROMPT,
)

email_agent = create_agent(
    model,
    tools=[send_email],
    system_prompt=EMAIL_AGENT_PROMPT,
)
```

**关键点**：
- 每个代理专注单一领域
- 只分配相关工具
- 专门的系统提示词

---

### 第三步：将子代理包装为工具 (Wrap Sub-Agents as Tools)
**文件**: `step3_wrap_as_tools.py`

学习如何将子代理包装成工具，让 Supervisor 可以调用。

```python
@tool
def schedule_event(request: str) -> str:
    """使用自然语言安排日历事件。"""
    result = calendar_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    return result["messages"][-1].content
```

**关键点**：
- 简单的接口（输入字符串，输出字符串）
- 隐藏子代理的复杂性
- 便于 Supervisor 调用

---

### 第四步：创建 Supervisor Agent (Create Supervisor Agent)
**文件**: `step4_create_supervisor.py`

学习如何创建协调所有子代理的 Supervisor。

```python
supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email],  # 包装后的子代理工具
    system_prompt=SUPERVISOR_PROMPT,
)
```

**关键点**：
- Supervisor 使用包装后的工具
- 提示词强调协调和整合
- 支持并行调用多个工具

---

### 第五步：添加人工审核 (Human-in-the-Loop) ⭐
**文件**: `step5_human_in_the_loop_official.py`

学习如何使用官方的 `HumanInTheLoopMiddleware` 中间件实现人工审核。

```python
calendar_agent = create_agent(
    model,
    tools=[create_calendar_event, get_available_time_slots],
    system_prompt=CALENDAR_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"create_calendar_event": True},
            description_prefix="Calendar event pending approval",
        ),
    ],
)

supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email],
    system_prompt=SUPERVISOR_PROMPT,
    checkpointer=MemorySaver(),  # 必需！
)
```

**关键点**：
- 使用官方中间件 `HumanInTheLoopMiddleware`
- 通过 `interrupt_on` 指定需要审核的工具
- Supervisor 必须添加 `checkpointer`
- 支持批准/拒绝/修改操作

**详细文档**: 查看 `README_HUMAN_IN_THE_LOOP.md`

---

### 第六步：高级功能 - 控制信息流 (Advanced: Control Information Flow)
**文件**: `step6_advanced_context.py`

学习如何控制 Supervisor 和子代理之间传递的信息。

```python
@tool
def schedule_event_with_context(
    request: str,
    runtime: ToolRuntime
) -> str:
    """带完整对话上下文的日程安排。"""
    original_user_message = next(
        message for message in runtime.state["messages"]
        if message.type == "human"
    )
    # 传递完整上下文给子代理
    ...
```

**关键点**：
- 传递对话历史给子代理
- 返回结构化数据
- 过滤返回信息

---

### 第七步：完整工作示例 (Complete Working Example)
**文件**: `step7_complete_example.py`

一个可运行的完整示例，整合所有功能。

```python
# 包含：
# - 基础工具定义
# - 子代理创建（带中间件）
# - 工具包装
# - Supervisor 创建
# - 交互函数（支持人工审核）
# - 多场景演示
```

**关键点**：
- 完整的端到端实现
- 支持人工审核
- 交互式对话模式
- 多场景演示

---

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install langchain langchain-openai langgraph
```

### 2. 设置 API Key

```bash
# Linux/Mac
export OPENAI_API_KEY="your-key-here"

# Windows
set OPENAI_API_KEY=your-key-here
```

### 3. 运行示例

```bash
# 测试基础工具
python supervisor_tutorial/step1_define_tools.py

# 测试子代理
python supervisor_tutorial/step2_create_sub_agents.py

# 测试 Supervisor
python supervisor_tutorial/step4_create_supervisor.py

# 测试人工审核（官方实现）
python supervisor_tutorial/step5_human_in_the_loop_official.py

# 运行完整示例
python supervisor_tutorial/step7_complete_example.py
```

---

## 📊 架构图

```
┌─────────────────────────────────────────┐
│           用户请求                       │
│  "安排会议并发邮件"                      │
└─────────────────┬───────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│        Supervisor Agent                 │
│  - 理解请求                              │
│  - 决定调用哪些工具                      │
│  - 整合结果                              │
└─────────┬───────────────┬───────────────┘
          ↓               ↓
┌─────────────────┐ ┌─────────────────┐
│ schedule_event  │ │  manage_email   │
│   (工具包装)    │ │   (工具包装)    │
└────────┬────────┘ └────────┬────────┘
         ↓                   ↓
┌─────────────────┐ ┌─────────────────┐
│ calendar_agent  │ │  email_agent    │
│ + Middleware    │ │ + Middleware    │
└────────┬────────┘ └────────┬────────┘
         ↓                   ↓
┌─────────────────┐ ┌─────────────────┐
│ create_calendar │ │   send_email    │
│ get_time_slots  │ │                 │
│  (基础工具)     │ │  (基础工具)     │
└─────────────────┘ └─────────────────┘
```

---

## 🎓 学习路径

### 初学者
1. ✅ Step 1: 定义工具
2. ✅ Step 2: 创建子代理
3. ✅ Step 3: 包装为工具
4. ✅ Step 4: 创建 Supervisor

### 进阶
5. ⭐ Step 5: 人工审核（官方中间件）
6. ✅ Step 6: 高级信息流控制
7. ✅ Step 7: 完整示例

---

## 💡 核心概念

### 1. 工具 (Tool)
- 使用 `@tool` 装饰器
- 明确的参数类型和文档
- 可被 Agent 调用的函数

### 2. 子代理 (Sub-Agent)
- 专注单一领域
- 拥有特定工具集
- 独立的系统提示词

### 3. Supervisor
- 协调多个子代理
- 智能路由请求
- 整合结果

### 4. 中间件 (Middleware)
- `HumanInTheLoopMiddleware`: 人工审核
- 在工具执行前中断
- 支持批准/拒绝/修改

### 5. 检查点 (Checkpointer)
- 保存 Agent 状态
- 支持中断和恢复
- 必需用于人工审核

---

## 🆚 对比

### 单一 Agent vs Supervisor 模式

| 方面 | 单一 Agent | Supervisor 模式 |
|------|-----------|----------------|
| **工具数量** | 所有工具 | 每个子代理只有相关工具 |
| **提示词** | 复杂 | 简单清晰 |
| **维护性** | 难以调试 | 易于独立测试 |
| **性能** | 工具选择困难 | 选择更准确 |
| **扩展性** | 困难 | 容易添加新代理 |
| **并行处理** | 不支持 | 支持 |

---

## ⚠️ 注意事项

### 1. API Key
确保设置了正确的 API Key：
```python
import os
os.environ["OPENAI_API_KEY"] = "your-key-here"
```

### 2. 模型选择
建议使用支持 Function Calling 的模型：
- ✅ GPT-4, GPT-4o, GPT-4o-mini
- ✅ Claude 3 (Opus, Sonnet, Haiku)
- ✅ Gemini Pro

### 3. 人工审核
- Supervisor 必须添加 `checkpointer`
- 配置必须包含 `thread_id`
- 使用 `stream_mode="updates"`

### 4. 成本控制
- 子代理调用会产生额外的 API 调用
- 建议使用较小的模型（如 gpt-4o-mini）
- 监控 token 使用量

---

## 📚 参考资料

- [LangChain 官方文档 - Supervisor Agent](https://docs.langchain.com/oss/python/langchain/supervisor)
- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)
- [Human-in-the-Loop 详细文档](./README_HUMAN_IN_THE_LOOP.md)

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

## 📄 许可证

MIT License

---

**祝学习愉快！** 🎉

如有问题，请查看各个步骤的代码和注释，或参考官方文档。


