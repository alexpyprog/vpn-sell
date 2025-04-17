import asyncio
import re
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery, FSInputFile, PreCheckoutQuery, LabeledPrice
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger

from config import Config
from bot import keyboards as kb
from db import requests as rq
from db.models import init_db

dp = Dispatcher()
bot = Bot(token=Config.BOT_TOKEN)

scheduler = AsyncIOScheduler()
user_timers = {}
users = {}


@dp.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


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
    await message.answer_photo(FSInputFile(path=r'static/Log.png'),
                               caption='Почему стоит выбрать VPN25?\n1. Мы шифруем весь трафик клиентов.\n2. Мы не '
                                       'сохраняем ваши конфиденциальные данные, в отличие от бесплатных '
                                       'VPN-сервисов.\n3. Отличная скорость и нет ограничений по трафику.')
    await message.answer('Чтобы вы смогли оценить наш VPN, даем вам бесплатный доступ на 1 день!',
                         reply_markup=kb.get_file)
    await asyncio.sleep(5)
    await message.answer('Как пользоваться VPN находятся в разделе "Как подключить" \nПроверка VPN находится в '
                         'разделе "Проверить включен ли VPN" \nПокупка VPN - "Купить"',
                         reply_markup=kb.menu)


@dp.callback_query()
async def callback_handler(callback: CallbackQuery):
    await callback.answer()
    uid = callback.from_user.id
    data = callback.data
    message = callback.message
    if data == 'get_file':
        username = message.from_user.username if message.from_user.username else message.from_user.full_name
        await rq.create_or_update_user(uid, username)
        await message.answer_document(FSInputFile(r'static/Primer.conf', filename=f'{uid}.conf'))
    elif data == 'install_instruction':
        await message.edit_text('Скачиваем файл настроек .conf (это пример названия файла, который появляется, '
                                'когда нужно сделать настройки, его название может меняться для каждого человаека) '
                                '\nУстанавливаем приложение WireGuard для iOS или Android \nЭто бесплатное приложение, '
                                'через которое будет работать VPN', reply_markup=kb.app_links)
    elif data == 'check_vpn':
        days = await rq.get_subcription_days_left(uid)
        text = f'Срок действия вашей подписки: {days} дней'
        if days < 3:
            text += ('\nСрок действия подписки меньще 3-х дней, рекомендуется продлить подписку во избежание '
                     'отключения работы VPN')
        await message.edit_text(text, reply_markup=kb.check_menu)
    elif data == 'buy':
        await message.edit_text('''Способы оплаты:
    ✅ Оплата картой через Юkassа 
    ✅ СБП

Выбор подписки:
    🔹 1 месяц — 200 рублей
    🔹 3 месяца — 500 рублей
    🔹 6 месяцев — 900 рублей''',
                                reply_markup=kb.pay_options)
    elif data == 'back':
        await message.edit_text('Как пользоваться VPN находятся в разделе "Как подключить" \nПроверка VPN находится в '
                                'разделе "Проверить включен ли VPN" \nПокупка - VPN "Купить"',
                                reply_markup=kb.menu)
    elif data.startswith('pay_'):
        summ = int(data.split('_')[1])
        await message.edit_text(f'Вы выбрали оплату {summ} рублей. Выберите, пожалуйста, способ оплаты:',
                                reply_markup=kb.options(summ))
    elif data.startswith('ykassa_pay_'):
        summ = int(data.split('_')[2])
        name, price = 'Оплата VPN', summ * 100
        pr = [LabeledPrice(label=name, amount=int(price))]
        description = f'Оплата VPN-сервиса на сумму {summ} рублей'
        time_data = datetime.now().strftime('%Y-%m-%d %H-%M-%S')
        pld = f'{callback.message.from_user.id}_{time_data}'
        await callback.message.answer_invoice(title=name,
                                              description=description,
                                              payload=pld,
                                              provider_token=Config.PROVIDER_TOKEN,
                                              currency='RUB',
                                              prices=pr)


async def main():
    await init_db()
    await dp.start_polling(bot)
