"""简单的图可视化工具"""
import os


def draw_graph(graph, file_name: str = "graph.png", xray: bool = False):
    """将 LangGraph 图保存为 PNG 图片
    
    Args:
        graph: LangGraph 图对象
        file_name: 保存的文件名，默认为 "graph.png"
        xray: 是否显示内部详细结构（透视模式），默认 False
              - False: 只显示宏观结构
              - True: 显示所有内部节点和子图
    """
    # 创建 draw 文件夹（如果不存在）
    draw_dir = "draw"
    os.makedirs(draw_dir, exist_ok=True)
    
    # 完整路径
    full_path = os.path.join(draw_dir, file_name)
    
    # 生成并保存图片
    png_data = graph.get_graph(xray=xray).draw_mermaid_png()
    with open(full_path, "wb") as f:
        f.write(png_data)
    
    mode = "详细模式" if xray else "宏观模式"
    print(f"✅ 图已保存到: {full_path} ({mode})")


# 使用示例:
if __name__ == "__main__":
    from graph_chat.agents_with_hitl import supervisor_agent_with_hitl
    
    print("=" * 60)
    print("📊 LangGraph 图可视化")
    print("=" * 60)
    print("\n⚠️  重要说明：")
    print("使用 create_agent 创建的 agent 是高层抽象，")
    print("可视化只显示 ReAct 循环结构（start → model → tools → end）")
    print("\n如需查看详细执行轨迹，请使用：")
    print("  1. LangSmith Studio（官方推荐）")
    print("  2. 运行时的流式输出")
    print("=" * 60 + "\n")
    
    # 宏观视图
    draw_graph(supervisor_agent_with_hitl, "graph_overview.png", xray=False)
    
    # 详细视图（xray模式 - 但对 create_agent 效果有限）
    draw_graph(supervisor_agent_with_hitl, "graph_detailed.png", xray=True)
