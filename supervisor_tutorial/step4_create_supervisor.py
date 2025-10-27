"""
第四步：创建 Supervisor 代理 (Create Supervisor Agent)
======================================================
Supervisor 负责理解用户请求，决定调用哪个子代理，并协调整体工作流。
"""

from langchain.agents import create_agent
from step3_wrap_as_tools import schedule_event, manage_email
from llm_utils import qwen3_max


# ==================== 初始化模型 ====================

model = qwen3_max


# ==================== Supervisor 提示词 ====================

SUPERVISOR_PROMPT = """你是一个个人助理 Supervisor，负责协调日历和邮件管理。

你可以使用的工具：
1. schedule_event - 处理所有日程安排相关的请求
2. manage_email - 处理所有邮件发送相关的请求

你的职责：
1. 理解用户的请求
2. 判断需要哪个（或哪些）专业代理来处理
3. 将请求委派给合适的子代理
4. 整合子代理的响应，给用户清晰的反馈

重要原则：
- 对于涉及多个领域的请求，可以调用多个工具
- 确保每个子请求都清晰明确
- 在最终回复中总结所有完成的操作
- 如果请求不清楚，要求用户澄清

示例：
用户："安排明天的团队会议，并发邮件通知大家"
你应该：
1. 调用 schedule_event 安排会议
2. 调用 manage_email 发送通知
3. 总结两个操作的结果
"""


# ==================== 创建 Supervisor ====================

supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email],
    system_prompt=SUPERVISOR_PROMPT,
)


# ==================== 测试 Supervisor ====================

if __name__ == "__main__":
    print("=" * 70)
    print("测试 Supervisor Agent")
    print("=" * 70)
    
    # 示例 1：单一领域请求
    print("\n【示例 1】单一领域请求 - 只需要日历")
    print("-" * 70)
    query1 = "帮我安排下周三下午3点的客户演示会议"
    
    for step in supervisor_agent.stream(
        {"messages": [{"role": "user", "content": query1}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'pretty_print'):
                    message.pretty_print()
                else:
                    print(f"\n{message.type.upper()}: {message.content}")
    
    # 示例 2：多领域请求
    print("\n" + "=" * 70)
    print("【示例 2】多领域请求 - 需要日历 + 邮件")
    print("-" * 70)
    query2 = "安排明天上午10点的设计评审会议，并给设计团队发邮件提醒他们提前准备设计稿"
    
    for step in supervisor_agent.stream(
        {"messages": [{"role": "user", "content": query2}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'pretty_print'):
                    message.pretty_print()
                else:
                    print(f"\n{message.type.upper()}: {message.content}")
    
    # 示例 3：只需要邮件
    print("\n" + "=" * 70)
    print("【示例 3】单一领域请求 - 只需要邮件")
    print("-" * 70)
    query3 = "给产品经理发邮件，询问下季度的产品路线图"
    
    for step in supervisor_agent.stream(
        {"messages": [{"role": "user", "content": query3}]}
    ):
        for update in step.values():
            for message in update.get("messages", []):
                if hasattr(message, 'pretty_print'):
                    message.pretty_print()
                else:
                    print(f"\n{message.type.upper()}: {message.content}")
    
    print("\n" + "=" * 70)
    print("✅ Supervisor Agent 创建完成！")
    print("=" * 70)

