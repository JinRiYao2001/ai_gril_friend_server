import uuid


def make_thread_id(user_id: uuid.UUID, target_id: uuid.UUID, target_type: str) -> str:
    """
    Stable thread identifier for a conversation.
    - user-user: sorted so A→B and B→A share the same thread
    - user-npc: user-specific since each user has their own NPC story
    """
    if target_type == "npc":
        return f"{user_id}:{target_id}:npc"
    ids = sorted([str(user_id), str(target_id)])
    return f"{ids[0]}:{ids[1]}:user"
