import gspread
from oauth2client.service_account import ServiceAccountCredentials

from config import Config

SHEET_ID = Config.SHEET_ID
SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

creds_info = Config.GOOGLE_CREDENTIALS_JSON
creds = ServiceAccountCredentials.from_json_keyfile_name(Config.GOOGLE_CREDENTIALS_JSON, SCOPES)
client = gspread.authorize(creds)


async def send_user_info(info: list):
    print('Called send_info')
    sheet = client.open_by_key(SHEET_ID).sheet1
    all_rows = sheet.get_all_values()
    tg_id = str(info[1])  # Telegram ID находится во втором столбце (B)

    for i, row in enumerate(all_rows, start=1):
        if len(row) > 1 and str(row[1]) == tg_id:
            # Заменить всю строку (обновление по диапазону, с A до E)
            response = sheet.update(values=[info], range_name=f"A{i}:E{i}")

            print(response)
            return
        else:
            pass
    # Если не нашли — добавляем новую
    response = sheet.append_row(info)
    print(response)


async def change_user_info(info: dict):
    sheet = client.open_by_key(SHEET_ID).worksheet('Лист1')
    tg_id = str(info["tg_id"])  # преобразуем в строку на всякий случай
    all_rows = sheet.get_all_values()

    for i, row in enumerate(all_rows, start=1):  # строки в Google Sheets начинаются с 1
        if len(row) > 1 and row[1] == tg_id:  # проверяем, что второй столбец совпадает с telegram-id
            sheet.update_cell(i, 5, "не оплачен")  # столбец E — это 5-й
            break
