"""演员节点：顾鱼本人开口说话。

System prompt = 顾鱼人设核心 + 当前状态 + 导演执导指令
消息历史 = working_memory（最近 N 轮）+ 本轮用户消息

temperature 0.9 —— 演员需要有变化，同样的场景每次回应略有不同，
才不会让人感到机械。
"""

import logging

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.npc.guyu.state import AgentState
from app.npc.guyu.prompts import build_actress_system_prompt
from app.core.llm import get_llm

logger = logging.getLogger(__name__)


async def actress_generate(state: AgentState) -> dict:
    system_prompt = build_actress_system_prompt(
        state,
        state["acting_instructions"],
    )

    # 构建消息列表：system + 历史对话 + 当前用户消息
    messages: list = [SystemMessage(content=system_prompt)]

    for turn in state["working_memory"]:
        if turn["role"] == "user":
            messages.append(HumanMessage(content=turn["content"]))
        else:
            messages.append(AIMessage(content=turn["content"]))

    messages.append(HumanMessage(content=state["user_message"]))

    logger.info("[actress] sending %d messages to LLM", len(messages))

    # 思考模型会消耗大量 thinking tokens，需要放开上限；
    # 非思考模型此参数无害（实际输出远不到 16384）。
    llm = get_llm(temperature=0.9, max_tokens=16384)
    response = await llm.ainvoke(messages)

    logger.info("[actress] response type=%s content_len=%d content_preview=%r",
                type(response).__name__,
                len(response.content or ""),
                (response.content or "")[:300])

    # 如果 content 为空，尝试从 additional_kwargs 或 response_metadata 里取
    content = response.content
    if not content:
        raw_kwargs = getattr(response, "additional_kwargs", {})
        raw_meta = getattr(response, "response_metadata", {})
        logger.warning(
            "[actress] content empty — full response dump:\n"
            "  type=%s\n"
            "  content=%r\n"
            "  additional_kwargs=%r\n"
            "  response_metadata=%r\n"
            "  id=%r\n"
            "  usage_metadata=%r",
            type(response).__name__,
            response.content,
            raw_kwargs,
            raw_meta,
            getattr(response, "id", None),
            getattr(response, "usage_metadata", None),
        )
        # 部分思考模型把输出放在 reasoning_content 里（如 QwQ）
        reasoning = raw_kwargs.get("reasoning_content") or raw_meta.get("reasoning_content")
        if reasoning:
            logger.warning("[actress] fallback to reasoning_content len=%d", len(reasoning))
            content = reasoning

    final_reply = (content or "").strip()
    return {"final_reply": final_reply}
