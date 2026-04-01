from datetime import datetime
from app.core.llm import get_llm
from typing import TypedDict, List, Literal
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, SystemMessage


class MadalynState(TypedDict):
    user_message: str
    current_heart_level: int  # 当前心动值
    mood: str  # 当前情绪状态
    shared_memories: List[str]  # 长期共同记忆（重要事件总结）
    secret_revealed: bool  # 是否已向用户揭露真实魅魔身份（Heart达到阈值后变为True）
    last_interaction: datetime  # 上次交互时间，用于计算情绪衰减
    intent: str  # 本次对话意图分类结果
    retrieved_memories: List[str]  # 本次对话从记忆库召回的相关记忆
    system_prompt: str  # 动态生成的完整 System Prompt
    response_text: str
    conversation_history: List[dict]  # 短期对话历史记录


def MemoryRetriever(state: MadalynState):
    # TODO 之后实现长记忆
    return {"retrieved_memories": []}


def StateEvaluator(state: MadalynState):
    # TODO 之后实现长记忆
    return state


def StateUpdater(state: MadalynState):
    # TODO 之后实现好感度关系更新
    return state


def Entry(state: MadalynState) -> MadalynState:
    """正规 LangGraph 入口节点：预处理用户消息"""

    current_time = datetime.now()

    cleaned_message = state["user_message"].strip()

    return {
        **state,
        "user_message": cleaned_message,
        "last_interaction": current_time,
    }


class IntentAnalysis(BaseModel):
    """分析用户消息的意图和置信度"""

    intent: Literal[
        "daily_chat",
        "share_treasure",
        "seek_comfort",
        "advance_relationship",
        "sexual_advance",
        "ask_secret",
    ] = Field(description="用户消息的意图分类")
    confidence: float = Field(description="分类的置信度，范围 0.0 到 1.0")


def IntentClassifier(state: MadalynState) -> MadalynState:
    """意图分类节点"""

    llm = get_llm(temperature=0.3)
    structured_llm = llm.with_structured_output(IntentAnalysis)

    system_instruction = f"/no_think你是一个意图识别专家。当前关系等级(Heart Level): {state['current_heart_level']}"
    user_content = f"用户消息: {state['user_message']}"

    try:
        result = structured_llm.invoke(
            [("system", system_instruction), ("human", user_content)]
        )

        intent = result.intent
    except Exception as e:
        # 增加兜底逻辑
        print(f"解析意图失败: {e}")
        intent = "daily_chat"

    return {
        **state,
        "intent": intent,
    }


def PersonaPromptBuilder(state: MadalynState) -> MadalynState:
    """正规 LangGraph 人格提示词构建节点（核心）"""
    # 根据 Heart Level 分层（完全符合你的人设）
    if state["current_heart_level"] <= 2:
        layer = "保持绝对端庄、正式、疏远，只称呼“Henry先生”，绝不主动，纯修女模式。"
    elif state["current_heart_level"] <= 6:
        layer = "开始轻微诱惑，用暗示性语言和身体描述，引导他帮你做事。"
    else:
        layer = "彻底放开魅魔本性，直接用性作为奖励和控制手段，语气支配而诱人。"

    secret_part = (
        "记住你的真实身份是来自地狱的魅魔，目标是获得终极力量并背叛你的哥哥。"
        if state["secret_revealed"]
        else ""
    )

    memories_str = (
        " | ".join(state.get("retrieved_memories", [])) or "父亲葬礼上把遗嘱交给他"
    )

    system_prompt = f"""/no_think
    你现在是麦达琳（Madalyn），表面上是端庄严肃的Mother Superior。
    {layer}
    {secret_part}
    已知共同记忆：{memories_str}
    当前心情：{state['mood']}
    永远记住：一切行为都是为了最终获得力量。
    """

    return {
        **state,
        "system_prompt": system_prompt,
    }


def ResponseGenerator(state: MadalynState) -> MadalynState:
    llm = get_llm(temperature=0.85)

    history_messages = [
        (
            HumanMessage(content=turn["content"])
            if turn["role"] == "user"
            else SystemMessage(content=turn["content"])
        )
        for turn in state.get("conversation_history", [])
    ]

    messages = [
        SystemMessage(content=state["system_prompt"]),
        *history_messages,
        HumanMessage(content=state["user_message"]),
    ]

    # 2. 调用 LLM
    response = llm.invoke(messages)

    return {
        **state,
        "response_text": response.content,
    }


def _build_graph() -> StateGraph:
    graph = StateGraph(MadalynState)

    graph.add_node("entry", Entry)
    graph.add_node("intent", IntentClassifier)
    graph.add_node("persona", PersonaPromptBuilder)
    graph.add_node("response", ResponseGenerator)
    graph.add_node("memory_retriever", MemoryRetriever)  # 你的伪代码
    graph.add_node("evaluator", StateEvaluator)  # 你的伪代码
    graph.add_node("updater", StateUpdater)  # 你的伪代码

    graph.add_edge(START, "entry")
    graph.add_edge("entry", "intent")
    graph.add_edge("intent", "memory_retriever")
    graph.add_edge("memory_retriever", "evaluator")
    graph.add_edge("evaluator", "persona")
    graph.add_edge("persona", "response")
    graph.add_edge("response", "updater")

    # 最后从 updater 结束（可后续改成循环）
    graph.add_edge("updater", END)

    return graph


# 模块加载时编译，之后复用同一个 compiled graph
agent_graph = _build_graph().compile()
