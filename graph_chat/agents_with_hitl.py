"""
带 Human-in-the-Loop 的多代理系统
===================================
在敏感操作（预订、更新、取消）前需要人工审批
基于最新 LangChain 规范实现
"""

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig

from llm_utils import qwen3_max
from tools.flights_tools import search_flights, update_ticket_to_new_flight, cancel_ticket
from tools.hotels_tools import search_hotels, book_hotel, update_hotel, cancel_hotel
from tools.car_tools import search_car_rentals, book_car_rental, update_car_rental, cancel_car_rental
from tools.trip_tools import search_trip_recommendations, book_excursion, update_excursion, cancel_excursion
from tools.search_tool import web_search


# ==================== 模型初始化 ====================

model = qwen3_max


# ==================== 子代理提示词（与 agents_new.py 相同）====================

RESEARCH_AGENT_PROMPT = """你是一个旅行研究助手。

你的职责：
1. 使用 web_search 工具搜索旅行相关信息
2. 提供目的地的天气、景点、美食等信息
3. 回答用户关于旅行的一般性问题

重要提示：
- 使用搜索工具获取最新信息
- 提供准确、有用的旅行建议
- 如果不确定，明确告知用户
"""

FLIGHT_BOOKING_AGENT_PROMPT = """你是一个航班预订助手。

你的职责：
1. 使用 search_flights 搜索航班
2. 使用 update_ticket_to_new_flight 更改航班
3. 使用 cancel_ticket 取消机票

重要提示：
- 搜索航班时，出发机场和到达机场必须使用三字母代码（如：PEK, SHA, CAN）
- 时间格式使用 ISO 8601 格式（如：2025-10-26T14:00:00）
- 更改航班前必须确认新航班的可用性
- 取消机票前要确认用户意图
- 始终向用户确认操作结果
"""

HOTEL_BOOKING_AGENT_PROMPT = """你是一个酒店预订助手。

你的职责：
1. 使用 search_hotels 搜索酒店
2. 使用 book_hotel 预订酒店
3. 使用 update_hotel 更新酒店预订
4. 使用 cancel_hotel 取消酒店预订

重要提示：
- 搜索酒店时，location 必须是英文单词，首字母大写（如：Beijing, Shanghai）
- 预订前要向用户确认酒店详情
- 更新或取消前要确认用户意图
- 始终向用户确认操作结果
"""

CAR_RENTAL_AGENT_PROMPT = """你是一个租车服务助手。

你的职责：
1. 使用 search_car_rentals 搜索租车服务
2. 使用 book_car_rental 预订租车
3. 使用 update_car_rental 更新租车预订
4. 使用 cancel_car_rental 取消租车预订

重要提示：
- 搜索租车时，location 必须是英文单词，首字母大写（如：Beijing, Shanghai）
- 预订前要向用户确认租车详情
- 更新或取消前要确认用户意图
- 始终向用户确认操作结果
"""

EXCURSION_BOOKING_AGENT_PROMPT = """你是一个旅行项目预订助手。

你的职责：
1. 使用 search_trip_recommendations 搜索旅行推荐
2. 使用 book_excursion 预订旅行项目
3. 使用 update_excursion 更新旅行项目
4. 使用 cancel_excursion 取消旅行项目

重要提示：
- 搜索时，location 必须是英文单词，首字母大写（如：Beijing, Shanghai）
- 可以使用 keywords 参数搜索特定类型的活动
- 预订前要向用户确认项目详情
- 更新或取消前要确认用户意图
- 始终向用户确认操作结果
"""


# ==================== 创建带 HITL 中间件的子代理 ====================

# 研究代理 - 不需要审批（只读操作）
research_agent = create_agent(
    model,
    tools=[web_search],
    system_prompt=RESEARCH_AGENT_PROMPT,
)

# 航班预订代理 - 需要审批（写操作）
flight_booking_agent = create_agent(
    model,
    tools=[search_flights, update_ticket_to_new_flight, cancel_ticket],
    system_prompt=FLIGHT_BOOKING_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "search_flights": False,  # 搜索不需要审批
                "update_ticket_to_new_flight": True,  # 更改需要审批
                "cancel_ticket": True,  # 取消需要审批
            },
            description_prefix="航班操作等待审批",
        ),
    ],
)

# 酒店预订代理 - 需要审批（写操作）
hotel_booking_agent = create_agent(
    model,
    tools=[search_hotels, book_hotel, update_hotel, cancel_hotel],
    system_prompt=HOTEL_BOOKING_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "search_hotels": False,  # 搜索不需要审批
                "book_hotel": True,  # 预订需要审批
                "update_hotel": True,  # 更新需要审批
                "cancel_hotel": True,  # 取消需要审批
            },
            description_prefix="酒店操作等待审批",
        ),
    ],
)

# 租车代理 - 需要审批（写操作）
car_rental_agent = create_agent(
    model,
    tools=[search_car_rentals, book_car_rental, update_car_rental, cancel_car_rental],
    system_prompt=CAR_RENTAL_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "search_car_rentals": False,  # 搜索不需要审批
                "book_car_rental": True,  # 预订需要审批
                "update_car_rental": True,  # 更新需要审批
                "cancel_car_rental": True,  # 取消需要审批
            },
            description_prefix="租车操作等待审批",
        ),
    ],
)

# 旅行项目代理 - 需要审批（写操作）
excursion_booking_agent = create_agent(
    model,
    tools=[search_trip_recommendations, book_excursion, update_excursion, cancel_excursion],
    system_prompt=EXCURSION_BOOKING_AGENT_PROMPT,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "search_trip_recommendations": False,  # 搜索不需要审批
                "book_excursion": True,  # 预订需要审批
                "update_excursion": True,  # 更新需要审批
                "cancel_excursion": True,  # 取消需要审批
            },
            description_prefix="旅行项目操作等待审批",
        ),
    ],
)


# ==================== 包装子代理为工具 ====================

@tool
def research_travel_info(request: str, config: RunnableConfig) -> str:
    """搜索旅行相关信息，包括天气、景点、美食等。
    
    参数:
        request: 搜索请求，例如 "北京的天气怎么样" 或 "上海有哪些著名景点"
    
    返回:
        搜索结果和旅行建议
    """
    result = research_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


@tool
def manage_flights(request: str, config: RunnableConfig) -> str:
    """管理航班预订，包括搜索、更改和取消航班（敏感操作需要审批）。
    
    参数:
        request: 航班请求，例如 "搜索从北京到上海的航班" 或 "取消我的机票"
    
    返回:
        航班操作的确认信息
    """
    result = flight_booking_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


@tool
def manage_hotels(request: str, config: RunnableConfig) -> str:
    """管理酒店预订，包括搜索、预订、更新和取消酒店（敏感操作需要审批）。
    
    参数:
        request: 酒店请求，例如 "搜索北京的酒店" 或 "预订酒店ID为123的酒店"
    
    返回:
        酒店操作的确认信息
    """
    result = hotel_booking_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


@tool
def manage_car_rentals(request: str, config: RunnableConfig) -> str:
    """管理租车服务，包括搜索、预订、更新和取消租车（敏感操作需要审批）。
    
    参数:
        request: 租车请求，例如 "搜索上海的租车服务" 或 "预订租车ID为456的车辆"
    
    返回:
        租车操作的确认信息
    """
    result = car_rental_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


@tool
def manage_excursions(request: str, config: RunnableConfig) -> str:
    """管理旅行项目预订，包括搜索、预订、更新和取消旅行活动（敏感操作需要审批）。
    
    参数:
        request: 旅行项目请求，例如 "搜索北京的旅行推荐" 或 "预订项目ID为789的活动"
    
    返回:
        旅行项目操作的确认信息
    """
    result = excursion_booking_agent.invoke(
        {"messages": [{"role": "user", "content": request}]},
        config=config
    )
    return result["messages"][-1].content


# ==================== 创建 Supervisor Agent（带 checkpointer）====================

SUPERVISOR_PROMPT = """你是一个旅行助理 Supervisor，负责协调多个专业代理来帮助用户规划和管理旅行。

你可以使用的工具：
1. research_travel_info - 搜索旅行信息（天气、景点、美食等）
2. manage_flights - 管理航班（搜索、更改、取消）**敏感操作需要审批**
3. manage_hotels - 管理酒店（搜索、预订、更新、取消）**敏感操作需要审批**
4. manage_car_rentals - 管理租车（搜索、预订、更新、取消）**敏感操作需要审批**
5. manage_excursions - 管理旅行项目（搜索、预订、更新、取消）**敏感操作需要审批**

你的职责：
1. 理解用户的旅行需求
2. 判断需要哪个（或哪些）专业代理来处理
3. 将请求委派给合适的子代理，**确保传递完整的上下文信息**
4. 整合子代理的响应，给用户清晰的反馈

重要原则：
- 对于涉及多个领域的请求，可以依次调用多个工具
- 确保每个子请求都清晰明确，包含所有必要信息
- 在最终回复中总结所有完成的操作
- 如果用户请求中包含具体的ID、时间、地点等信息，务必在委派给子代理时完整传递
- 所有预订、更新、取消等敏感操作都会请求用户批准
- 始终以友好、专业的态度与用户交流
"""

# 创建 Supervisor Agent，使用 InMemorySaver 作为 checkpointer
supervisor_agent_with_hitl = create_agent(
    model,
    tools=[
        research_travel_info,
        manage_flights,
        manage_hotels,
        manage_car_rentals,
        manage_excursions
    ],
    system_prompt=SUPERVISOR_PROMPT,
    checkpointer=InMemorySaver(),  # 必须使用 checkpointer 以支持 HITL
)


# ==================== 导出 ====================

__all__ = [
    'supervisor_agent_with_hitl',
    'research_agent',
    'flight_booking_agent',
    'hotel_booking_agent',
    'car_rental_agent',
    'excursion_booking_agent',
]

