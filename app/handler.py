import asyncio
import re
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery, FSInputFile
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger

from config import Config
from app import keyboards as kb

dp = Dispatcher()
bot = Bot(token=Config.BOT_TOKEN)

scheduler = AsyncIOScheduler()
user_timers = {}
users = {}


async def schedule_clear_state(user_id: int, state: FSMContext):
    """Очищает состояние через 15 минут бездействия."""
    if user_id in user_timers:
        task = user_timers[user_id]
        if not task.done():
            task.cancel()

    async def timer():
        try:
            await asyncio.sleep(900)  # 15 минут
            await state.clear()
            users.pop(user_id, None)  # Удаляем пользователя из словаря
            user_timers.pop(user_id, None)  # Удаляем задачу из таймеров
        except asyncio.CancelledError:
            pass  # Таймер отменён, игнорируем ошибку
        except Exception as e:
            print(f"Ошибка в таймере для {user_id}: {e}")

    user_timers[user_id] = asyncio.create_task(timer())


@dp.message(CommandStart())
async def start(message: Message):
    uid = message.from_user.id
    await message.answer_photo(FSInputFile(path=r'static/Log.png'),
                               caption='Почему стоит выбрать VPN25?\n1. Мы шифруем весь трафик клиентов.\n2. Мы не '
                                       'сохраняем ваши конфиденциальные данные, в отличие от бесплатных '
                                       'VPN-сервисов.\n3. Отличная скорость и нет ограничений по трафику.')
    await message.answer('Чтобы вы смогли оценить наш VPN, даем вам бесплатный доступ на 1 день!',
                         reply_markup=kb.get_file)


@dp.callback_query()
async def callback_handler(callback: CallbackQuery):
    await callback.answer()
    uid = callback.from_user.id
    data = callback.data
    message = callback.message
    if data == 'get_file':
        await message.answer_document(FSInputFile(r'static/Primer.conf', filename=f'{uid}.conf'))
        await message.answer('Как пользоваться VPN находятся в разделе "Как подключить" \nПроверка VPN находится в '
                             'разделе "Проверить включен ли VPN" \nПокупка - VPN "Купить"',
                             reply_markup=kb.menu)
    elif data == 'install_instruction':
        await message.answer('Скачиваем файл настроек .conf (это пример названия файла, который появляется, '
                             'когда нужно сделать настройки, его название может меняться для каждого человаека) '
                             '\nУстанавливаем приложение WireGuard для iOS или Android \nЭто бесплатное приложение, '
                             'через которое будет работать VPN', reply_markup=kb.app_links)
        await message.answer('')


async def main():
    await dp.start_polling(bot)
