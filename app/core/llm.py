"""共享 LLM 客户端工厂。

所有 LangChain LLM 调用通过此模块获取实例，统一配置来源。

不同节点对 temperature 要求不同：
  导演节点   0.3  —— 分析性，结果一致
  演员节点   0.9  —— 创造性，每次略有变化
  工具调用   0.1  —— 精确，结构化输出（记忆提取、摘要）
"""

from langchain_openai import ChatOpenAI

from app.config import settings


def get_llm(temperature: float = 0.7, max_tokens: int | None = None) -> ChatOpenAI:
    """
    返回配置好的 ChatOpenAI 实例。

    ChatOpenAI 实例创建开销极低（不在构造时建连接），
    各节点按需调用，携带各自合适的 temperature。

    max_tokens：思考模型（如 QwQ）需要显式调大，否则 thinking tokens 会耗尽默认
    4096 上限导致实际回复为空（finish_reason='length'）。
    """
    kwargs = dict(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        temperature=temperature,
        extra_body={"thinking": False},
    )
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    return ChatOpenAI(**kwargs)
