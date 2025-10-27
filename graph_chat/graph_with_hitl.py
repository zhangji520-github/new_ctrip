"""
带 Human-in-the-Loop 的交互式系统
===================================
在敏感操作前需要人工审批
"""

import uuid
import json
from langgraph.types import Command

from graph_chat.agents_with_hitl import supervisor_agent_with_hitl


# ==================== 配置参数 ====================

# 生成唯一的会话ID
session_id = str(uuid.uuid4())

# 配置参数
config = {
    "configurable": {
        "passenger_id": "3442 587242",
        "thread_id": session_id,
    }
}


# ==================== 交互式决策函数 ====================

def interactive_decision(action, review_config):
    """根据 interrupt 对象中的 action_requests 和 review_configs 交互式获取用户决策"""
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
                return {
                    "type": "edit",
                    "edited_action": {
                        "name": action_name,
                        "args": new_args
                    }
                }
            except json.JSONDecodeError:
                print("❌ 无效的JSON格式，请重试")
                continue
        
        elif decision_type == "reject":
            feedback = input("请输入拒绝原因: ").strip()
            print(f"❌ 已拒绝: {feedback}")
            return {"type": "reject", "message": feedback}


# ==================== 执行函数 ====================

def run_interactive_agent(user_message: str):
    """运行带 HITL 的交互式 Agent"""
    print(f"\n{'='*60}")
    print(f"🤖 用户输入: {user_message}")
    print(f"{'='*60}\n")

    # 首次调用，运行到中断为止
    result = None
    for step in supervisor_agent_with_hitl.stream(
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

    # 循环处理所有中断，直到没有中断为止
    while result and '__interrupt__' in result:
        interrupt_info = result['__interrupt__'][0]
        action_requests = interrupt_info.value['action_requests']
        review_configs = interrupt_info.value['review_configs']
        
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
        for step in supervisor_agent_with_hitl.stream(
            Command(resume={"decisions": decisions}),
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


def run_interactive_session():
    """运行交互式会话"""
    print("=" * 60)
    print("🌍 欢迎使用旅行助理系统（带人工审批功能）")
    print("=" * 60)
    print("\n可用功能：")
    print("  1. 搜索旅行信息（天气、景点、美食等）")
    print("  2. 管理航班（搜索、更改、取消）- 敏感操作需要审批")
    print("  3. 管理酒店（搜索、预订、更新、取消）- 敏感操作需要审批")
    print("  4. 管理租车（搜索、预订、更新、取消）- 敏感操作需要审批")
    print("  5. 管理旅行项目（搜索、预订、更新、取消）- 敏感操作需要审批")
    print("\n输入 'quit' 或 'exit' 退出系统")
    print("=" * 60)
    
    while True:
        try:
            user_input = input('\n用户：').strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ['quit', 'exit', '退出']:
                print("\n👋 感谢使用，再见！")
                break
            
            # 执行 agent
            run_interactive_agent(user_input)
                
        except KeyboardInterrupt:
            print("\n\n👋 检测到中断，正在退出...")
            break
        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            import traceback
            traceback.print_exc()


# ==================== 主程序 ====================

if __name__ == "__main__":
    # 测试示例
    test_cases = [
        # "搜索北京的酒店",  # 只读操作，不需要审批
        # "预订酒店ID为1的酒店",  # 写操作，需要审批
        # "取消我的机票，票号是0005432000987",  # 写操作，需要审批
    ]
    
    if test_cases:
        print("\n🧪 运行测试用例...\n")
        for test_case in test_cases:
            run_interactive_agent(test_case)
            print("\n" + "="*60 + "\n")
    else:
        # 运行交互式会话
        run_interactive_session()

