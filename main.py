"""
iiko_sync - Синхронизация номенклатуры iiko → Google Sheets

Скрипт для ручного запуска.
Кроссплатформенная поддержка: Windows, macOS, Linux

Использование:
    python main.py
"""
import logging
import sys
import time
from datetime import datetime

from config import validate_config
from iiko_client import IikoClient
from sheets_client import SheetsClient

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Основная функция синхронизации"""
    
    # Проверка конфигурации
    config_errors = validate_config()
    if config_errors:
        logger.error("❌ Ошибки конфигурации:")
        for error in config_errors:
            logger.error(f"   • {error}")
        logger.error("")
        logger.error("Проверьте файл .env и credentials.json")
        sys.exit(1)
    
    start_time = time.time()
    
    logger.info("=" * 60)
    logger.info("    iiko_sync — Синхронизация номенклатуры")
    logger.info(f"    Запуск: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    iiko = IikoClient()
    sheets = SheetsClient()
    
    try:
        # 1. Подключение к Google Sheets
        logger.info("")
        logger.info("📊 Шаг 1/4: Подключение к Google Sheets...")
        sheets.connect()
        
        # 2. Чтение существующих ID
        logger.info("")
        logger.info("📖 Шаг 2/4: Чтение существующих данных...")
        current_ids = sheets.get_current_menu_ids()
        logger.info(f"   В таблице уже есть: {len(current_ids)} позиций")
        
        # 3. Загрузка данных из iiko
        logger.info("")
        logger.info("🔄 Шаг 3/4: Загрузка данных из iiko...")
        iiko_items = iiko.get_menu()
        
        if not iiko_items:
            logger.warning("⚠️  Меню из iiko пустое!")
            return
        
        logger.info(f"   Получено из iiko: {len(iiko_items)} позиций")
        
        # 4. Сравнение и определение новых позиций
        logger.info("")
        logger.info("🔍 Шаг 4/4: Анализ и запись данных...")
        
        new_items = []
        for item in iiko_items:
            if item["id"] not in current_ids:
                new_items.append(item)
        
        logger.info(f"   Новых позиций: {len(new_items)}")
        
        # 5. Обновление Google Sheets
        logger.info("")
        if new_items:
            logger.info("📝 Запись новых позиций...")
            sheets.update_new_items(new_items)
        else:
            logger.info("✅ Новых позиций нет")
            # Всё равно очищаем лист "Новые позиции"
            sheets.update_new_items([])
        
        logger.info("")
        logger.info("📝 Обновление актуального меню...")
        sheets.update_current_menu(iiko_items)
        
        # Итоги
        elapsed = time.time() - start_time
        logger.info("")
        logger.info("=" * 60)
        logger.info("✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА УСПЕШНО")
        logger.info("=" * 60)
        logger.info(f"   📊 Всего позиций в меню: {len(iiko_items)}")
        logger.info(f"   🆕 Новых позиций: {len(new_items)}")
        logger.info(f"   ⏱️  Время выполнения: {elapsed:.1f} сек")
        logger.info("")
        
    except Exception as e:
        elapsed = time.time() - start_time
        logger.error("")
        logger.error("=" * 60)
        logger.error("❌ ОШИБКА СИНХРОНИЗАЦИИ")
        logger.error("=" * 60)
        logger.error(f"   {e}")
        logger.error(f"   ⏱️  Время до ошибки: {elapsed:.1f} сек")
        logger.error("")
        raise
        
    finally:
        # Закрываем сессию iiko
        iiko.logout()


if __name__ == "__main__":
    main()
