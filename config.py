import os

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Загрузка переменных окружения
if os.path.exists(os.path.join(BASE_DIR, '.env.local')):
    load_dotenv(os.path.join(BASE_DIR, '.env.local'))
else:
    load_dotenv(os.path.join(BASE_DIR, '.env'))


class Config:
    LOG_ROTATE_DAYS = 1
    OWNER_ID = os.getenv('OWNER_ID')
    GROUP_ID = os.getenv('GROUP_ID')
    BOT_TOKEN = os.getenv('BOT_TOKEN')
    SHEET_ID = os.getenv('SHEET_ID')
    GOOGLE_CREDENTIALS_JSON = os.getenv('GOOGLE_CREDENTIALS')
    PROVIDER_TOKEN = os.getenv('PROVIDER_TOKEN')
    DB_URL = f"sqlite+aiosqlite:///{BASE_DIR}/db/{os.getenv('DB_NAME')}"