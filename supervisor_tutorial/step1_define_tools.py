"""
第一步：定义工具 (Define Tools)
================================
工具是 Agent 与外部系统交互的接口。
我们定义日历和邮件相关的工具。
"""

from langchain_core.tools import tool


# ==================== 日历工具 ====================

@tool
def create_calendar_event(
    title: str,
    start_time: str,       # ISO 格式: "2024-01-15T14:00:00"
    end_time: str,         # ISO 格式: "2024-01-15T15:00:00"
    attendees: list[str],  # 邮箱地址列表
    location: str = ""
) -> str:
    """创建日历事件。需要精确的 ISO 日期时间格式。"""
    # 实际应用中，这里会调用 Google Calendar API、Outlook API 等
    return f"✅ 事件已创建: {title}\n时间: {start_time} 到 {end_time}\n参与者: {len(attendees)} 人"


@tool
def get_available_time_slots(
    attendees: list[str],
    date: str,  # ISO 格式: "2024-01-15"
    duration_minutes: int
) -> list[str]:
    """检查指定日期的可用时间段。"""
    # 实际应用中，这里会查询日历 API
    return ["09:00", "14:00", "16:00"]


# ==================== 邮件工具 ====================

@tool
def send_email(
    to: list[str],  # 邮箱地址列表
    subject: str,
    body: str,
    cc: list[str] = []
) -> str:
    """通过邮件 API 发送邮件。需要正确格式的邮箱地址。"""
    # 实际应用中，这里会调用 SendGrid、Gmail API 等
    return f"✉️ 邮件已发送给 {', '.join(to)}\n主题: {subject}"


# ==================== 测试工具 ====================

if __name__ == "__main__":
    print("=" * 50)
    print("测试工具定义")
    print("=" * 50)
    
    # 测试日历工具
    result1 = create_calendar_event.invoke({
        "title": "团队会议",
        "start_time": "2024-06-18T14:00:00",
        "end_time": "2024-06-18T15:00:00",
        "attendees": ["alice@example.com", "bob@example.com"]
    })
    print("\n1. 创建日历事件:")
    print(result1)
    
    # 测试可用时间查询
    result2 = get_available_time_slots.invoke({
        "attendees": ["alice@example.com"],
        "date": "2024-06-18",
        "duration_minutes": 60
    })
    print("\n2. 查询可用时间:")
    print(result2)
    
    # 测试邮件发送
    result3 = send_email.invoke({
        "to": ["team@example.com"],
        "subject": "会议提醒",
        "body": "请记得参加明天的团队会议"
    })
    print("\n3. 发送邮件:")
    print(result3)

