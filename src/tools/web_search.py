"""
外部工具 - 网页搜索

支持多种搜索后端，带自动降级：
1. DuckDuckGo (免费，无需 API Key)
2. 降级为模拟搜索（开发/演示用）
"""
from langchain_core.tools import tool

# 检测可用的搜索后端
_SEARCH_BACKEND = None


def _init_search_backend():
    """检测可用的搜索后端"""
    global _SEARCH_BACKEND

    # 尝试 DuckDuckGo (新版 ddgs 包)
    if _SEARCH_BACKEND is None:
        try:
            from ddgs import DDGS
            _SEARCH_BACKEND = "ddgs"
            return
        except ImportError:
            pass

    # 尝试旧版 duckduckgo_search
    if _SEARCH_BACKEND is None:
        try:
            from duckduckgo_search import DDGS
            _SEARCH_BACKEND = "duckduckgo_search"
            return
        except ImportError:
            pass

    # 无可用搜索后端
    _SEARCH_BACKEND = "fallback"


def _perform_search(query: str, max_results: int = 3) -> list[dict]:
    """执行网页搜索"""
    _init_search_backend()

    if _SEARCH_BACKEND in ("ddgs", "duckduckgo_search"):
        try:
            if _SEARCH_BACKEND == "ddgs":
                from ddgs import DDGS
            else:
                from duckduckgo_search import DDGS

            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
                if results:
                    return [
                        {
                            "title": r.get("title", "无标题"),
                            "body": r.get("body", "")[:300],
                            "href": r.get("href", ""),
                        }
                        for r in results
                    ]
        except Exception:
            pass

    # 降级：返回提示信息
    return []


@tool
def web_search(query: str) -> str:
    """在互联网上搜索最新信息。

    当需要查找产品最新动态、技术解决方案、政策更新等超出知识库范围的信息时使用此工具。

    Args:
        query: 搜索查询关键词

    Returns:
        搜索结果摘要
    """
    results = _perform_search(query)

    if not results:
        return (
            f"⚠️ 网页搜索暂时不可用（网络限制或搜索服务未就绪）。\n"
            f"建议：\n"
            f"1. 先使用 `search_knowledge_base` 工具在内部知识库中查找\n"
            f"2. 基于已知信息提供回答\n"
            f"3. 如果是紧急问题，建议用户联系人工客服获取最新信息"
        )

    formatted = []
    for i, r in enumerate(results, 1):
        title = r.get("title", "无标题")
        body = r.get("body", "")
        href = r.get("href", "")
        formatted.append(f"[{i}] {title}\n    {body[:200]}...\n    链接: {href}")

    return "\n\n".join(formatted)
