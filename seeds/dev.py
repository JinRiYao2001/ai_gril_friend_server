"""Development seed data. Run with: python -m seeds.dev"""

import asyncio
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.config import settings
from app.models.user import User
from app.models.npc import NPC
from app.core.security import hash_password
from app.core.storage import upload_file

MADALYN_AVATAR = Path(__file__).parent.parent / "npc" / "madalyn" / "static" / "Madalyn.png"


async def seed():
    engine = create_async_engine(settings.database_url)
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async with Session() as db:
        user1 = User(
            email="test@example.com",
            password_hash=hash_password("password123"),
            nickname="TestUser",
            bio="Test user for development",
        )
        user2 = User(
            email="test2@example.com",
            password_hash=hash_password("password123"),
            nickname="TestUser2",
            bio="Second test user",
        )
        db.add(user1)
        db.add(user2)
        await db.flush()

        avatar_key = None
        if MADALYN_AVATAR.exists():
            avatar_key = await upload_file(
                key="avatars/npcs/madalyn.png",
                data=MADALYN_AVATAR.read_bytes(),
                content_type="image/png",
            )
            print(f"  Avatar uploaded: {avatar_key}")
        else:
            print(f"  Warning: avatar not found at {MADALYN_AVATAR}")

        npc = NPC(
            name="Madalyn",
            bio="Madalyn was the Mother Superior at Saint Dame Church until the convent was disbanded. She now takes residence in Cape Vedra as she looks for answers after her brother was accidentally killed. Growing up in the shadow of her brother, she grew up envious of him as, according to her religion, only men have the capacity to keep the sect alive through blood lineage.",
            avatar_key=avatar_key,
            is_active=True,
            is_published=True,
        )
        db.add(npc)
        await db.commit()

        print("Seed complete.")
        print(f"  User 1: test@example.com / password123  (id: {user1.id})")
        print(f"  User 2: test2@example.com / password123  (id: {user2.id})")
        print(f"  NPC:    Madalyn  (id: {npc.id})")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
