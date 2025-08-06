import asyncio
import json
import os
import re
from datetime import datetime, timedelta, time

from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery, FSInputFile, PreCheckoutQuery, LabeledPrice
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger

from bot.google_api import send_user_info, change_user_info
from config import Config, BASE_DIR
from bot import keyboards as kb
from db import requests as rq
from db.models import init_db
import bot.vpn_api as vpn
from bot.file_logger import CustomLogger

dp = Dispatcher()
bot = Bot(token=Config.BOT_TOKEN)

scheduler = AsyncIOScheduler()
user_timers = {}
users = {}
user = {}
msg_ids = {}
logger = CustomLogger(source="bot_log")


class Reg(StatesGroup):
    phone_number = State()
    email = State()
    username = State()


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
            logger.error(f"Ошибка в таймере для {user_id}: {e}")

    user_timers[user_id] = asyncio.create_task(timer())


@dp.message(CommandStart())
async def start(message: Message):
    # ---------------------------Стартовое сообщение------------------------------
    await message.answer_photo(FSInputFile(path=r'static/Log.png'),
                               caption='Почему стоит выбрать VPN Байкал?\n1. Мы шифруем весь трафик клиентов.\n'
                                       '2. Мы не сохраняем ваши конфиденциальные данные, в отличие от бесплатных '
                                       'VPN-сервисов.\n3. Отличная скорость и нет ограничений по трафику.')
    # --------------------------Создание нового пользователя-------------------------
    uid = message.from_user.id
    username = message.from_user.username if message.from_user.username else message.from_user.full_name
    await vpn.create_vpn_user(uid)
    cid = await vpn.get_client_id(str(uid))
    conf_path = await vpn.download_config(str(uid), cid)
    db_user = await rq.get_subscription_days_left(uid)
    if db_user is None:
        date = datetime.now().strftime('%Y-%m-%d')
        time_now = datetime.now().time()
        noon = time(12, 0)
        if time_now < noon:
            await rq.create_or_update_user(uid, username, subscribe_days_left=2)
        else:
            await rq.create_or_update_user(uid, username)
        end_date = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        name = message.from_user.username if message.from_user.username else message.from_user.full_name
        info = [uid, name, 'Пробный', date, end_date, "Не оплачен"]
        await send_user_info(info)
    # ------------------------------Отправка конфига-------------------------------
    await message.answer_document(document=FSInputFile(path=conf_path),
                                  caption='''Чтобы вы смогли оценить наш VPN, даем вам бесплатный доступ на 1 день!🥳

Файл конфигурации для работы пробного периода VPN, уже активен!
У вас есть день на его использование - подключайте прямо сейчас и погнали🚀🚀🚀

Как только вы оплатите продление по тарифу, работа этой конфигурации будет продолжена на период оплаты. 

Ещё раз скачивать и устанавливать файл не потребуется 😉''',
                                  reply_markup=kb.menu)


@dp.callback_query()
async def callback_handler(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    uid = callback.from_user.id
    data = callback.data
    message = callback.message
    if data == 'get_file':
        await message.answer_document(FSInputFile(r'static/Primer.conf', filename=f'{uid}.conf'))
    elif data == 'install_instruction':
        if uid not in msg_ids:
            msg_ids[uid] = []
        try:
            await message.edit_caption(
                caption=f'Скачиваем файл {uid}.conf'
                        '\nУстанавливаем приложение WireGuard для iOS или Android \nЭто бесплатное приложение, '
                        'через которое будет работать VPN', reply_markup=kb.app_links)
        except TelegramBadRequest:
            await message.edit_text(
                f'Скачиваем файл {uid}.conf'
                '\nУстанавливаем приложение WireGuard для iOS или Android \nЭто бесплатное приложение, '
                'через которое будет работать VPN', reply_markup=kb.app_links)
        msg2 = await message.answer_video(FSInputFile(path=os.path.join(BASE_DIR, 'static', 'instruction.mp4')),
                                          caption='''1. Открыть WireGuard.
2. Нажать "Добавить туннель" через файл настроек.
3. Выбрать файл.
4. Разрешить добавление конфигураций.
5. Готово
6. Закрепить ярлык WireGuard в панели быстрого доступа.''',
                                          reply_markup=kb.back_to_menu)
        msg_ids[uid].append(message.message_id)
        msg_ids[uid].append(msg2.message_id)
    elif data == 'check_vpn':
        days = await rq.get_subscription_days_left(uid)
        text = f'Срок действия вашей подписки: {days} дней'
        if days is None:
            try:
                await message.edit_caption(caption='У вас нет активных подписок. Чтобы приобрести подписку, '
                                                   'нажмите кнопку внизу',
                                           reply_markup=kb.check_menu)
            except TelegramBadRequest:
                await message.edit_text('У вас нет активных подписок. Чтобы приобрести подписку, '
                                        'нажмите кнопку внизу',
                                        reply_markup=kb.check_menu)
            return
        elif days == 0:
            try:
                await message.edit_caption('Срок действия вашей подписки истёк, рекомендуем её продлить.',
                                           reply_markup=kb.check_menu)
            except TelegramBadRequest:
                await message.edit_text('Срок действия вашей подписки истёк, рекомендуем её продлить.',
                                        reply_markup=kb.check_menu)
        elif days < 3:
            text += ('\nСрок действия подписки меньще 3-х дней, рекомендуется продлить подписку во избежание '
                     'отключения работы VPN')
            try:
                await message.edit_caption(caption=text, reply_markup=kb.check_menu)
            except TelegramBadRequest:
                await message.edit_text(text, reply_markup=kb.check_menu)
        else:
            try:
                await message.edit_caption(caption=text, reply_markup=kb.check_menu)
            except TelegramBadRequest:
                await message.edit_text(text, reply_markup=kb.check_menu)
    elif data == 'buy':
        try:
            await message.edit_caption(caption='Перед тем, как перейти к оплате, вам необходимо зарегистрироваться. '
                                               'Для начала, введите номер телефона по форме +79990000000:')
        except TelegramBadRequest:
            await message.edit_text('Перед тем, как перейти к оплате, вам необходимо зарегистрироваться. '
                                    'Для начала, введите номер телефона по форме +79990000000:')
        await state.set_state(Reg.phone_number)
        await schedule_clear_state(uid, state)
    elif data == 'back':
        if uid not in msg_ids:
            msg_ids[uid] = []
        try:  # Удаление лишних сообщений
            await bot.delete_messages(message.chat.id, msg_ids[uid])
        except Exception as e:
            logger.error(f"Ошибка при удалении сообщений: {e}")
        try:
            await message.edit_text(
                'Как пользоваться VPN Байкал:',
                reply_markup=kb.menu)
        except TelegramBadRequest:
            await message.answer(
                'Как пользоваться VPN Байкал:',
                reply_markup=kb.menu)
    elif data.startswith('pay_'):
        summ = int(data.split('_')[1])
        if summ == 100:
            days = 30
        elif summ == 300:
            days = 90
        else:
            days = 180
        await message.edit_text(f'Вы выбрали оплату {summ} рублей.',
                                reply_markup=kb.options(summ, days))
    elif data.startswith('ykassa_pay_'):
        await message.delete()
        summ = int(data.split('_')[2])
        days = int(data.split('_')[3])
        name, price = 'Оплата VPN', summ * 100
        pr = [LabeledPrice(label=name, amount=int(price))]
        description = f'Оплата VPN-сервиса на {days} дней на сумму {summ} рублей'
        time_data = datetime.now().strftime('%Y-%m-%d %H-%M-%S')
        pld = f'{callback.from_user.id}_{time_data}'
        provider_data = {
            'receipt': {
                'customer': {
                    'full_name': callback.from_user.full_name,
                    'phone': user[uid]['phone'],
                    'email': user[uid]['email']
                },
                'items': [
                    {
                        'description': description,
                        'quantity': 1,
                        'amount': {
                            'value': price / 100,
                            'currency': 'RUB'
                        },
                        "vat_code": 1,
                        "payment_mode": "full_payment",
                        "payment_subject": "commodity"
                    }
                ],
                "tax_system_code": 1
            }
        }
        invoice = await \
            callback.message.answer_invoice(title=name,
                                            description=description,
                                            payload=pld,
                                            provider_token=Config.PROVIDER_TOKEN,
                                            currency='RUB',
                                            prices=pr,
                                            provider_data=json.dumps(provider_data),
                                            )
        msg_ids[uid] = []
        msg_ids[uid].append(invoice.message_id)
        back_msg = await message.answer('Вернуться в главное меню:',
                                        reply_markup=kb.back_to_menu)
        msg_ids[uid].append(back_msg.message_id)


@dp.message(Reg.phone_number)
async def phone_number_handler(message: Message, state: FSMContext):
    phone_num = message.text
    phone_pattern = re.compile(r"^\+7\d{10}$")
    if not phone_pattern.match(phone_num):
        await message.answer("❌ Некорректный номер телефона. Попробуйте ещё раз.")
        return
    user[message.from_user.id] = {
        'phone': phone_num,
        'email': None
    }
    await message.answer('Теперь введите ваш email:')
    await state.set_state(Reg.email)
    await schedule_clear_state(message.from_user.id, state)


@dp.message(Reg.email)
async def email_handler(message: Message, state: FSMContext):
    email = message.text
    await state.clear()
    email_pattern = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

    if not email_pattern.match(email):
        await message.answer("❌ Некорректный email. Попробуйте ещё раз.")
        return
    user[message.from_user.id]['email'] = email
    await message.answer('Спасибо! Теперь мы можем перейти к оплате\n'
                         '''Способы оплаты:
✅ Оплата картой через Юkassа

Выбор подписки:
    🔹 1 месяц — 100 рублей
    🔹 3 месяца — 300 рублей
    🔹 6 месяцев — 600 рублей''',
                         reply_markup=kb.pay_options)


@dp.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    uid = message.from_user.id
    await vpn.enable(uid)
    payment_info = message.successful_payment
    try:  # Удаление лишних сообщений
        for msg_id in msg_ids[uid]:
            await bot.delete_message(message.chat.id, msg_id)
    except Exception as e:
        logger.error(f"Ошибка при удалении сообщений: {e}")
    await message.answer(f"Спасибо за покупку! Ваш платеж на сумму "
                         f"{payment_info.total_amount / 100} {payment_info.currency} "
                         f"был успешно обработан.")
    summ = payment_info.total_amount / 100
    if summ == 100:
        days = 30
    elif summ == 300:
        days = 90
    else:
        days = 180
    time_now = datetime.now().time()
    noon = datetime.now().time().replace(hour=12, minute=0, second=0, microsecond=0)
    if time_now < noon:
        await rq.increase_subscription(message.from_user.id, days+1)
    else:
        await rq.increase_subscription(message.from_user.id, days)
    cid = await vpn.get_client_id(str(uid))
    conf_path = await vpn.download_config(str(uid), cid)
    await message.answer_document(document=FSInputFile(path=conf_path))
    await message.answer(f'Ваша подписка продлена на {days} дней.')
    await message.answer('Главное меню:\n'
                         'Как пользоваться VPN Байкал:',
                         reply_markup=kb.menu)
    date = datetime.now().strftime('%Y-%m-%d')
    end_date = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')
    name = message.from_user.username if message.from_user.username else message.from_user.full_name
    info = [uid, name, 'Постоянный', date, end_date, "Оплачен"]
    await send_user_info(info)
    await bot.send_message(Config.GROUP_ID, f'Пользователь с id {uid} '
                                            f'оплатил подписку на {days} дней')


async def check_all_users_subscription():
    # for client in await vpn.__get_clients():
    #     await rq.change_activeness(int(client['name']), client['enabled'])
    # ------------------------Получение листа таблицы--------------------------------
    import gspread
    from oauth2client.service_account import ServiceAccountCredentials
    subscription_list = await rq.get_all_subscriptions()
    SCOPES = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name(Config.GOOGLE_CREDENTIALS_JSON, SCOPES)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(Config.SHEET_ID).worksheet('Лист1')
    all_rows = sheet.get_all_values()
    # -------------------------------------------------------------------------------
    for user_ in subscription_list:
        uid = int(user_[0])
        days_left = user_[1]
        is_trial = user_[2]
        is_active = user_[3]
        if is_active:
            if days_left == 0:
                try:
                    result = await vpn.disable(uid)
                    await rq.change_activeness(uid, is_active=False)
                    logger.info(f'Ответ на отключение пользователя с id {uid}: {result}')
                    logger.info(f'Пользователь с id {uid} отключён')
                except Exception as e:
                    logger.error(f'Не удалось отключить пользователя с uid {uid}: {e}')

                await change_user_info(sheet, all_rows, {"tg_id": uid})

                try:
                    await bot.send_message(Config.GROUP_ID, f'У пользователя с id {uid} '
                                                            'срок действия подписки закончился, оплата не внесена')
                except Exception as e:
                    logger.error(f"Ошибка при отправке сообщения: {e}")
                await asyncio.sleep(1)
                try:
                    await bot.send_message(uid, 'Здравствуйте!\n\n'
                                                'Срок действия вашей подписки истёк, рекомендуем её продлить.',
                                           reply_markup=kb.pay_options)
                    await last_notification(uid)
                except Exception as e:
                    logger.error(f"Ошибка при отправке сообщения: {e}")
            elif is_trial and days_left == 1:
                try:
                    await bot.send_message(uid, f'Здравствуйте!\n\n'
                                                'Срок действия вашей пробной подписки скоро истечёт. '
                                                'Рекомендуем оплатить подписку:',
                                           reply_markup=kb.pay_options)
                except Exception as e:
                    logger.error(f"Ошибка при отправке сообщения: {e}")
            elif days_left < 3:
                try:
                    await bot.send_message(Config.GROUP_ID, f'У пользователя с id {uid} '
                                                            'срок действия подписки меньше 3-х дней, оплата не внесена')
                except Exception as e:
                    logger.error(f"Ошибка при отправке сообщения: {e}")
                await asyncio.sleep(1)
                try:
                    await bot.send_message(uid, f'Здравствуйте!\n\n'
                                                'Срок действия вашей подписки меньше 3-х дней, '
                                                'рекомендуем её продлить.',
                                           reply_markup=kb.pay_options)
                except Exception as e:
                    logger.error(f"Ошибка при отправке сообщения: {e}")
            await asyncio.sleep(1)


async def last_notification(uid):
    user_ = await bot.get_chat(uid)
    name = user_.full_name
    text = f'''Здравствуйте, {name}!

Срок действия вашей подписки закончился, для возобновления пользованием VPN, рекомендуем её подключить'''
    scheduler.add_job(bot.send_message, DateTrigger(datetime.now() + timedelta(days=3)),
                      args=[uid, text, None, None, None, None, None,
                            None, None, None, None, None, kb.pay_options])


def subscription_check():
    scheduler.remove_all_jobs()
    trigger = CronTrigger(hour=13, minute=10)  # каждый день в 12:00
    trigger_for_decrease = CronTrigger(hour=12, minute=40)
    scheduler.add_job(rq.decrease_subscription, trigger_for_decrease)
    scheduler.add_job(check_all_users_subscription, trigger)
    scheduler.start()


@dp.message()
async def handle_message(message: Message):  # Удаление непредвиденных сообщений, отправленных пользователем
    await message.delete()


async def main():
    await init_db()
    subscription_check()
    await dp.start_polling(bot)
