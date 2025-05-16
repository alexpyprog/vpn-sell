from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select, func, delete, update

from db.models import async_session, User


async def create_or_update_user(uid, username, subscribe_days_left=1):
    async with async_session() as session:
        result = await session.execute(select(User).filter(User.uid == uid))
        existing_user = result.scalar_one_or_none()

        if existing_user:
            if not existing_user.used_trying_period:
                existing_user.subscribe_days_left = subscribe_days_left
                existing_user.is_trial = True
                await session.commit()

        else:
            new_user = User(
                uid=uid,
                username=username,
                subscribe_days_left=subscribe_days_left,
            )
            session.add(new_user)
            await session.commit()


async def increase_subscription(uid, days):
    async with async_session() as session:
        await session.execute(
            update(User).where(User.uid == uid).values(
                subscribe_days_left=User.subscribe_days_left + days, is_trial=False))
        await session.commit()


async def decrease_subscription():
    async with async_session() as session:
        await session.execute(
            update(User)
            .where(User.subscribe_days_left > 0)
            .values(subscribe_days_left=User.subscribe_days_left - 1)
        )
        await session.commit()


async def get_subcription_days_left(uid):
    async with async_session() as session:
        result = await session.execute(select(User).filter(User.uid == uid))
        user = result.scalar_one_or_none()
        if user.is_trial:
            return 0, user.subscribe_days_left
        if user:
            return user.subscribe_days_left
        else:
            return None


async def get_all_subscriptions():
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
        return [[user.uid, user.subscribe_days_left, user.is_trial] for user in users]
