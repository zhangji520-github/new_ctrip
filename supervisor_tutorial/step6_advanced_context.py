"""
第六步：高级功能 - 控制信息流 (Advanced: Control Information Flow)
===================================================================
控制 Supervisor 和子代理之间传递的信息。
使用官方中间件实现人工审核。
"""

from langchain_core.tools import tool, ToolRuntime
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import MemorySaver
from step1_define_tools import (
    create_calendar_event,
    get_available_time_slots,
    send_email
)
import json


# ==================== 初始化模型 ====================

model = ChatOpenAI(model="gpt-4o-mini", temperature=0)


# ==================== 创建带中间件的子代理 ====================

CALENDAR_AGENT_PROMPT = """你是一个日历调度助手。
- 将自然语言转换为 ISO 日期时间格式
- 使用工具检查可用时间和创建事件
- 确认已安排的事项"""

EMAIL_AGENT_PROMPT = """你是一个邮件管理助手。
- 理解邮件发送请求
- 撰写专业的邮件内容
- 确认邮件已发送"""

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


# ==================== 方式 1：传递完整对话上下文给子代理 ====================

@tool
def schedule_event_with_context(
    request: str,
    runtime: ToolRuntime
) -> str:
    """使用自然语言安排日历事件（带完整对话上下文）。
    
    这个版本会将完整的对话历史传递给子代理，
    让子代理能够理解上下文中的引用（如"同样的时间"、"那个会议"等）。
    """
    # 获取原始用户消息
    original_user_message = next(
        (message for message in runtime.state["messages"]
         if message.type == "human"),
        None
    )
    
    # 构建包含上下文的提示
    if original_user_message:
        prompt = (
            "你正在协助处理以下用户查询：\n\n"
            f"{original_user_message.content}\n\n"
            "你的具体任务是：\n\n"
            f"{request}"
        )
    else:
        prompt = request
    
    result = calendar_agent.invoke({
        "messages": [{"role": "user", "content": prompt}],
    })
    return result["messages"][-1].content


# ==================== 方式 2：返回结构化数据给 Supervisor ====================

@tool
def schedule_event_structured(request: str) -> str:
    """使用自然语言安排日历事件（返回结构化数据）。
    
    这个版本返回结构化的 JSON 数据，而不是纯文本，
    让 Supervisor 可以更好地处理结果。
    """
    result = calendar_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    
    # 方式 1：只返回确认消息
    # return result["messages"][-1].content
    
    # 方式 2：返回结构化数据
    structured_result = {
        "status": "success",
        "event_id": "evt_123456",  # 模拟事件 ID
        "summary": result["messages"][-1].content,
        "action": "calendar_event_created"
    }
    
    return json.dumps(structured_result, ensure_ascii=False, indent=2)


# ==================== 方式 3：过滤返回给 Supervisor 的信息 ====================

@tool
def manage_email_filtered(request: str) -> str:
    """管理邮件发送（只返回关键信息）。
    
    这个版本会过滤子代理的响应，只返回关键信息给 Supervisor，
    避免信息过载。
    """
    result = email_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    
    full_response = result["messages"][-1].content
    
    # 提取关键信息（实际应用中可以用 LLM 做更智能的提取）
    if "已发送" in full_response or "sent" in full_response.lower():
        return "✅ 邮件已成功发送"
    else:
        return "❌ 邮件发送失败"


# ==================== 创建使用高级功能的 Supervisor ====================

ADVANCED_SUPERVISOR_PROMPT = """你是一个高级个人助理 Supervisor。

你可以使用的工具：
1. schedule_event_with_context - 安排日程（带完整上下文）
2. schedule_event_structured - 安排日程（返回结构化数据）
3. manage_email_filtered - 发送邮件（返回简洁结果）

根据情况选择合适的工具：
- 如果用户引用了之前的对话，使用 schedule_event_with_context
- 如果需要处理返回的结构化数据，使用 schedule_event_structured
- 如果只需要知道操作是否成功，使用 manage_email_filtered
"""

advanced_supervisor = create_agent(
    model,
    tools=[
        schedule_event_with_context,
        schedule_event_structured,
        manage_email_filtered
    ],
    system_prompt=ADVANCED_SUPERVISOR_PROMPT,
    checkpointer=MemorySaver(),  # 添加检查点支持
)


# ==================== 测试高级功能 ====================

if __name__ == "__main__":
    print("=" * 70)
    print("测试高级信息流控制")
    print("=" * 70)
    
    # 示例 1：带上下文的请求
    print("\n【示例 1】传递完整对话上下文")
    print("-" * 70)
    print("场景：用户在对话中引用了之前的信息\n")
    
    query1 = "安排明天下午2点的会议，就是我们之前讨论的产品评审会议"
    
    for step in advanced_supervisor.stream(
        {"messages": [{"role": "user", "content": query1}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'content'):
                    print(f"\n{message.type.upper()}: {message.content}")
    
    # 示例 2：结构化返回
    print("\n" + "=" * 70)
    print("【示例 2】返回结构化数据")
    print("-" * 70)
    
    query2 = "安排下周一上午10点的客户演示"
    
    for step in advanced_supervisor.stream(
        {"messages": [{"role": "user", "content": query2}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'content'):
                    print(f"\n{message.type.upper()}: {message.content}")
    
    # 示例 3：过滤返回信息
    print("\n" + "=" * 70)
    print("【示例 3】过滤返回信息")
    print("-" * 70)
    
    query3 = "给团队发送会议纪要"
    
    for step in advanced_supervisor.stream(
        {"messages": [{"role": "user", "content": query3}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'content'):
                    print(f"\n{message.type.upper()}: {message.content}")
    
    print("\n" + "=" * 70)
    print("关键要点：")
    print("=" * 70)
    print("""
1. 传递上下文：让子代理理解对话历史中的引用
2. 结构化返回：便于 Supervisor 处理和决策
3. 过滤信息：避免信息过载，只返回关键内容
4. 子代理提示词：确保最终消息包含所有相关信息
    """)

