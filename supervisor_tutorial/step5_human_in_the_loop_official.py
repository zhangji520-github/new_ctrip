"""
第五步：添加人工审核 (Human-in-the-Loop) - 官方中间件实现
================================================================
使用 LangChain 官方的 HumanInTheLoopMiddleware 中间件来实现人工审核。
"""

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import Command
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from step1_define_tools import (
    create_calendar_event,
    get_available_time_slots,
    send_email
)
from llm_utils import qwen3_max
import json


# ==================== 初始化模型 ====================

model = qwen3_max

# ==================== 子代理提示词 ====================

CALENDAR_AGENT_PROMPT = """你是一个日历调度助手。

你的职责：
1. 将自然语言的日程请求转换为 ISO 日期时间格式
2. 使用 get_available_time_slots 检查可用时间
3. 使用 create_calendar_event 创建事件
4. 在最终回复中确认已安排的事项

重要提示：
- 日期时间必须使用 ISO 8601 格式（例如：2024-10-26T14:00:00）
- 如果用户请求查询空闲时间，主动调用 get_available_time_slots 工具
- 如果用户提供了具体时间，主动调用 create_calendar_event 工具
- 始终确认创建的事件详情
- 当前日期是 2025-10-25，明天是 2025-10-26
"""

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

# ==================== 创建带中间件的子代理 ====================
# 日历代理 - 在 create_calendar_event 工具执行前需要审核
calendar_agent = create_agent(
    model,
    tools=[create_calendar_event, get_available_time_slots],
    system_prompt=CALENDAR_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "create_calendar_event": True,
                "get_available_time_slots": True
            },
            description_prefix="Calendar event pending approval",
        ),
    ],
)

# 邮件代理 - 在 send_email 工具执行前需要审核
email_agent = create_agent(
    model,
    tools=[send_email],
    system_prompt=EMAIL_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={"send_email": True},  # 只在发送邮件时中断
            description_prefix="Outbound email pending approval",
        ),
    ],
)


# ==================== 包装为工具 ====================

@tool
def schedule_event(request: str, config: RunnableConfig) -> str:
    """使用自然语言安排日历事件（需要用户批准）。
    
    参数:
        request: 日程安排请求，例如 "安排下周二下午2点的团队会议"
    
    返回:
        日程安排的确认信息
    """
    # 传递配置以支持中断
    result = calendar_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


@tool
def manage_email(request: str, config: RunnableConfig) -> str:
    """管理邮件发送（需要用户批准）。
    
    参数:
        request: 邮件请求，例如 "给团队发送会议提醒"
    
    返回:
        邮件发送的确认信息
    """
    # 传递配置以支持中断
    result = email_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


# ==================== 创建 Supervisor ====================

SUPERVISOR_PROMPT = """你是一个个人助理 Supervisor，负责协调日历和邮件管理。

你可以使用的工具：
1. schedule_event - 处理所有日程安排相关的请求（会在执行前请求用户批准）
   - 可以查询可用时间段
   - 可以创建日历事件
2. manage_email - 处理所有邮件发送相关的请求（会在执行前请求用户批准）
   - 可以发送邮件

你的职责：
1. 理解用户的请求
2. 判断需要哪个（或哪些）专业代理来处理
3. 将请求委派给合适的子代理，**确保传递完整的上下文信息**
4. 整合子代理的响应，给用户清晰的反馈

重要原则：
- 对于涉及多个领域的请求，可以调用多个工具
- 确保每个子请求都清晰明确，包含所有必要信息
- 在最终回复中总结所有完成的操作
- 所有关键操作都会请求用户批准
- 如果用户请求中包含具体的时间、日期等信息，务必在委派给子代理时完整传递
"""

supervisor_agent = create_agent(
    model,
    tools=[schedule_event, manage_email],
    system_prompt=SUPERVISOR_PROMPT,
    checkpointer=InMemorySaver(),  # 使用检查点保存状态
)

def interactive_decision(action, review_config):
    """根据interrupt对象中的action_requests和review_configs交互式获取用户决策"""
    allowed = review_config['allowed_decisions']
    action_name = action.get('name', 'Unknown')
    args = action.get('args') or action.get('arguments') or {}
    
    print(f"\n{'='*60}")
    print(f"⚠️  需要审批: {action_name}")
    print(f"参数: {json.dumps(args, ensure_ascii=False, indent=2)}")
    print(f"{'='*60}")
    
    while True:
        decision_type = input(f"\n请输入决策 ({'/'.join(allowed)}): ").strip().lower()
        
        if decision_type not in allowed:
            print(f"❌ 无效的决策，请选择: {', '.join(allowed)}")
            continue
        
        if decision_type == "approve":
            print("✅ 已批准")
            return {"type": "approve"}
        
        elif decision_type == "edit":
            print("\n请输入修改后的参数（JSON格式）:")
            print(f"当前参数: {json.dumps(args, ensure_ascii=False)}")
            try:
                new_args_str = input("新参数: ")
                new_args = json.loads(new_args_str)
                print(f"✏️ 已修改为: {json.dumps(new_args, ensure_ascii=False)}")
                # 注意：必须使用 'edited_action' 字段，包含 name 和 args
                return {
                    "type": "edit",
                    "edited_action": {
                        "name": action_name,  # 必须包含工具名
                        "args": new_args      # 修改后的参数
                    }
                }
            except json.JSONDecodeError:
                print("❌ 无效的JSON格式，请重试")
                continue
        
        elif decision_type == "reject":
            feedback = input("请输入拒绝原因: ").strip()
            print(f"❌ 已拒绝: {feedback}")
            # 注意：必须使用 'message' 字段，不是 'feedback'
            return {"type": "reject", "message": feedback}

def run_interactive_agent(user_message: str, thread_id: str = "interactive_thread"):
    config = {"configurable": {"thread_id": thread_id}}

    print(f"\n{'='*60}")
    print(f"🤖 用户输入: {user_message}")
    print(f"{'='*60}\n")

    # 首次调用运行到中断截至
    result = None
    for step in supervisor_agent.stream(
        {"messages": [{"role": "user", "content": user_message}]},
        config,
    ):
        for node_name, update in step.items():
            if isinstance(update, dict):
                for message in update.get("messages", []):
                    if hasattr(message, 'pretty_print'):
                        message.pretty_print()
                    else:
                        print(f"\n{message.type.upper()}: {message.content}")
        result = step

    # 循环处理所有中断，直到没有中断为止 result['__interrupt__'][0]从中断信息获取所有的操作请求和审核配置
    while result and '__interrupt__' in result:
        interrupt_info = result['__interrupt__'][0]
        action_requests = interrupt_info.value['action_requests'] # 获取中断信息中的操作请求
        review_configs = interrupt_info.value['review_configs'] # 获取中断信息中的审核配置
        
        # 收集用户决策
        decisions = []
        for action, review_config in zip(action_requests, review_configs):
            decision = interactive_decision(action, review_config)
            decisions.append(decision)
        
        # 恢复执行
        print(f"\n{'='*60}")
        print("🔄 恢复Agent执行...")
        print(f"{'='*60}\n")

        result = None
        for step in supervisor_agent.stream(
            Command(resume={"decisions": decisions}), # HumanInTheLoopMiddleware 期望恢复时传递的是一个包含 "decisions" 键的字典对象，而不是直接传递 decisions 列表。
            config=config,
        ):
            for node_name, update in step.items():
                if isinstance(update, dict):
                    for message in update.get("messages", []):
                        if hasattr(message, 'pretty_print'):
                            message.pretty_print()
                        else:
                            print(f"\n{message.type.upper()}: {message.content}")
            result = step
        
    print(f"\n{'='*60}")
    print("✅ 所有任务执行完毕!")
    print(f"{'='*60}")    

if __name__ == "__main__":
    # 测试1: 单个邮件发送
    # user_message = "发送一封邮件给张三，内容为：明天下午2点开会"
    
    # 测试2: 多工具调用 - 先查询空闲时间，再发送邮件
    user_message = "查询明天下午的空闲时间段，然后发送一封邮件给张三，内容为：明天下午2点开会"
    
    # 测试3: 直接创建日历事件
    # user_message = "在明天下午2点创建一个团队会议，时长1小时，参会人员：zhangsan@example.com"
    
    run_interactive_agent(user_message)
