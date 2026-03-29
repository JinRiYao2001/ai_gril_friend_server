"""好感度引擎。

Phase 2: 直接返回当前值，不做任何计算。
Phase 3: 替换为好感度计算引擎，分析对话内容给出增减 delta。

好感度规则（Phase 3 实现思路）：
  +delta: 用户表现出兴趣/关心/共鸣/记住了她说过的事
  -delta: 用户冷漠/催促/说出让她不舒服的话
  阶段升降由 score 区间驱动，见 persona.AFFECTION_STAGES
"""

_STAGE_THRESHOLDS = [
    (80, "lover"),
    (60, "close_friend"),
    (40, "friend"),
    (20, "acquaintance"),
    (0,  "stranger"),
]


def score_to_stage(score: float) -> str:
    """根据好感度数值返回对应阶段标签。"""
    for threshold, stage in _STAGE_THRESHOLDS:
        if score >= threshold:
            return stage
    return "stranger"


async def update_affection(
    user_message: str,
    npc_reply: str,
    current_score: float,
    current_stage: str,
) -> tuple[float, str]:
    """
    根据本轮对话更新好感度。

    Args:
        user_message:  用户本轮消息
        npc_reply:     NPC 本轮回复
        current_score: 当前好感度数值
        current_stage: 当前好感度阶段

    Returns:
        (new_score, new_stage)（Phase 2 原样返回）
    """
    # Phase 3: 好感度计算逻辑
    return current_score, current_stage
