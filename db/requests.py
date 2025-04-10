from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select, func, delete

from db.models import async_session, User


async def create_user(uid, username):
    async with async_session() as session:
        result = await session.execute(select(User).filter(User.uid == uid))
        existing_user = result.scalar_one_or_none()

        if existing_user:
            existing_user.username = username
            await session.commit()
        else:
            new_user = User(
                uid=uid,
                username=username
            )
            session.add(new_user)
            await session.commit()