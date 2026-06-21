"""外部工具模块"""
from .web_search import web_search
from .knowledge_base import search_knowledge_base
from .calculator import calculator

# 所有可用工具列表
ALL_TOOLS = [web_search, search_knowledge_base, calculator]
