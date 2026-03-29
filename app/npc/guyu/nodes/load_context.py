"""场记节点：加载本轮对话所需的上下文。

职责：
  - 从 Redis 读取 working memory（最近 N 轮对话）
  - 从 PG 读取对话摘要（short-term memory）

说明：
  affection / npc_mood / user_mood 由 API 层在调用 agent 前写入 state，
  此节点不重复读取，只填 working_memory 和 conversation_summary。
"""

from app.npc.guyu.state import AgentState
from app.database import AsyncSessionLocal
from app.memory.summary import get_conversation_summary
from app.memory.working_memory import get_working_memory


async def load_context(state: AgentState) -> dict:
    conversation_id = state["conversation_id"]

    # 并发读 Redis + PG
    import asyncio

    async def _read_summary() -> str | None:
        async with AsyncSessionLocal() as db:
            return await get_conversation_summary(db, conversation_id)

    working_memory, conversation_summary = await asyncio.gather(
        get_working_memory(conversation_id),
        _read_summary(),
    )

    return {
        "working_memory": working_memory,
        "conversation_summary": conversation_summary,
    }
