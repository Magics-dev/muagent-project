"""
配置模块 - LLM 初始化与环境变量加载
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# 加载 .env 文件
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# LLM 配置
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "sk-placeholder")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

_llm_instance = None


def get_llm(temperature: float = 0.3) -> ChatOpenAI:
    """获取 LLM 实例（单例模式）

    Args:
        temperature: 温度参数（0-1），越低越确定性

    Returns:
        ChatOpenAI 实例
    """
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = ChatOpenAI(
            model=LLM_MODEL,
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_BASE_URL,
            temperature=temperature,
        )
    return _llm_instance


def reset_llm():
    """重置 LLM 实例（配置更新后使用）"""
    global _llm_instance
    _llm_instance = None
