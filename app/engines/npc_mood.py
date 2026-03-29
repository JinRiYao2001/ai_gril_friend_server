"""NPC 情绪引擎。

Phase 2: 直接返回当前情绪，不做任何变化。
Phase 3: 替换为情绪状态机，根据对话事件驱动情绪转移。

情绪状态：neutral / engaged / withdrawn / irritated
转移规则（Phase 3 实现）：
  neutral   + 共同话题/被理解  → engaged
  engaged   + 被冷漠/话题无聊  → withdrawn
  any       + 被冒犯/催促      → irritated
  irritated + 对方道歉/转移    → neutral
"""


async def update_npc_mood(
    user_message: str,
    npc_reply: str,
    current_mood: str,
    affection_stage: str,
) -> str:
    """
    根据本轮对话更新 NPC 情绪。

    Args:
        user_message:    用户本轮消息
        npc_reply:       NPC 本轮回复
        current_mood:    NPC 当前情绪
        affection_stage: 当前好感阶段

    Returns:
        新情绪标签（Phase 2 原样返回 current_mood）
    """
    # Phase 3: 情绪状态机逻辑
    return current_mood
