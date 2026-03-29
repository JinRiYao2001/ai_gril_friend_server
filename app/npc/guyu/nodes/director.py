"""导演节点：在演员开口前给出执导指令。

导演读取完整场景信息（情绪状态、关系阶段、检索记忆、近期对话），
输出一段自然语言执导指令，写入 state["acting_instructions"]，
由演员节点注入 system prompt 末尾。

temperature 0.3 —— 导演要分析准确，不需要太多随机性。
"""

import logging

from langchain_core.messages import HumanMessage

from app.npc.guyu.state import AgentState
from app.npc.guyu.prompts import build_director_prompt
from app.core.llm import get_llm

logger = logging.getLogger(__name__)


async def director_guide(state: AgentState) -> dict:
    prompt = build_director_prompt(state)
    llm = get_llm(temperature=0.3)
    response = await llm.ainvoke([HumanMessage(content=prompt)])

    logger.info("[director] response type=%s content_len=%d content_preview=%r",
                type(response).__name__,
                len(response.content or ""),
                (response.content or "")[:200])

    acting_instructions = response.content.strip()
    return {"acting_instructions": acting_instructions}
