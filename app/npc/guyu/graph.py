"""顾鱼 Agent 的 LangGraph 图定义。

节点执行顺序（线性，无条件分支）：

  load_context
      ↓
  retrieve_memories
      ↓
  director_guide          ← LLM Call #1（导演，temperature=0.3）
      ↓
  actress_generate        ← LLM Call #2（演员，temperature=0.9）
      ↓
  post_process            ← LLM Call #3（记忆提取，temperature=0.1）
      ↓
  save_context            ← 写 Redis / PG / Qdrant；每 N 轮触发摘要 LLM

对外暴露 `agent_graph`，调用方式：
  result = await agent_graph.ainvoke(initial_state)
  reply  = result["final_reply"]
"""

from langgraph.graph import END, START, StateGraph

from app.npc.guyu.nodes.actress import actress_generate
from app.npc.guyu.nodes.director import director_guide
from app.npc.guyu.nodes.load_context import load_context
from app.npc.guyu.nodes.post_process import post_process
from app.npc.guyu.nodes.retrieve_memories import retrieve_memories
from app.npc.guyu.nodes.save_context import save_context
from app.npc.guyu.state import AgentState


def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("load_context", load_context)
    graph.add_node("retrieve_memories", retrieve_memories)
    graph.add_node("director_guide", director_guide)
    graph.add_node("actress_generate", actress_generate)
    graph.add_node("post_process", post_process)
    graph.add_node("save_context", save_context)

    graph.add_edge(START, "load_context")
    graph.add_edge("load_context", "retrieve_memories")
    graph.add_edge("retrieve_memories", "director_guide")
    graph.add_edge("director_guide", "actress_generate")
    graph.add_edge("actress_generate", "post_process")
    graph.add_edge("post_process", "save_context")
    graph.add_edge("save_context", END)

    return graph


# 模块加载时编译，之后复用同一个 compiled graph
agent_graph = _build_graph().compile()
