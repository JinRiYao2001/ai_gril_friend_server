"""Long-term Memory —— Qdrant 实现。

两个 collection：

  user_memories     存用户相关记忆（按 user_id 过滤）
                    payload: {user_id, content, topic?, importance?}

  guyu_experiences  存顾鱼的人生经历片段（全局共享，无 user 过滤）
                    payload: {content, period?, category?, emotion?, tags?}

Embedding 使用 OpenAI 兼容接口（配置见 settings）。
"""

import uuid

from langchain_openai import OpenAIEmbeddings
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.config import settings

# Collection 名称常量
COLLECTION_USER_MEMORIES = "user_memories"
COLLECTION_NPC_EXPERIENCES = "guyu_experiences"

_qdrant: AsyncQdrantClient | None = None
_embeddings: OpenAIEmbeddings | None = None


def get_qdrant() -> AsyncQdrantClient:
    """返回共享的 Qdrant 异步客户端（lazy singleton）。"""
    global _qdrant
    if _qdrant is None:
        _qdrant = AsyncQdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
        )
    return _qdrant


def get_embeddings() -> OpenAIEmbeddings:
    """返回共享的 Embedding 客户端（lazy singleton）。"""
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            model=settings.embedding_model_name,
            openai_api_key=settings.llm_api_key,
            openai_api_base=settings.embedding_api_url,
            check_embedding_ctx_length=False,
        )
    return _embeddings


async def ensure_collections() -> None:
    """
    确保两个 collection 存在，不存在则创建。
    在应用启动时调用一次（main.py lifespan）。
    """
    client = get_qdrant()
    existing_names = {c.name for c in (await client.get_collections()).collections}

    for name in [COLLECTION_USER_MEMORIES, COLLECTION_NPC_EXPERIENCES]:
        if name not in existing_names:
            await client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(
                    size=settings.embedding_dimension,
                    distance=Distance.COSINE,
                ),
            )


# ── 检索 ─────────────────────────────────────────────────────────────────────

async def search_user_memories(
    user_id: str,
    query: str,
    top_k: int = 3,
) -> list[str]:
    """
    按语义检索用户相关记忆，结果过滤为指定 user_id。

    Returns:
        记忆内容字符串列表，按相关度降序
    """
    client = get_qdrant()
    emb = get_embeddings()
    query_vector = await emb.aembed_query(query)

    results = await client.query_points(
        collection_name=COLLECTION_USER_MEMORIES,
        query=query_vector,
        query_filter=Filter(
            must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
        ),
        limit=top_k,
    )
    return [p.payload["content"] for p in results.points if p.payload]


async def search_npc_experiences(
    query: str,
    top_k: int = 2,
) -> list[str]:
    """
    按语义检索顾鱼的人生经历片段（不过滤 user）。

    Returns:
        经历内容字符串列表，按相关度降序
    """
    client = get_qdrant()
    emb = get_embeddings()
    query_vector = await emb.aembed_query(query)

    results = await client.query_points(
        collection_name=COLLECTION_NPC_EXPERIENCES,
        query=query_vector,
        limit=top_k,
    )
    return [p.payload["content"] for p in results.points if p.payload]


# ── 写入 ─────────────────────────────────────────────────────────────────────

async def save_user_memory(
    user_id: str,
    content: str,
    metadata: dict | None = None,
) -> None:
    """
    将用户信息片段写入 user_memories collection。

    Args:
        user_id:  用户 ID
        content:  要存储的文本内容（一句话描述）
        metadata: 可选附加字段，如 {"topic": "工作", "importance": "high"}
    """
    client = get_qdrant()
    emb = get_embeddings()
    vector = (await emb.aembed_documents([content]))[0]

    payload: dict = {"user_id": user_id, "content": content}
    if metadata:
        payload.update(metadata)

    await client.upsert(
        collection_name=COLLECTION_USER_MEMORIES,
        points=[
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=payload,
            )
        ],
    )


async def save_npc_experience(
    content: str,
    metadata: dict | None = None,
) -> None:
    """
    将顾鱼的人生经历片段写入 guyu_experiences collection。
    通常只在数据初始化时调用（小说片段导入）。

    Args:
        content:  经历内容文本
        metadata: 可选，如 {"period": "college", "category": "gaming", "emotion": "nostalgic"}
    """
    client = get_qdrant()
    emb = get_embeddings()
    vector = (await emb.aembed_documents([content]))[0]

    payload: dict = {"content": content}
    if metadata:
        payload.update(metadata)

    await client.upsert(
        collection_name=COLLECTION_NPC_EXPERIENCES,
        points=[
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=payload,
            )
        ],
    )
