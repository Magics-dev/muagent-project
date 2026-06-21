"""
外部工具 - 知识库检索

基于本地 JSON 知识库进行 FAQ 和政策文档检索。
支持关键词匹配和模糊搜索。
"""
import json
import os
from pathlib import Path
from langchain_core.tools import tool

# 知识库文件路径
KB_PATH = Path(__file__).parent.parent.parent / "data" / "knowledge_base.json"


def _load_knowledge_base() -> dict:
    """加载知识库 JSON 文件"""
    if not KB_PATH.exists():
        return {"faq": [], "policies": []}
    with open(KB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@tool
def search_knowledge_base(query: str) -> str:
    """在内部知识库中搜索 FAQ 和政策文档。

    知识库包含常见问题解答(FAQ)、退款政策、隐私政策、SLA等信息。
    当用户询问产品使用、政策规定等常见问题时优先使用此工具。

    Args:
        query: 搜索关键词或问题描述

    Returns:
        匹配的知识库条目内容
    """
    kb = _load_knowledge_base()
    query_lower = query.lower()
    matches = []

    # 搜索 FAQ
    for item in kb.get("faq", []):
        # 关键词匹配
        keywords = item.get("keywords", [])
        keyword_match = any(kw.lower() in query_lower for kw in keywords)

        # 问题标题匹配
        question = item.get("question", "")
        question_match = any(word in question.lower() for word in query_lower.split())

        if keyword_match or question_match:
            matches.append({
                "type": "FAQ",
                "id": item["id"],
                "category": item["category"],
                "question": question,
                "answer": item["answer"],
                "score": 2 if keyword_match else 1,
            })

    # 搜索政策文档
    for policy in kb.get("policies", []):
        title = policy.get("title", "")
        content = policy.get("content", "")
        if any(word in (title + content).lower() for word in query_lower.split()):
            matches.append({
                "type": "政策文档",
                "id": policy["id"],
                "title": title,
                "content": content,
                "score": 1,
            })

    # 按匹配度排序
    matches.sort(key=lambda x: x["score"], reverse=True)

    if not matches:
        return f"知识库中未找到与 '{query}' 相关的信息。建议尝试其他关键词或使用网页搜索。"

    # 格式化结果（最多返回3条）
    result_parts = []
    for m in matches[:3]:
        if m["type"] == "FAQ":
            result_parts.append(
                f"📋 [{m['type']}] {m['question']}\n"
                f"   分类: {m['category']}\n"
                f"   回答: {m['answer']}"
            )
        else:
            result_parts.append(
                f"📄 [{m['type']}] {m['title']}\n"
                f"   内容: {m['content']}"
            )

    return "\n\n---\n\n".join(result_parts)
