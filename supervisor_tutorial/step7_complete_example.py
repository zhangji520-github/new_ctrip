"""
第七步：完整工作示例 (Complete Working Example)
================================================
整合所有组件，创建一个可运行的完整 Supervisor Agent 系统。
使用官方的 HumanInTheLoopMiddleware 中间件实现人工审核。
"""

import os
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from langchain_core.tools import tool


# ==================== 配置 ====================

# 设置你的 API Key（从环境变量读取）
# os.environ["OPENAI_API_KEY"] = "your-api-key-here"

model = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)


# ==================== 1. 定义基础工具 ====================

@tool
def create_calendar_event(
    title: str,
    start_time: str,
    end_time: str,
    attendees: list[str],
    location: str = ""
) -> str:
    """创建日历事件。"""
    return f"✅ 事件已创建: {title}\n⏰ 时间: {start_time} 到 {end_time}\n👥 参与者: {', '.join(attendees) if attendees else '无'}"


@tool
def get_available_time_slots(
    attendees: list[str],
    date: str,
    duration_minutes: int
) -> list[str]:
    """检查可用时间段。"""
    return ["09:00", "14:00", "16:00"]


@tool
def send_email(
    to: list[str],
    subject: str,
    body: str,
    cc: list[str] = []
) -> str:
    """发送邮件。"""
    return f"✉️ 邮件已发送\n📧 收件人: {', '.join(to)}\n📝 主题: {subject}"


# ==================== 2. 创建子代理（带人工审核中间件） ====================

# 日历代理 - 在创建事件前需要审核
calendar_agent = create_agent(
    model,
    tools=[create_calendar_event, get_available_time_slots],
    system_prompt="""你是日历调度助手。
    - 将自然语言转换为 ISO 日期时间格式
    - 使用工具检查可用时间和创建事件
    - 确认已安排的事项""",
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"create_calendar_event": True},
            description_prefix="Calendar event pending approval",
        ),
    ],
)

# 邮件代理 - 在发送邮件前需要审核
email_agent = create_agent(
    model,
    tools=[send_email],
    system_prompt="""你是邮件管理助手。
    - 理解邮件发送请求
    - 撰写专业的邮件内容
    - 确认邮件已发送""",
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"send_email": True},
            description_prefix="Outbound email pending approval",
        ),
    ],
)


# ==================== 3. 包装为工具 ====================

@tool
def schedule_event(request: str) -> str:
    """安排日历事件。"""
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


# ==================== 4. 创建 Supervisor ====================

supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email],
    system_prompt="""你是个人助理 Supervisor。

你的工具：
- schedule_event: 处理日程安排（会请求用户批准）
- manage_email: 处理邮件发送（会请求用户批准）

职责：
1. 理解用户请求
2. 调用合适的子代理
3. 整合响应并反馈给用户

对于复杂请求，可以调用多个工具。
所有关键操作都会请求用户批准。""",
    checkpointer=MemorySaver(),  # 添加检查点支持
)


# ==================== 5. 交互函数（支持人工审核） ====================

def chat_with_supervisor(query: str, config: dict, verbose: bool = True):
    """与 Supervisor 对话（支持人工审核）。
    
    参数:
        query: 用户查询
        config: 配置（包含 thread_id）
        verbose: 是否显示详细过程
    """
    if verbose:
        print("\n" + "=" * 70)
        print(f"用户: {query}")
        print("=" * 70)
    
    interrupts = []
    
    # 第一阶段：执行到审核点
    for step in supervisor_agent.stream(
        {"messages": [{"role": "user", "content": query}]},
        config,
        stream_mode="updates"
    ):
        for update in step.values():
            if isinstance(update, dict):
                for message in update.get("messages", []):
                    if verbose:
                        if hasattr(message, 'pretty_print'):
                            message.pretty_print()
                        else:
                            msg_type = message.type.upper()
                            content = message.content
                            
                            # 格式化输出
                            if msg_type == "AI":
                                print(f"\n🤖 助手: {content}")
                            elif msg_type == "TOOL":
                                print(f"\n🔧 工具结果: {content}")
                            else:
                                print(f"\n{msg_type}: {content}")
            else:
                # 中断事件
                interrupt_ = update[0]
                interrupts.append(interrupt_)
                if verbose:
                    print(f"\n⏸️ 中断: {interrupt_.id}")
    
    # 如果有中断，处理审核
    if interrupts:
        if verbose:
            print("\n" + "=" * 70)
            print("⏸️ 等待用户审核...")
            print("=" * 70)
        
        for interrupt_ in interrupts:
            for request in interrupt_.value["action_requests"]:
                if verbose:
                    print(f"\n📋 {request['description']}")
                    print(f"🔧 工具: {request.get('tool')}")
                    print(f"📝 参数: {request.get('arguments')}")
        
        # 简化版：自动批准所有操作
        resume = {}
        for interrupt_ in interrupts:
            resume[interrupt_.id] = {"decisions": [{"type": "approve"}]}
            if verbose:
                print(f"\n✅ 自动批准: {interrupt_.id}")
        
        # 继续执行
        if verbose:
            print("\n" + "=" * 70)
            print("继续执行...")
            print("=" * 70)
        
        for step in supervisor_agent.stream(
            Command(resume=resume),
            config,
            stream_mode="updates"
        ):
            for update in step.values():
                if isinstance(update, dict):
                    for message in update.get("messages", []):
                        if verbose and hasattr(message, 'content'):
                            print(f"\n{message.type.upper()}: {message.content}")


# ==================== 6. 主程序 ====================

def main():
    """主程序 - 演示各种场景。"""
    
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           Supervisor Agent 完整示例                              ║
║           Personal Assistant with Calendar & Email               ║
║           带人工审核功能（HumanInTheLoopMiddleware）             ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    # 创建配置
    config = {"configurable": {"thread_id": "demo-session"}}
    
    # 场景 1：单一领域 - 日历
    print("\n📅 场景 1：单一领域请求（日历）")
    chat_with_supervisor(
        "帮我安排下周三下午3点的客户演示会议，时长1小时",
        config
    )
    
    # 场景 2：单一领域 - 邮件
    print("\n\n📧 场景 2：单一领域请求（邮件）")
    config2 = {"configurable": {"thread_id": "demo-session-2"}}
    chat_with_supervisor(
        "给产品团队发邮件，询问Q2的产品路线图",
        config2
    )
    
    # 场景 3：多领域请求
    print("\n\n🔄 场景 3：多领域请求（日历 + 邮件）")
    config3 = {"configurable": {"thread_id": "demo-session-3"}}
    chat_with_supervisor(
        "安排明天上午10点的设计评审会议，并给设计团队发邮件提醒他们准备设计稿",
        config3
    )
    
    # 场景 4：交互式对话
    print("\n\n" + "=" * 70)
    print("💬 场景 4：交互式对话模式")
    print("=" * 70)
    print("提示：输入 'quit' 或 'exit' 退出\n")
    print("注意：所有关键操作都会自动批准（演示模式）\n")
    
    session_id = 0
    while True:
        try:
            user_input = input("\n你: ").strip()
            
            if user_input.lower() in ['quit', 'exit', '退出', 'q']:
                print("\n👋 再见！")
                break
            
            if not user_input:
                continue
            
            # 每次对话使用新的 session
            session_id += 1
            config_interactive = {"configurable": {"thread_id": f"interactive-{session_id}"}}
            chat_with_supervisor(user_input, config_interactive, verbose=True)
            
        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            print(f"\n❌ 错误: {e}")


# ==================== 运行 ====================

if __name__ == "__main__":
    # 检查 API Key
    if not os.environ.get("OPENAI_API_KEY"):
        print("⚠️  警告: 未设置 OPENAI_API_KEY 环境变量")
        print("请设置后再运行：")
        print('  export OPENAI_API_KEY="your-key-here"  # Linux/Mac')
        print('  set OPENAI_API_KEY=your-key-here       # Windows')
    else:
        main()

