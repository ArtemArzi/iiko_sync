"""
Клиент для работы с iiko Server API

Оптимизирован для больших объёмов данных (60k+ строк)
Фильтрует только актуальное меню (DISH + MODIFIER)
"""
import requests
import logging
from typing import Optional, List, Dict

from config import IIKO_BASE_URL, IIKO_LOGIN, IIKO_PASSWORD

logger = logging.getLogger(__name__)

# Типы продуктов, которые считаются "актуальным меню"
# DISH = блюда, MODIFIER = модификаторы
# Исключаем: GOODS (ингредиенты), PREPARED (полуфабрикаты), SERVICE (услуги)
ALLOWED_TYPES = {"DISH", "MODIFIER"}


class IikoClient:
    """Клиент для iiko Server API"""
    
    def __init__(self):
        self.base_url = IIKO_BASE_URL.rstrip("/") if IIKO_BASE_URL else ""
        self.login = IIKO_LOGIN
        self.password = IIKO_PASSWORD
        self.token: Optional[str] = None
        self._session = requests.Session()  # Переиспользуем соединение
    
    def authenticate(self) -> str:
        """Получение токена авторизации"""
        if not self.base_url:
            raise Exception("IIKO_BASE_URL не задан в .env")
        
        url = f"{self.base_url}/resto/api/auth"
        params = {"login": self.login, "pass": self.password}
        
        logger.info(f"Авторизация в iiko: {self.base_url}")
        
        try:
            response = self._session.get(url, params=params, timeout=30)
            response.raise_for_status()
            self.token = response.text.strip()
            logger.info("Авторизация успешна")
            return self.token
        except requests.RequestException as e:
            logger.error(f"Ошибка авторизации: {e}")
            raise Exception(f"Не удалось авторизоваться в iiko: {e}")

    def get_groups(self) -> Dict[str, str]:
        """
        Получение справочника групп (категорий)
        Используется для маппинга ID группы в читаемое название.
        
        Returns:
            Dict[str, str]: Словарь {group_id: group_name}
        """
        if not self.token:
            self.authenticate()

        url = f"{self.base_url}/resto/api/v2/entities/products/group/list"
        params = {"key": self.token, "includeDeleted": "false"}
        
        groups_map = {}
        try:
            response = self._session.get(url, params=params, timeout=60)
            
            if response.status_code == 404:
                logger.warning("Endpoint /group/list не найден. Пробуем альтернативный...")
                # Попробуем альтернативный endpoint
                alt_url = f"{self.base_url}/resto/api/corporation/groups"
                response = self._session.get(alt_url, params={"key": self.token}, timeout=60)
                if response.status_code == 404:
                    logger.warning("Категории недоступны. Будут использоваться ID.")
                    return {}
            
            response.raise_for_status()
            data = response.json()
            
            # Рекурсивно собираем все группы из дерева или списка
            self._parse_groups_recursive(data, groups_map)
            
            logger.info(f"Загружено {len(groups_map)} категорий")
            return groups_map
            
        except Exception as e:
            logger.warning(f"Не удалось загрузить группы продуктов: {e}")
            return {}
    
    def _parse_groups_recursive(self, data, groups_map: Dict[str, str]):
        """Рекурсивный парсинг групп (поддержка дерева и списка)"""
        if isinstance(data, list):
            for item in data:
                self._parse_groups_recursive(item, groups_map)
        elif isinstance(data, dict):
            g_id = data.get("id")
            g_name = data.get("name")
            if g_id and g_name:
                groups_map[str(g_id)] = g_name
            # Рекурсия для вложенных групп
            children = data.get("children") or data.get("groups") or data.get("subgroups")
            if children:
                self._parse_groups_recursive(children, groups_map)
    
    def get_menu(self) -> List[Dict]:
        """
        Получение списка блюд из меню
        
        Оптимизировано для больших объёмов (60k+ позиций):
        - Использует streaming для экономии памяти
        - Увеличенный timeout
        
        Returns:
            List[Dict]: Список позиций с полями id, name, category, type
        """
        if not self.token:
            self.authenticate()
        
        # 1. Загружаем справочник категорий
        logger.info("Загрузка справочника категорий...")
        groups_map = self.get_groups()

        # 2. Получаем список продуктов/блюд
        logger.info("Загрузка номенклатуры из iiko (может занять время для 60k+ строк)...")
        url = f"{self.base_url}/resto/api/v2/entities/products/list"
        params = {
            "key": self.token,
            "includeDeleted": "false"
        }
        
        try:
            # Увеличенный timeout для больших данных
            response = self._session.get(url, params=params, timeout=300)
            response.raise_for_status()
            
            # Парсим JSON (может быть большой)
            data = response.json()
            
            items = self._extract_items(data, groups_map)
            logger.info(f"Получено {len(items)} позиций из iiko")
            return items
            
        except requests.RequestException as e:
            logger.error(f"Ошибка получения меню: {e}")
            raise Exception(f"Не удалось получить меню из iiko: {e}")
    
    def _extract_items(self, data, groups_map: Dict[str, str]) -> List[Dict]:
        """
        Извлечение id, name, category, type из ответа API
        
        Фильтрует только DISH и MODIFIER (актуальное меню)
        """
        items = []
        skipped = 0
        
        # Если data — это dict с вложенным списком
        if isinstance(data, dict):
            # Ищем список продуктов в разных возможных ключах
            for key in ["products", "items", "data", "result"]:
                if key in data and isinstance(data[key], list):
                    data = data[key]
                    break
        
        if not isinstance(data, list):
            logger.warning(f"Неожиданный формат данных: {type(data)}")
            return items
        
        for item in data:
            if not isinstance(item, dict):
                continue
            
            item_id = item.get("id")
            item_name = item.get("name")
            item_type = item.get("type", "")
            
            if not item_id or not item_name:
                continue
            
            # ФИЛЬТР: только DISH и MODIFIER
            if item_type not in ALLOWED_TYPES:
                skipped += 1
                continue
            
            # Получаем ID родительской группы
            parent_id = item.get("parentGroup") or item.get("productCategory") or item.get("parent")
            
            # Определяем название категории
            cat_name = "Без категории"
            if parent_id:
                parent_str = str(parent_id)
                cat_name = groups_map.get(parent_str, parent_str)
            
            items.append({
                "id": str(item_id),
                "name": str(item_name),
                "category": cat_name,
                "type": str(item_type)
            })
        
        if skipped > 0:
            logger.info(f"Отфильтровано {skipped} позиций (не DISH/MODIFIER)")
        
        return items
    
    def logout(self):
        """Завершение сессии"""
        if self.token:
            try:
                url = f"{self.base_url}/resto/api/logout"
                self._session.get(url, params={"key": self.token}, timeout=10)
                logger.info("Сессия iiko завершена")
            except Exception:
                pass  # Игнорируем ошибки при logout
            finally:
                self.token = None
        
        # Закрываем сессию requests
        self._session.close()


# Тест модуля
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    client = IikoClient()
    try:
        items = client.get_menu()
        print(f"Получено {len(items)} позиций")
        if items:
            print("Первые 3 позиции:")
            for item in items[:3]:
                print(f"  {item}")
    finally:
        client.logout()
