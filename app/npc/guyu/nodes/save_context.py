"""场务节点：对话结束后持久化所有数据。

写入顺序：
  1. Redis working_memory  —— append user + assistant 两条消息
  2. PG chat_messages      —— 持久化两条消息
  3. Qdrant user_memories  —— 批量写入 memory_candidates（可为空）
  4. PG conversations      —— 每 SUMMARY_INTERVAL 轮触发一次摘要压缩

摘要压缩策略：
  将现有摘要 + 最近对话历史 → LLM → 新摘要
  不阻塞主流程（即使压缩失败，消息已持久化）
"""

import logging

from langchain_core.messages import HumanMessage

from app.npc.guyu.state import AgentState
from app.core.llm import get_llm
from app.database import AsyncSessionLocal
from app.memory.long_term import save_user_memory
from app.memory.summary import (
    SUMMARY_UPDATE_INTERVAL,
    count_messages,
    save_chat_message,
    update_conversation_summary,
)
from app.memory.working_memory import append_message

logger = logging.getLogger(__name__)

_SUMMARY_PROMPT_TEMPLATE = """请将以下对话历史压缩成一段简洁的摘要（150字以内），
用于帮助 AI 在未来的对话中记住重要背景。

【已有摘要】
{existing_summary}

【最近对话】
{recent_dialogue}

要求：
- 保留重要事实、用户的个人信息、两人之间的重要互动
- 删除无意义的闲聊
- 用客观陈述句，第三人称视角
- 不超过 150 字

直接输出摘要内容，不要任何前缀。"""


async def _maybe_update_summary(
    conversation_id: str,
    state: AgentState,
) -> None:
    """检查是否需要压缩摘要，需要则执行（失败不抛出）。"""
    try:
        async with AsyncSessionLocal() as db:
            msg_count = await count_messages(db, conversation_id)
            # 每 SUMMARY_UPDATE_INTERVAL 轮（×2条）触发一次
            if msg_count == 0 or msg_count % (SUMMARY_UPDATE_INTERVAL * 2) != 0:
                return

            # 构建摘要输入
            existing = state.get("conversation_summary") or "（暂无）"
            recent_lines = []
            for turn in state["working_memory"]:
                speaker = "用户" if turn["role"] == "user" else "顾鱼"
                recent_lines.append(f"{speaker}：{turn['content']}")
            # 加上本轮新对话
            recent_lines.append(f"用户：{state['user_message']}")
            recent_lines.append(f"顾鱼：{state['final_reply']}")
            recent_dialogue = "\n".join(recent_lines)

            prompt = _SUMMARY_PROMPT_TEMPLATE.format(
                existing_summary=existing,
                recent_dialogue=recent_dialogue,
            )
            llm = get_llm(temperature=0.1)
            response = await llm.ainvoke([HumanMessage(content=prompt)])
            new_summary = response.content.strip()

            await update_conversation_summary(db, conversation_id, new_summary)
            await db.commit()
            logger.info("摘要已更新 conversation=%s", conversation_id)

    except Exception as e:
        logger.warning("摘要更新失败（不影响主流程）: %s", e)


async def save_context(state: AgentState) -> dict:
    conversation_id = state["conversation_id"]
    user_id = state["user_id"]
    user_message = state["user_message"]
    final_reply = state["final_reply"]

    # 1. Redis：追加本轮两条消息
    await append_message(conversation_id, "user", user_message)
    await append_message(conversation_id, "assistant", final_reply)

    # 2. PG：持久化消息 + 可能的摘要更新
    try:
        async with AsyncSessionLocal() as db:
            await save_chat_message(db, conversation_id, "user", user_message)
            await save_chat_message(db, conversation_id, "assistant", final_reply)
            await db.commit()
    except Exception as e:
        logger.error("消息持久化失败: %s", e)

    # 3. Qdrant：写入记忆候选项（逐条，失败单条跳过）
    for candidate in state.get("memory_candidates", []):
        try:
            await save_user_memory(user_id, candidate)
        except Exception as e:
            logger.warning("记忆写入失败 [%s]: %s", candidate, e)

    # 4. 摘要压缩（条件触发，失败不影响主流程）
    await _maybe_update_summary(conversation_id, state)

    return {}
