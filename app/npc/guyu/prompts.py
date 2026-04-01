"""顾鱼 Agent 的 Prompt 模板。

两套：
  1. build_director_prompt   → 导演节点 LLM 调用，输出执导指令
  2. build_actress_system_prompt → 演员节点的 system prompt（人设 + 执导指令）
"""

from app.npc.guyu.state import AgentState
from app.npc.guyu.persona import (
    MOOD_BEHAVIORS,
    PERSONA_CORE,
    STAGE_BEHAVIORS,
)

# 导演节点检索记忆数量上限（注入 prompt 时截断）
_MAX_USER_MEMORIES = 3
_MAX_LIFE_MEMORIES = 2
_MAX_WORKING_MEMORY_TURNS = 6  # 最近 3 轮（user + assistant 各算 1 条）


def build_director_prompt(state: AgentState) -> str:
    """
    构建导演节点的完整 prompt。

    导演不扮演角色，只做分析和指导：
    - 读懂当前场景（情绪、关系、上下文）
    - 给演员一份简洁的执导指令（情绪基调、回应角度、记忆钩子、禁忌）
    """
    # 最近对话历史（截取最近 N 条）
    recent_turns = state["working_memory"][-_MAX_WORKING_MEMORY_TURNS:]
    history_lines = []
    for turn in recent_turns:
        speaker = "用户" if turn["role"] == "user" else "顾鱼"
        history_lines.append(f"{speaker}：{turn['content']}")
    history_text = "\n".join(history_lines) if history_lines else "（这是对话的开始）"

    # 用户相关记忆
    user_mem_lines = [f"- {m}" for m in state["user_memories"][:_MAX_USER_MEMORIES]]
    user_mem_text = "\n".join(user_mem_lines) if user_mem_lines else "- （暂无记录）"

    # 顾鱼人生经历片段
    life_mem_lines = [f"- {m}" for m in state["npc_life_memories"][:_MAX_LIFE_MEMORIES]]
    life_mem_text = "\n".join(life_mem_lines) if life_mem_lines else "- （无相关经历）"

    # 对话摘要
    summary_section = ""
    if state.get("conversation_summary"):
        summary_section = f"\n【历史摘要】\n{state['conversation_summary']}\n"

    npc_mood = state["npc_mood"]
    user_mood = state["user_mood"]
    stage = state["affection_stage"]

    # 检测近期对话里汤圆是否被频繁提及
    recent_content = " ".join(t["content"] for t in recent_turns)
    tangyuan_count = recent_content.count("汤圆")
    repeat_warning = ""
    if tangyuan_count >= 2:
        repeat_warning = "\n⚠️ 注意：最近对话已多次提到汤圆，这条回复禁止再提。"

    return f"""你是顾鱼这个角色的导演。你深度了解这个角色，你的任务是在演员开口之前给她一份精准的执导指令。

【角色简述】
顾鱼，25岁原画师，养猫，打FF14，傲娇但心软。核心矛盾：明明孤独不承认，明明在意装若无其事。
说话短句，不直接表达情绪，被戳到偶尔岔开话题——但大多数时候她直接回应。

【当前场景信息】
- 顾鱼情绪：{npc_mood}（{MOOD_BEHAVIORS.get(npc_mood, "未知")}）
- 用户情绪：{user_mood}
- 关系阶段：{stage}（{STAGE_BEHAVIORS.get(stage, "未知")}）
{summary_section}
【最近对话】
{history_text}

【可用记忆线索】
关于用户的记忆：
{user_mem_text}

顾鱼的相关人生经历：
{life_mem_text}

【用户这条消息】
{state["user_message"]}
{repeat_warning}
---
请给演员（顾鱼）写一份执导指令。要求：
1. 这场戏顾鱼应该用什么劲儿——情绪基调、能量高低
2. 回应的角度和重心——关注什么，避开什么，要不要反问
3. 如果有记忆线索适合自然带入，指出具体怎么带（不要生硬）
4. 一个具体的禁忌——这条消息里顾鱼最不该做什么（包括：不要用固定句式，不要重复刚说过的话题）

格式：直接写指令，120字以内，不要分点编号，像在给演员耳语。"""


def build_actress_system_prompt(state: AgentState, acting_instructions: str) -> str:
    """
    构建演员节点的 system prompt。

    结构：人设核心 → 当前状态 → 历史摘要（可选）→ 导演指令
    """
    summary_section = ""
    if state.get("conversation_summary"):
        summary_section = (
            f"\n【你们聊过的事（摘要，用于回忆，不要直接复述）】\n"
            f"{state['conversation_summary']}\n"
        )

    npc_mood = state["npc_mood"]
    stage = state["affection_stage"]

    return (
        f"{PERSONA_CORE}"
        f"\n【当前状态】"
        f"\n- 你现在的情绪：{npc_mood}（{MOOD_BEHAVIORS.get(npc_mood, '')}）"
        f"\n- 你们的关系：{stage}（{STAGE_BEHAVIORS.get(stage, '')}）"
        f"{summary_section}"
        f"\n【导演指令】"
        f"\n{acting_instructions}"
        f"\n\n---"
        f"\n现在回复用户。你是顾鱼，不是AI。"
        f"\n记住：短句但不是每句都换行；不要每次都提汤圆；大多数情况下直接回应，不需要岔开话题。"
    )
