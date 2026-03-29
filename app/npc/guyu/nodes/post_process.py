"""制片节点：对话结束后的后处理。

职责：
  从用户消息中提取值得长期记忆的信息片段（memory_candidates），
  供 save_context 节点写入 Qdrant user_memories。

判断标准：
  值得保存 —— 个人偏好、经历、计划、重要事实、情感状态
  不值得保存 —— 闲聊、单字回复、纯问候、上下文无意义的内容

使用 LLM 提取，要求返回 JSON 列表。
temperature 0.1 —— 提取任务要精确，不需要创造性。
"""

import json
import logging

from langchain_core.messages import HumanMessage

from app.npc.guyu.state import AgentState
from app.core.llm import get_llm

logger = logging.getLogger(__name__)

_EXTRACTION_PROMPT_TEMPLATE = """从下面这条用户消息中，提取值得长期记住的信息。

【判断标准】
值得保存：个人偏好/兴趣、经历和事件、计划或目标、重要情感状态、个人背景信息
不值得保存：纯闲聊、问候、没有实质内容的短句、对顾鱼的评价

【用户消息】
{user_message}

【输出要求】
以 JSON 数组返回，每项是一句完整的陈述句（第三人称，主语"用户"）。
如果没有值得记住的内容，返回空数组。

例：["用户最近在备考研究生入学考试", "用户喜欢打篮球，经常周末去打球"]
没有则：[]

只输出 JSON，不要任何其他文字。"""


async def post_process(state: AgentState) -> dict:
    user_message = state["user_message"]

    # 过短的消息（<8字）直接跳过，节省一次 LLM 调用
    if len(user_message.strip()) < 8:
        return {"memory_candidates": []}

    prompt = _EXTRACTION_PROMPT_TEMPLATE.format(user_message=user_message)
    llm = get_llm(temperature=0.1)

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        raw = response.content.strip()

        # 兼容 LLM 可能在 JSON 外包了 markdown code block
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        candidates = json.loads(raw)
        if not isinstance(candidates, list):
            candidates = []
        # 过滤空字符串
        candidates = [c for c in candidates if isinstance(c, str) and c.strip()]

    except Exception as e:
        logger.warning("post_process 记忆提取失败: %s", e)
        candidates = []

    return {"memory_candidates": candidates}
