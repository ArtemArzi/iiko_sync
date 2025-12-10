"""
Конфигурация приложения iiko_sync

Кроссплатформенная поддержка: Windows, macOS, Linux
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Определяем базовую директорию (где лежит этот файл)
BASE_DIR = Path(__file__).resolve().parent

# Загружаем .env из директории проекта
load_dotenv(BASE_DIR / ".env")

# iiko Server
IIKO_BASE_URL = os.getenv("IIKO_BASE_URL")
IIKO_LOGIN = os.getenv("IIKO_LOGIN")
IIKO_PASSWORD = os.getenv("IIKO_PASSWORD")

# Google Sheets
GOOGLE_SHEETS_ID = os.getenv("GOOGLE_SHEETS_ID")

# Путь к credentials.json (относительно директории проекта)
_creds_file = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
GOOGLE_CREDENTIALS_FILE = str(BASE_DIR / _creds_file) if not os.path.isabs(_creds_file) else _creds_file

# Названия листов
SHEET_CURRENT_MENU = "Актуальное меню"
SHEET_NEW_ITEMS = "Новые позиции"

# Размер батча для записи в Google Sheets
SHEETS_BATCH_SIZE = 1000


def validate_config():
    """Проверка конфигурации перед запуском"""
    errors = []
    
    if not IIKO_BASE_URL:
        errors.append("IIKO_BASE_URL не задан в .env")
    if not IIKO_LOGIN:
        errors.append("IIKO_LOGIN не задан в .env")
    if not IIKO_PASSWORD:
        errors.append("IIKO_PASSWORD не задан в .env")
    if not GOOGLE_SHEETS_ID:
        errors.append("GOOGLE_SHEETS_ID не задан в .env")
    if not os.path.exists(GOOGLE_CREDENTIALS_FILE):
        errors.append(f"Файл credentials не найден: {GOOGLE_CREDENTIALS_FILE}")
    
    return errors
