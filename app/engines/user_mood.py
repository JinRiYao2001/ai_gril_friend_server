"""用户情绪检测引擎。

Phase 2: 直接返回 "neutral"，不做任何计算。
Phase 3: 替换为基于 LLM 的情绪分类器，分析用户消息文本。

可选情绪值：neutral / happy / sad / anxious / angry / excited
"""


async def detect_user_mood(message: str) -> str:
    """
    检测用户当前情绪。

    Args:
        message: 用户发送的消息文本

    Returns:
        情绪标签字符串
    """
    # Phase 3: 调用 LLM 对 message 做情绪分类
    return "neutral"
