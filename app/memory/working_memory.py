"""Working Memory —— Redis 实现。

存储结构：
  key:   wm:{conversation_id}
  type:  Redis List
  元素:  JSON 字符串 {"role": "user"|"assistant", "content": "..."}
  顺序:  RPUSH 追加，旧消息在左，新消息在右

容量控制：每次写入后 LTRIM，保留最近 max_turns * 2 条
（每轮对话 = 1 条 user + 1 条 assistant）
"""

import json

import redis.asyncio as aioredis

from app.config import settings

_client: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    """返回共享的 Redis 异步客户端（lazy singleton）。"""
    global _client
    if _client is None:
        _client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _client


def _wm_key(conversation_id: str) -> str:
    return f"wm:{conversation_id}"


async def get_working_memory(
    conversation_id: str,
    max_turns: int | None = None,
) -> list[dict]:
    """
    读取最近 N 轮对话记录。

    Args:
        conversation_id: 对话 ID
        max_turns:       返回轮数，None 时使用配置默认值

    Returns:
        [{"role": "user"|"assistant", "content": "..."}]，按时间升序
    """
    if max_turns is None:
        max_turns = settings.working_memory_max_turns

    client = get_redis()
    key = _wm_key(conversation_id)
    items = await client.lrange(key, -(max_turns * 2), -1)
    return [json.loads(item) for item in items]


async def append_message(
    conversation_id: str,
    role: str,
    content: str,
    max_turns: int | None = None,
) -> None:
    """
    追加一条消息到 working memory，并自动修剪超出容量的旧消息。

    Args:
        conversation_id: 对话 ID
        role:            "user" 或 "assistant"
        content:         消息内容
        max_turns:       保留轮数上限
    """
    if max_turns is None:
        max_turns = settings.working_memory_max_turns

    client = get_redis()
    key = _wm_key(conversation_id)
    payload = json.dumps({"role": role, "content": content}, ensure_ascii=False)

    pipe = client.pipeline()
    pipe.rpush(key, payload)
    pipe.ltrim(key, -(max_turns * 2), -1)
    await pipe.execute()


async def clear_working_memory(conversation_id: str) -> None:
    """清空某个对话的 working memory（调试用）。"""
    client = get_redis()
    await client.delete(_wm_key(conversation_id))
