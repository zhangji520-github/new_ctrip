import sys
from pathlib import Path
# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
import logging
logger = logging.getLogger(__name__)
from llm_utils import qwen3_max
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from pydantic import BaseModel, Field

class WebSearchInput(BaseModel):
    query: str = Field(description="The search query to look up on the internet")

@tool('web_search', args_schema=WebSearchInput, description='Search the internet for real-time public information')
def web_search(query: str) -> str:
    """
    Search the internet for real-time information. Use when you need current events or up-to-date facts.

    Args:
        query: The search query

    Returns:
        str: Search results from the internet
    """
    logger.info(f"Web search for: {query}")
    response = qwen3_max.invoke(f"Search web and answer: {query}")
    return response.content