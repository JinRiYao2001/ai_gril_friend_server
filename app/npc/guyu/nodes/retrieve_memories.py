"""选景节点：双路并发检索记忆。

路径 A —— user_memories（Qdrant）：
  用用户消息语义检索该用户的历史记忆片段
  （用户说过的事、偏好、重要经历等）

路径 B —— guyu_experiences（Qdrant）：
  用用户消息语义检索顾鱼的人生经历片段
  （从小说/虚构数据导入，按话题动态注入，让她"有过去"）

两路并发执行，互不阻塞。
"""

import asyncio

from app.npc.guyu.state import AgentState
from app.memory.long_term import search_npc_experiences, search_user_memories


async def retrieve_memories(state: AgentState) -> dict:
    query = state["user_message"]
    user_id = state["user_id"]

    user_memories, npc_life_memories = await asyncio.gather(
        search_user_memories(user_id, query, top_k=3),
        search_npc_experiences(query, top_k=2),
    )

    return {
        "user_memories": user_memories,
        "npc_life_memories": npc_life_memories,
    }
