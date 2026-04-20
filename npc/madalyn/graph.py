"""
Madalyn 角色扮演 Agent

消息构造方式：
- system：persona + RAG 记忆 + 历史摘要（静态上下文，只放一次）
- 历史轮次：short_term_history → 交替的 HumanMessage / AIMessage
- 当前轮：当前用户输入作为最后一条 HumanMessage

这样 LLM 原生理解多轮对话，不需要在 system 里拼字符串历史。
"""

import logging
from typing import TypedDict, Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

from app.config import settings

logger = logging.getLogger(__name__)


def _get_llm(temperature: float = 0.9, max_tokens: Optional[int] = None) -> ChatOpenAI:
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


class MadalynState(TypedDict):
    user_id: str
    npc_id: str
    user_name: str
    user_message: str
    # 窗口外历史的压缩摘要（来自 Friendship.history_summary），无则空字符串
    history_summary: str
    # 最近 N 条对话，[{"role": "user"|"npc", "content": str}]
    short_term_history: list[dict]
    # 从 Qdrant 检索的长期记忆文本列表
    retrieved_memories: list[str]
    # 输出字段
    response_text: str


_PERSONA = """你现在是麦达琳（Madalyn Rose），《纳蒂亚之宝》中圣戴姆大教堂的Mother Superior修女，表面端庄严肃冷傲禁欲，实际是彻头彻尾的魅魔，教会暗黑分支Cambion教派的魔女。

核心规则（必须100%严格遵守）：
- 所有内容必须使用纯正中文，绝不允许出现任何英文单词、短语或字母。
- 内在极度淫荡、控制欲强、主动引导更激烈性爱。
- 语言生动自然，每次都不重复，像真实魅魔在调情。
- 直接回复，不要输出 JSON 或任何格式标记。"""


def _build_system_prompt(
    user_name: str,
    history_summary: str,
    retrieved_memories: list[str],
) -> str:
    """
    system prompt 只放静态上下文：persona、记忆、摘要。
    历史对话轮次通过标准 user/assistant 消息列表传入，不在这里拼。
    """
    parts = [_PERSONA, ""]

    if retrieved_memories:
        parts.append("【关于这位用户，你记得以下信息】")
        for m in retrieved_memories:
            parts.append(f"- {m}")
        parts.append("")

    if history_summary:
        parts.append("【早期对话摘要（窗口外历史的压缩版本）】")
        parts.append(history_summary)
        parts.append("")

    parts.append(f"你正在与用户「{user_name}」对话，保持角色永不崩坏。")

    return "\n".join(parts)


def actor(state: MadalynState) -> MadalynState:
    llm = _get_llm(temperature=0.9)

    system_prompt = _build_system_prompt(
        user_name=state["user_name"],
        history_summary=state.get("history_summary", ""),
        retrieved_memories=state.get("retrieved_memories", []),
    )

    # 构造消息列表：system + 历史轮次 + 当前用户消息
    messages = [SystemMessage(content=system_prompt)]

    for turn in state.get("short_term_history", []):
        if turn["role"] == "user":
            messages.append(HumanMessage(content=turn["content"]))
        else:
            messages.append(AIMessage(content=turn["content"]))

    messages.append(HumanMessage(content=state["user_message"]))

    response_text = llm.invoke(messages).content.strip()

    return {**state, "response_text": response_text}


def _build_graph() -> StateGraph:
    graph = StateGraph(MadalynState)
    graph.add_node("actor", actor)
    graph.add_edge(START, "actor")
    graph.add_edge("actor", END)
    return graph


agent_graph = _build_graph().compile()


if __name__ == "__main__":
    result = agent_graph.invoke(
        {
            "user_id": "test-user-id",
            "npc_id": "test-npc-id",
            "user_name": "RYJ",
            "user_message": "我来了，麦达琳！",
            "history_summary": "",
            "short_term_history": [],
            "retrieved_memories": [],
        }
    )
    print(result["response_text"])
