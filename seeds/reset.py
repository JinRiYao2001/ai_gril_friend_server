"""重置所有数据，回到全新状态，然后重新写入种子数据。

清除内容：
  - PostgreSQL：清空 chat_messages、conversations、affections、users 表的数据（保留表结构）
  - Redis：清空整个 working memory DB
  - Qdrant：删除重建 user_memories collection（保留 guyu_experiences）

用法：
  python seeds/reset.py
  python seeds/reset.py --keep-npc-memory   # 同时清除 guyu_experiences
"""

import argparse
import asyncio

import redis.asyncio as aioredis
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams
from sqlalchemy import text

from app.config import settings
from app.database import AsyncSessionLocal
from app.memory.long_term import COLLECTION_NPC_EXPERIENCES, COLLECTION_USER_MEMORIES
from seeds.seed import seed

# 清空顺序：先子表后父表（应用层无外键，顺序无强制要求，语义清晰即可）
_PG_TABLES = [
    "chat_messages",
    "conversations",
    "affections",
    "users",
]


async def reset_postgres() -> None:
    print("[reset] PostgreSQL: 清空数据...")
    async with AsyncSessionLocal() as db:
        for table in _PG_TABLES:
            await db.execute(text(f"DELETE FROM {table}"))
            print(f"  ✓ {table}")
        await db.commit()
    print("[reset] PostgreSQL 完成")


async def reset_redis() -> None:
    print("[reset] Redis: 清空 working memory DB...")
    client = aioredis.from_url(settings.redis_url)
    try:
        await client.flushdb()
        print("  ✓ flushdb")
    finally:
        await client.aclose()
    print("[reset] Redis 完成")


async def reset_qdrant_collection(collection_name: str) -> None:
    """删除并重建指定 collection（清数据，保持 collection 存在）。"""
    print(f"[reset] Qdrant: 重建 {collection_name}...")
    client = AsyncQdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    try:
        collections = await client.get_collections()
        names = [c.name for c in collections.collections]
        if collection_name in names:
            await client.delete_collection(collection_name)
            print(f"  ✓ 已删除 {collection_name}")
        await client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=settings.embedding_dimension,
                distance=Distance.COSINE,
            ),
        )
        print(f"  ✓ 已重建 {collection_name}")
    finally:
        await client.close()


async def main(clear_npc_memory: bool) -> None:
    print("=" * 50)
    print("开始重置所有数据")
    print("=" * 50)

    await reset_postgres()
    await reset_redis()
    await reset_qdrant_collection(COLLECTION_USER_MEMORIES)

    if clear_npc_memory:
        await reset_qdrant_collection(COLLECTION_NPC_EXPERIENCES)
        print(f"[reset] {COLLECTION_NPC_EXPERIENCES} 已清空")
    else:
        print(f"[reset] 保留 {COLLECTION_NPC_EXPERIENCES}（NPC 人生经历）")

    print()
    print("=" * 50)
    print("重置完成，写入种子数据...")
    print("=" * 50)
    await seed()

    print("\n全部完成。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重置所有数据并重新写入种子数据")
    parser.add_argument(
        "--clear-npc-memory",
        action="store_true",
        help="同时清除 guyu_experiences（NPC 人生经历片段）",
    )
    args = parser.parse_args()
    asyncio.run(main(clear_npc_memory=args.clear_npc_memory))
