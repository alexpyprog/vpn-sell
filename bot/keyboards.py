from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

delivery_option = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text='Доставка курьером'),
     KeyboardButton(text='Самовывоз')],
], one_time_keyboard=True, resize_keyboard=True,
    input_field_placeholder='Выберите, как получить заказ:')

menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Как подключить', callback_data='install_instruction'),
     InlineKeyboardButton(text='Проверить срок подключения', callback_data='check_vpn')],
    [InlineKeyboardButton(text='Купить', callback_data='buy')],
])

get_file = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Скачать файл', callback_data='get_file')],
])

app_links = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Установить WireGuard для IOS',
                          url='https://apps.apple.com/us/app/wireguard/id1441195209')],
    [InlineKeyboardButton(text='Установить WireGuard для Android',
                          url='https://play.google.com/store/apps/details?id=com.wireguard.android')],
    [InlineKeyboardButton(text='Назад', callback_data='back')]
])

check_menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Купить', callback_data='buy')],
    [InlineKeyboardButton(text='Назад', callback_data='back')]
])

pay_options = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Оплатить 200 рублей', callback_data='pay_200')],
    [InlineKeyboardButton(text='Оплатить 500 рублей', callback_data='pay_500')],
    [InlineKeyboardButton(text='Оплатить 900 рублей', callback_data='pay_900')],
    [InlineKeyboardButton(text='Назад', callback_data='back')]
])


def options(summ, days):
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='Оплата картой - Юkassa', callback_data=f'ykassa_pay_{summ}_{days}')],
        [InlineKeyboardButton(text='Назад', callback_data='back')]
    ])
    return markup


back_to_menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back')]
])
