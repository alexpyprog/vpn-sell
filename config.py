import os

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Загрузка переменных окружения
if os.path.exists(os.path.join(BASE_DIR, '.env.local')):
    load_dotenv(os.path.join(BASE_DIR, '.env.local'))
else:
    load_dotenv(os.path.join(BASE_DIR, '.env'))


class Config:
    OWNER_ID = os.getenv('OWNER_ID')
    GROUP_ID = os.getenv('GROUP_ID')
    BOT_TOKEN = os.getenv('BOT_TOKEN')