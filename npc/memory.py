"""
通用 NPC 记忆管理器

设计：
- 单一 Qdrant 集合 "npc_memories"，所有 NPC 共用
- 每条向量带 user_id + npc_id payload，查询时两者都过滤，保证用户和 NPC 双重隔离
- 历史摘要存在 Friendship.history_summary（天然是 user+npc 唯一的），不进向量库

压缩流程（compress_if_needed）：
  1. 取 thread 内所有文本消息，最后 WINDOW_SIZE 条 = 当前窗口
  2. 读 Friendship.summary_covers_through_at，找出窗口外且未压缩的部分
  3. LLM 生成新的累积摘要 → 写回 Friendship
  4. 批量提取用户侧记忆 → 写入 Qdrant（向量化后带 user_id+npc_id）
"""

import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional

from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings

logger = logging.getLogger(__name__)

COLLECTION_NAME = "npc_memories"
WINDOW_SIZE = 20

_SUMMARY_PROMPT = """你是一个对话压缩助手。请根据新对话内容，对已有摘要进行增量更新。

{existing_section}需要处理的新对话内容：
{history_text}

更新规则：
- 只补充已有摘要中没有的新信息，不重复已知内容
- 保留用户透露的重要信息（名字、年龄、职业、喜好、情感状态等）
- 保留关系进展和重要情感变化
- 保留关键转折点或特殊事件
- 去除重复、寒暄等无信息量内容
- 最终摘要控制在100~300字，直接输出完整摘要文本，不加标题或格式标记

摘要："""

_EXTRACT_PROMPT = """从以下用户的发言中提取值得长期记忆的信息。

发言内容：
{user_messages}

提取规则：
- 只提取用户（非NPC）主动透露的客观信息
- 包含：姓名/昵称、年龄、职业、爱好、家庭、情感状态、对NPC的态度偏好
- 包含：用户的重要情感表达（爱意、失落、开心、愤怒等关键时刻）
- 不提取：角色扮演中的虚构内容、普通寒暄、已知重复信息

以JSON数组返回，每项格式：{{"content": "记忆内容", "type": "user_fact|preference|key_moment"}}
如无值得记忆的内容，返回 []
只输出JSON："""


class NPCMemoryManager:
    def __init__(self):
        self._qdrant: Optional[AsyncQdrantClient] = None
        self._openai: Optional[AsyncOpenAI] = None

    def _get_qdrant(self) -> AsyncQdrantClient:
        if self._qdrant is None:
            self._qdrant = AsyncQdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key,
            )
        return self._qdrant

    def _get_openai(self) -> AsyncOpenAI:
        if self._openai is None:
            self._openai = AsyncOpenAI(
                base_url=settings.llm_base_url,
                api_key=settings.llm_api_key,
            )
        return self._openai

    async def _ensure_collection(self):
        client = self._get_qdrant()
        collections = await client.get_collections()
        existing = {c.name for c in collections.collections}
        if COLLECTION_NAME not in existing:
            await client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=settings.llm_embedding_dim,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("Created Qdrant collection: %s", COLLECTION_NAME)

    async def _embed(self, text: str) -> list[float]:
        resp = await self._get_openai().embeddings.create(
            model=settings.llm_embedding_model,
            input=text,
        )
        return resp.data[0].embedding

    # ─────────────────────────────────────────────
    # 检索长期记忆
    # ─────────────────────────────────────────────

    async def retrieve_memories(
        self,
        user_id: str,
        npc_id: str,
        query: str,
    ) -> list[str]:
        """分类检索记忆：user_fact 强制召回 + 相似度检索其他类型，控制信噪比。"""
        try:
            await self._ensure_collection()
            base_filter = Filter(
                must=[
                    FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                    FieldCondition(key="npc_id", match=MatchValue(value=npc_id)),
                ]
            )

            # 第一路：强制召回 user_fact 类型（用户客观信息，每次都应在上下文里）
            fact_filter = Filter(
                must=[
                    FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                    FieldCondition(key="npc_id", match=MatchValue(value=npc_id)),
                    FieldCondition(key="memory_type", match=MatchValue(value="user_fact")),
                ]
            )
            vector = await self._embed(query)
            fact_results = await self._get_qdrant().search(
                collection_name=COLLECTION_NAME,
                query_vector=vector,
                query_filter=fact_filter,
                limit=3,
                score_threshold=0.5,
            )

            # 第二路：相似度检索 preference / key_moment
            other_filter = Filter(
                must=[
                    FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                    FieldCondition(key="npc_id", match=MatchValue(value=npc_id)),
                ],
                must_not=[
                    FieldCondition(key="memory_type", match=MatchValue(value="user_fact")),
                ],
            )
            other_results = await self._get_qdrant().search(
                collection_name=COLLECTION_NAME,
                query_vector=vector,
                query_filter=other_filter,
                limit=2,
                score_threshold=0.68,
            )

            seen = set()
            memories = []
            for r in [*fact_results, *other_results]:
                content = r.payload["content"]
                if content not in seen:
                    seen.add(content)
                    memories.append(content)
            return memories
        except Exception as e:
            logger.warning("retrieve_memories failed: %s", e)
            return []

    # ─────────────────────────────────────────────
    # 读取历史摘要（存在 Friendship 上）
    # ─────────────────────────────────────────────

    async def load_summary(
        self,
        user_id: uuid.UUID,
        npc_id: uuid.UUID,
        db: AsyncSession,
    ) -> Optional[str]:
        from app.models.friendship import Friendship

        result = await db.execute(
            select(Friendship).where(
                Friendship.user_id == user_id,
                Friendship.npc_id == npc_id,
            )
        )
        fs = result.scalar_one_or_none()
        return fs.history_summary if fs else None

    # ─────────────────────────────────────────────
    # 后台任务：压缩 + 提取记忆
    # ─────────────────────────────────────────────

    async def compress_if_needed(
        self,
        thread_id: str,
        user_id: uuid.UUID,
        npc_id: uuid.UUID,
        db: AsyncSession,
    ):
        try:
            await self._do_compress(thread_id, user_id, npc_id, db)
        except Exception as e:
            logger.warning("compress_if_needed failed (non-critical): %s", e)

    async def _do_compress(
        self,
        thread_id: str,
        user_id: uuid.UUID,
        npc_id: uuid.UUID,
        db: AsyncSession,
    ):
        from app.models.message import Message
        from app.models.friendship import Friendship

        # 1. 取所有文本消息，按时间升序
        result = await db.execute(
            select(Message)
            .where(
                Message.thread_id == thread_id,
                Message.content_type == "text",
            )
            .order_by(Message.created_at)
        )
        all_msgs = result.scalars().all()

        if len(all_msgs) <= WINDOW_SIZE:
            return

        outside_window = list(all_msgs[:-WINDOW_SIZE])

        # 2. 读取 Friendship 上的摘要进度
        fs_result = await db.execute(
            select(Friendship).where(
                Friendship.user_id == user_id,
                Friendship.npc_id == npc_id,
            )
        )
        fs = fs_result.scalar_one_or_none()
        if not fs:
            return

        covers_through_at: Optional[datetime] = fs.summary_covers_through_at

        # 3. 找出还未被摘要覆盖的消息
        if covers_through_at:
            new_to_compress = [m for m in outside_window if m.created_at > covers_through_at]
        else:
            new_to_compress = list(outside_window)

        if not new_to_compress:
            return

        logger.info(
            "Compressing %d messages (user=%s npc=%s)", len(new_to_compress), user_id, npc_id
        )

        # 4. 生成新的累积摘要
        new_summary = await self._generate_summary(fs.history_summary, new_to_compress)

        # 5. 批量提取记忆写入 Qdrant
        await self._extract_and_save_batch(new_to_compress, str(user_id), str(npc_id))

        # 6. 更新 Friendship
        fs.history_summary = new_summary
        fs.summary_covers_through_at = new_to_compress[-1].created_at
        await db.commit()

        logger.info("Summary updated (user=%s npc=%s)", user_id, npc_id)

    async def _generate_summary(self, existing: Optional[str], messages: list) -> str:
        lines = []
        for m in messages:
            if m.sender_type == "user":
                lines.append(f'用户说："{m.content}"')
            else:
                lines.append(f"NPC回应：{m.content}")

        existing_section = (
            f"已有历史摘要（与新内容合并）：\n{existing}\n\n" if existing else ""
        )
        prompt = _SUMMARY_PROMPT.format(
            existing_section=existing_section,
            history_text="\n".join(lines),
        )
        resp = await self._get_openai().chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=600,
        )
        return resp.choices[0].message.content.strip()

    async def _extract_and_save_batch(self, messages: list, user_id: str, npc_id: str):
        user_msgs = [m for m in messages if m.sender_type == "user" and m.content]
        if not user_msgs:
            return

        combined = "\n".join(f"- {m.content}" for m in user_msgs)
        prompt = _EXTRACT_PROMPT.format(user_messages=combined)

        try:
            resp = await self._get_openai().chat.completions.create(
                model=settings.llm_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=600,
            )
            memories: list[dict] = json.loads(resp.choices[0].message.content.strip())

            await self._ensure_collection()
            for m in memories:
                content = m.get("content", "").strip()
                if not content:
                    continue
                vector = await self._embed(content)

                # 去重：相似度 > 0.92 的记忆已存在则跳过
                dupes = await self._get_qdrant().search(
                    collection_name=COLLECTION_NAME,
                    query_vector=vector,
                    query_filter=Filter(
                        must=[
                            FieldCondition(key="user_id", match=MatchValue(value=user_id)),
                            FieldCondition(key="npc_id", match=MatchValue(value=npc_id)),
                        ]
                    ),
                    limit=1,
                    score_threshold=0.92,
                )
                if dupes:
                    logger.debug("Skip duplicate memory: %s", content[:50])
                    continue

                await self._get_qdrant().upsert(
                    collection_name=COLLECTION_NAME,
                    points=[PointStruct(
                        id=str(uuid.uuid4()),
                        vector=vector,
                        payload={
                            "user_id": user_id,
                            "npc_id": npc_id,
                            "content": content,
                            "memory_type": m.get("type", "general"),
                            "created_at": datetime.now(timezone.utc).isoformat(),
                        },
                    )],
                )
                logger.debug("Saved memory [%s]: %s", m.get("type"), content[:50])
        except Exception as e:
            logger.warning("_extract_and_save_batch failed: %s", e)


# 模块级单例
npc_memory = NPCMemoryManager()
