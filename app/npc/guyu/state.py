from typing import TypedDict


class AgentState(TypedDict):
    # ── 外部输入（API 层在调用 agent 前准备好）──────────────────────────
    user_id: str
    conversation_id: str
    user_message: str

    # 三个情绪/关系字段：agent 内部只读，由外部引擎写入
    user_mood: str          # 用户当前情绪；Phase 2 固定 "neutral"
    npc_mood: str           # 顾鱼当前情绪；从 DB affections.npc_mood 读取
    affection_score: float  # 好感度数值
    affection_stage: str    # 好感度阶段

    # ── 场记节点加载（load_context）────────────────────────────────────
    working_memory: list[dict]        # Redis 最近 N 轮对话，[{role, content}]
    conversation_summary: str | None  # PG conversations.summary

    # ── 选景节点检索（retrieve_memories）──────────────────────────────
    user_memories: list[str]      # 用户相关长期记忆片段（Qdrant user_memories）
    npc_life_memories: list[str]  # 顾鱼人生经历片段（Qdrant guyu_experiences）

    # ── 导演节点输出（director_guide）─────────────────────────────────
    acting_instructions: str  # 注入演员 system prompt 末尾的执导指令

    # ── 演员节点输出（actress_generate）──────────────────────────────
    final_reply: str

    # ── 后处理标记（post_process → save_context）──────────────────────
    memory_candidates: list[str]  # 值得写入 Qdrant user_memories 的内容片段
