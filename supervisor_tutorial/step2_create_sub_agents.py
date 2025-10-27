"""
第二步：创建专业子代理 (Create Specialized Sub-Agents)
========================================================
每个子代理专注于一个特定领域，拥有自己的工具和提示词。
"""

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from step1_define_tools import (
    create_calendar_event, 
    get_available_time_slots,
    send_email
)
from llm_utils import qwen3_max


# ==================== 初始化模型 ====================

# 使用 OpenAI 模型（你也可以使用其他模型）
model = qwen3_max


# ==================== 日历代理 ====================

CALENDAR_AGENT_PROMPT = """你是一个日历调度助手。

你的职责：
1. 将自然语言的日程请求（如"下周二下午2点"）转换为标准的 ISO 日期时间格式
2. 使用 get_available_time_slots 检查可用时间 如果没有可用时间。需要说明原因。如："下周二下午3点没有可用时间，真抱歉!请选择其他时间"
3. 使用 create_calendar_event 创建事件
4. 在最终回复中确认已安排的事项

重要提示：
- 日期时间必须使用 ISO 8601 格式（例如：2024-01-15T14:00:00）
- 始终确认创建的事件详情
"""

calendar_agent = create_agent(
    model,
    tools=[create_calendar_event, get_available_time_slots],
    system_prompt=CALENDAR_AGENT_PROMPT,
)


# ==================== 邮件代理 ====================

EMAIL_AGENT_PROMPT = """你是一个邮件管理助手。

你的职责：
1. 理解邮件发送请求
2. 提取收件人信息
3. 撰写专业、清晰的邮件内容
4. 使用 send_email 工具发送邮件
5. 确认邮件已发送

重要提示：
- 邮件内容要专业、礼貌
- 确保邮箱地址格式正确
- 在最终回复中总结发送的邮件
"""

email_agent = create_agent(
    model,
    tools=[send_email],
    system_prompt=EMAIL_AGENT_PROMPT,
)


# ==================== 测试子代理 ====================

if __name__ == "__main__":
    print("=" * 60)
    print("测试日历代理")
    print("=" * 60)
    
    # 测试日历代理
    query1 = "安排一个下周二下午2点的团队会议，时长1小时"
    
    for step in calendar_agent.stream(
        {"messages": [{"role": "user", "content": query1}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'pretty_print'):
                    message.pretty_print()
                else:
                    print(f"{message.type}: {message.content}")
    
    print("\n" + "=" * 60)
    print("测试邮件代理")
    print("=" * 60)
    
    # 测试邮件代理
    query2 = "给设计团队发送一封邮件，提醒他们在下周二会议前审查新的设计稿"
    
    for step in email_agent.stream(
        {"messages": [{"role": "user", "content": query2}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'pretty_print'):
                    message.pretty_print()
                else:
                    print(f"{message.type}: {message.content}")

# # 简化版 1：只看最终结果
# result = calendar_agent.invoke(
#     {"messages": [{"role": "user", "content": query1}]}
# )
# print(result["messages"][-1].content)  # 打印最后一条消息

# # 简化版 2：流式但只打印内容
# for step in calendar_agent.stream(
#     {"messages": [{"role": "user", "content": query1}]}
# ):
#     for update in step.values():
#         for msg in update.get("messages", []):
#             print(msg.content)  # 直接打印内容