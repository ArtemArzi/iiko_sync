"""
Клиент для работы с Google Sheets

Оптимизирован для больших объёмов данных (60k+ строк):
- Батчевая запись по SHEETS_BATCH_SIZE строк
- Прогресс-логи
"""
import gspread
from google.oauth2.service_account import Credentials
import logging
from typing import List, Dict, Set
import time

from config import (
    GOOGLE_SHEETS_ID, 
    GOOGLE_CREDENTIALS_FILE, 
    SHEET_CURRENT_MENU, 
    SHEET_NEW_ITEMS,
    SHEETS_BATCH_SIZE
)

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]


class SheetsClient:
    """Клиент для работы с Google Sheets"""
    
    def __init__(self):
        self.spreadsheet_id = GOOGLE_SHEETS_ID
        self.credentials_file = GOOGLE_CREDENTIALS_FILE
        self.client = None
        self.spreadsheet = None
        self.batch_size = SHEETS_BATCH_SIZE
    
    def connect(self):
        """Подключение к Google Sheets"""
        logger.info("Подключение к Google Sheets...")
        
        if not self.spreadsheet_id:
            raise Exception("GOOGLE_SHEETS_ID не задан в .env")
        
        try:
            credentials = Credentials.from_service_account_file(
                self.credentials_file, 
                scopes=SCOPES
            )
            self.client = gspread.authorize(credentials)
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
            logger.info(f"Подключено к таблице: {self.spreadsheet.title}")
        except FileNotFoundError:
            raise Exception(f"Файл credentials не найден: {self.credentials_file}")
        except Exception as e:
            logger.error(f"Ошибка подключения к Google Sheets: {e}")
            raise
    
    def _get_or_create_worksheet(self, title: str, headers: List[str]) -> gspread.Worksheet:
        """Получить или создать лист с заголовками"""
        try:
            worksheet = self.spreadsheet.worksheet(title)
            logger.info(f"Лист '{title}' найден")
        except gspread.WorksheetNotFound:
            # Создаём лист с запасом строк (для 60k данных)
            worksheet = self.spreadsheet.add_worksheet(
                title=title, 
                rows=70000,  # Запас для 60k строк
                cols=10
            )
            worksheet.append_row(headers)
            logger.info(f"Лист '{title}' создан")
        
        return worksheet
    
    def get_current_menu_ids(self) -> Set[str]:
        """
        Получить текущие ID из листа "Актуальное меню"
        
        Оптимизировано: получаем только первый столбец (id)
        """
        worksheet = self._get_or_create_worksheet(
            SHEET_CURRENT_MENU, 
            ["id", "name", "category", "type"]
        )
        
        logger.info("Чтение существующих ID из таблицы...")
        
        try:
            # Получаем только первый столбец (id) для экономии памяти
            id_column = worksheet.col_values(1)
            
            # Убираем заголовок и пустые значения
            ids = {str(val).strip() for val in id_column[1:] if val}
            
            logger.info(f"В таблице найдено {len(ids)} существующих позиций")
            return ids
            
        except Exception as e:
            logger.warning(f"Не удалось прочитать ID: {e}")
            return set()
    
    def update_current_menu(self, items: List[Dict]):
        """
        Обновить лист "Актуальное меню"
        
        Оптимизировано для 60k+ строк:
        - Очистка и перезапись
        - Батчевая загрузка по SHEETS_BATCH_SIZE строк
        - Прогресс каждые 10%
        """
        worksheet = self._get_or_create_worksheet(
            SHEET_CURRENT_MENU, 
            ["id", "name", "category", "type"]
        )
        
        total = len(items)
        logger.info(f"Обновление листа '{SHEET_CURRENT_MENU}': {total} строк...")
        
        # Очищаем лист
        worksheet.clear()
        
        # Заголовок
        headers = ["id", "name", "category", "type"]
        worksheet.append_row(headers)
        
        if not items:
            logger.info("Данные пусты, лист очищен")
            return
        
        # Конвертируем в строки
        rows = [[item["id"], item["name"], item["category"], item["type"]] for item in items]
        
        # Батчевая запись
        self._batch_append(worksheet, rows, "Актуальное меню")
        
        logger.info(f"Лист '{SHEET_CURRENT_MENU}' обновлён: {total} строк")
    
    def update_new_items(self, items: List[Dict]):
        """
        Обновить лист "Новые позиции"
        """
        worksheet = self._get_or_create_worksheet(
            SHEET_NEW_ITEMS, 
            ["id", "name", "category", "type"]
        )
        
        total = len(items)
        logger.info(f"Обновление листа '{SHEET_NEW_ITEMS}': {total} строк...")
        
        # Очищаем лист
        worksheet.clear()
        
        # Заголовок
        headers = ["id", "name", "category", "type"]
        worksheet.append_row(headers)
        
        if not items:
            logger.info("Новых позиций нет")
            return
        
        # Конвертируем в строки
        rows = [[item["id"], item["name"], item["category"], item["type"]] for item in items]
        
        # Батчевая запись
        self._batch_append(worksheet, rows, "Новые позиции")
        
        logger.info(f"Лист '{SHEET_NEW_ITEMS}' обновлён: {total} строк")
    
    def _batch_append(self, worksheet: gspread.Worksheet, rows: List[List], sheet_name: str):
        """
        Батчевая запись строк в лист
        
        Args:
            worksheet: Лист Google Sheets
            rows: Список строк для записи
            sheet_name: Название листа (для логов)
        """
        total = len(rows)
        written = 0
        
        for i in range(0, total, self.batch_size):
            batch = rows[i:i + self.batch_size]
            
            # Используем update вместо append_rows для надёжности
            # append_rows может быть медленным для очень больших батчей
            try:
                worksheet.append_rows(batch, value_input_option='RAW')
                written += len(batch)
                
                # Прогресс каждые 10% или каждый батч если их мало
                progress = (written / total) * 100
                if written == total or (i // self.batch_size) % max(1, (total // self.batch_size // 10)) == 0:
                    logger.info(f"  [{sheet_name}] Записано: {written}/{total} ({progress:.1f}%)")
                
                # Небольшая пауза чтобы не превысить rate limit Google API
                if written < total:
                    time.sleep(0.5)
                    
            except gspread.exceptions.APIError as e:
                if "RATE_LIMIT_EXCEEDED" in str(e):
                    logger.warning("Rate limit, ждём 30 сек...")
                    time.sleep(30)
                    worksheet.append_rows(batch, value_input_option='RAW')
                    written += len(batch)
                else:
                    raise


# Тест модуля
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    client = SheetsClient()
    client.connect()
    
    ids = client.get_current_menu_ids()
    print(f"В таблице {len(ids)} ID")
