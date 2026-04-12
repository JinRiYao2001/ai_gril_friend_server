"""
清除所有消息历史和向量数据

清除范围：
  - messages 表：全部删除
  - conversations 表：last_message_id / last_message_at / unread_count 重置
  - friendships 表：history_summary / summary_covers_through_at 清空
  - Qdrant：删除并重建 npc_memories 集合

用法：
  python scripts/clear_history.py           # 交互确认
  python scripts/clear_history.py --yes     # 跳过确认（CI / 脚本调用）
"""

import asyncio
import argparse
import sys
import os

# 确保能找到项目模块
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.config import settings


async def clear_postgres():
    """清除 PostgreSQL 中的消息历史和摘要。"""
    import asyncpg

    # asyncpg 直连（绕过 SQLAlchemy，避免 ORM 开销）
    url = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(url)
    try:
        async with conn.transaction():
            # 1. 删除所有消息（result 格式: "DELETE N"）
            result = await conn.execute("DELETE FROM messages")
            msg_count = int(result.split()[-1]) if result else 0
            print(f"  [PG] messages 已删除 {msg_count} 条")

            # 2. 重置 conversations 统计字段
            result = await conn.execute(
                """
                UPDATE conversations
                SET last_message_id = NULL,
                    last_message_at  = NULL,
                    unread_count     = 0
                """
            )
            conv_count = int(result.split()[-1]) if result else 0
            print(f"  [PG] conversations 已重置 {conv_count} 条")

            # 3. 清空 friendships 摘要
            result = await conn.execute(
                """
                UPDATE friendships
                SET history_summary           = NULL,
                    summary_covers_through_at = NULL
                """
            )
            fs_count = int(result.split()[-1]) if result else 0
            print(f"  [PG] friendships 摘要已清空 {fs_count} 条")
    finally:
        await conn.close()


async def clear_qdrant():
    """删除并重建 Qdrant 中的 npc_memories 集合。"""
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.models import Distance, VectorParams

    COLLECTION = "npc_memories"

    client = AsyncQdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
    )
    try:
        collections = await client.get_collections()
        existing = {c.name for c in collections.collections}

        if COLLECTION in existing:
            # 先查当前向量数量
            info = await client.get_collection(COLLECTION)
            point_count = info.points_count
            await client.delete_collection(COLLECTION)
            print(f"  [Qdrant] 集合 '{COLLECTION}' 已删除（共 {point_count} 条向量）")
        else:
            print(f"  [Qdrant] 集合 '{COLLECTION}' 不存在，跳过")

        # 重建空集合，保持与 memory.py 一致的配置
        await client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(
                size=settings.llm_embedding_dim,
                distance=Distance.COSINE,
            ),
        )
        print(f"  [Qdrant] 集合 '{COLLECTION}' 已重建（dim={settings.llm_embedding_dim}）")
    finally:
        await client.close()


async def main(skip_confirm: bool):
    print("=" * 50)
    print("  即将清除所有消息历史和向量数据")
    print("  涉及：messages / conversations / friendships / Qdrant npc_memories")
    print("=" * 50)

    if not skip_confirm:
        answer = input("确认清除？输入 yes 继续：").strip().lower()
        if answer != "yes":
            print("已取消。")
            return

    print("\n[1/2] 清除 PostgreSQL 数据...")
    try:
        await clear_postgres()
    except Exception as e:
        print(f"  [PG] 失败：{e}")
        raise

    print("\n[2/2] 清除 Qdrant 向量数据...")
    try:
        await clear_qdrant()
    except Exception as e:
        print(f"  [Qdrant] 失败：{e}")
        raise

    print("\n完成。所有消息历史和向量数据已清除。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="清除消息历史和向量数据")
    parser.add_argument(
        "--yes", "-y",
        action="store_true",
        help="跳过交互确认，直接执行",
    )
    args = parser.parse_args()
    asyncio.run(main(skip_confirm=args.yes))
