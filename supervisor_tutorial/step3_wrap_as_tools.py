"""
第三步：将子代理包装为工具 (Wrap Sub-Agents as Tools)
======================================================
将子代理包装成工具，让 Supervisor 可以调用它们。
"""

from langchain_core.tools import tool
from step2_create_sub_agents import calendar_agent, email_agent


# ==================== 包装日历代理 ====================

@tool
def schedule_event(request: str) -> str:
    """使用自然语言安排日历事件。
    
    参数:
        request: 日程安排请求，例如 "安排下周二下午2点的团队会议"
    
    返回:
        日程安排的确认信息
    """
    result = calendar_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    # 返回子代理的最后一条消息
    return result["messages"][-1].content


# ==================== 包装邮件代理 ====================

@tool
def manage_email(request: str) -> str:
    """管理邮件发送和沟通。
    
    参数:
        request: 邮件请求，例如 "给团队发送会议提醒"
    
    返回:
        邮件发送的确认信息
    """
    result = email_agent.invoke({
        "messages": [{"role": "user", "content": request}]
    })
    # 返回子代理的最后一条消息
    return result["messages"][-1].content


# ==================== 测试包装后的工具 ====================

if __name__ == "__main__":
    print("=" * 60)
    print("测试包装后的工具")
    print("=" * 60)
    
    # 测试日历工具
    print("\n1. 测试 schedule_event 工具:")
    print("-" * 60)
    result1 = schedule_event.invoke({
        "request": "安排明天上午10点的项目评审会议，时长2小时"
    })
    print(result1)
    
    # 测试邮件工具
    print("\n2. 测试 manage_email 工具:")
    print("-" * 60)
    result2 = manage_email.invoke({
        "request": "给产品团队发邮件，告知新功能已经上线"
    })
    print(result2)
    
    print("\n" + "=" * 60)
    print("✅ 工具包装完成！现在可以创建 Supervisor 了")
    print("=" * 60)

