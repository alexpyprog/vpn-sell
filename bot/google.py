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


async def send_user_info(info: dict):
    sheet = client.open_by_key(SHEET_ID).worksheet('Лист1')
    row = []
    sheet.append_row(row)