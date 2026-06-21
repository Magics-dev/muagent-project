"""
外部工具 - 计算器

用于账单核算、退款金额计算、折扣计算等场景。
"""
from langchain_core.tools import tool


@tool
def calculator(expression: str) -> str:
    """执行数学计算。

    支持基本运算（加减乘除、百分比、幂运算等）。
    用于计算账单总额、退款金额、折扣价格、税费等场景。

    Args:
        expression: 数学表达式，例如 "100 * 0.85"（85折）、"299 + 15 - 50"

    Returns:
        计算结果
    """
    import math
    import re

    # 安全白名单：只允许数字、基本运算符、小数点、括号、空格
    allowed_pattern = r'^[\d\s\+\-\*\/\.\(\)\%\^eE]+$'
    if not re.match(allowed_pattern, expression.strip()):
        return "错误：表达式包含不允许的字符。仅支持数字和基本运算符 (+, -, *, /, %, ^, ., 括号)。"

    try:
        # 替换 ^ 为 ** (Python 幂运算)
        expr = expression.replace("^", "**")

        # 安全评估（使用受限的命名空间）
        safe_dict = {
            "math": math,
            "__builtins__": {},
        }
        result = eval(expr, {"__builtins__": {}}, safe_dict)

        # 格式化结果
        if isinstance(result, float):
            result = round(result, 4)
            # 如果是整数则去掉小数部分
            if result == int(result):
                result = int(result)

        return f"计算结果: {expression} = {result}"
    except ZeroDivisionError:
        return "错误：除数不能为零。"
    except Exception as e:
        return f"计算错误: {str(e)}"
