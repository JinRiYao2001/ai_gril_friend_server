"""
NPC Agent 路由

根据 npc_id 返回对应的 agent graph。
目前所有 NPC 都使用 Madalyn 的 agent，后续在 NPC 表加 agent_key 字段后改为动态路由。
"""

from langgraph.graph.state import CompiledStateGraph


def get_agent(npc_id: str) -> CompiledStateGraph:
    # TODO: 根据 npc.agent_key 动态路由到不同 agent
    from npc.madalyn.graph import agent_graph
    return agent_graph
