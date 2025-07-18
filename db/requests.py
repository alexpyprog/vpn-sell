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
            if not existing_user.is_trial:
                existing_user.subscribe_days_left = subscribe_days_left
                existing_user.is_trial = True
                await session.commit()

        else:
            new_user = User(
                uid=uid,
                username=username,
                subscribe_days_left=subscribe_days_left,
                is_active=True
            )
            session.add(new_user)
            await session.commit()


async def increase_subscription(uid, days):
    async with async_session() as session:
        await session.execute(
            update(User).where(User.uid == uid).values(
                subscribe_days_left=User.subscribe_days_left + days,
                is_trial=False,
                is_active=True
            ))
        await session.commit()


async def decrease_subscription() -> None:
    async with async_session() as session:
        stmt = select(User).where(User.subscribe_days_left > 0)
        result = await session.execute(stmt)
        users = result.scalars().all()

        for user in users:
            user.subscribe_days_left -= 1
            user.is_trial = False

        await session.commit()


async def get_subscription_days_left(uid):
    async with async_session() as session:
        result = await session.execute(select(User).filter(User.uid == uid))
        user = result.scalar_one_or_none()
        if user:
            return user.subscribe_days_left
        return None


async def get_all_subscriptions():
    async with async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
        return [[user.uid, user.subscribe_days_left, user.is_trial, user.is_active] for user in users]


async def change_activeness(uid, is_active):
    async with async_session() as session:
        await session.execute(
            update(User).where(User.uid == uid).values(is_active=is_active))
        await session.commit()

