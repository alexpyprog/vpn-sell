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
    [InlineKeyboardButton(text='WireGuard для IOS',
                          url='https://apps.apple.com/us/app/wireguard/id1441195209')],
    [InlineKeyboardButton(text='WireGuard для Android',
                          url='https://play.google.com/store/apps/details?id=com.wireguard.android')]
])