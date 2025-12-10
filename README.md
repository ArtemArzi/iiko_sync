# 🍰 iiko_sync

Автоматическая синхронизация номенклатуры из **iiko Server** в **Google Sheets**.

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)]()

---

## 📋 Описание

Скрипт загружает актуальное меню (блюда и модификаторы) из iiko и записывает в Google Таблицу. При повторных запусках определяет новые позиции.

### Возможности

- ✅ Загрузка меню из iiko Server API
- ✅ Фильтрация только актуальных позиций (DISH + MODIFIER)
- ✅ Автоматическое определение новых позиций
- ✅ Запись в Google Sheets с батчевой обработкой
- ✅ Маппинг категорий (ID → название)
- ✅ Кроссплатформенность (Windows, macOS, Linux)

---

## 🚀 Быстрый старт

### 1. Клонирование репозитория

```bash
git clone https://github.com/your-username/iiko_sync.git
cd iiko_sync
```

### 2. Создание виртуального окружения

#### Windows (PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

#### Windows (CMD)
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

#### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка конфигурации

```bash
# Скопируйте шаблон
cp .env.example .env

# Или на Windows
copy .env.example .env
```

Откройте `.env` и заполните:

```env
# iiko Server
IIKO_BASE_URL=https://your-server.iiko.it
IIKO_LOGIN=your_login
IIKO_PASSWORD=your_password

# Google Sheets
GOOGLE_SHEETS_ID=1ABC123xyz_ID_из_URL_таблицы
GOOGLE_CREDENTIALS_FILE=credentials.json
```

### 5. Настройка Google Sheets

См. раздел [Настройка Google API](#-настройка-google-api) ниже.

### 6. Запуск

```bash
python main.py
```

---

## 📊 Результат

После запуска в Google Таблице появятся два листа:

| Лист | Описание |
|------|----------|
| **Актуальное меню** | Все позиции из iiko (DISH + MODIFIER) |
| **Новые позиции** | Позиции, которых не было при предыдущем запуске |

Колонки: `id | name | category | type`

---

## 🔐 Настройка Google API

### Шаг 1: Создание проекта в Google Cloud

1. Перейдите в [Google Cloud Console](https://console.cloud.google.com/)
2. Создайте новый проект (или выберите существующий)
3. Запомните название проекта

### Шаг 2: Включение API

1. В поиске введите **"Google Sheets API"** → Включить
2. В поиске введите **"Google Drive API"** → Включить

### Шаг 3: Создание Service Account

1. Меню → **IAM и администрирование** → **Сервисные аккаунты**
2. Нажмите **"+ Создать сервисный аккаунт"**
3. Заполните:
   - Название: `iiko-sync`
   - ID: оставьте автоматический
4. Нажмите **"Создать и продолжить"** → **"Готово"**

### Шаг 4: Создание ключа

1. Нажмите на созданный сервисный аккаунт
2. Вкладка **"Ключи"**
3. **"Добавить ключ"** → **"Создать новый ключ"**
4. Тип: **JSON**
5. Нажмите **"Создать"**
6. Файл скачается автоматически

### Шаг 5: Настройка проекта

1. Переименуйте скачанный файл в `credentials.json`
2. Поместите в папку проекта `iiko_sync/`

### Шаг 6: Доступ к таблице

1. Откройте скачанный JSON-файл
2. Найдите поле `"client_email"` — скопируйте email
3. Откройте вашу Google Таблицу
4. **Поделиться** → Вставьте email → Роль: **Редактор**

---

## 📁 Структура проекта

```
iiko_sync/
├── main.py             # Точка входа
├── config.py           # Конфигурация из .env
├── iiko_client.py      # Клиент iiko Server API
├── sheets_client.py    # Клиент Google Sheets
├── requirements.txt    # Зависимости Python
├── .env                # Секреты (НЕ коммитить!)
├── .env.example        # Шаблон для .env
├── .gitignore          # Исключения Git
├── credentials.json    # Ключ Google (НЕ коммитить!)
└── README.md           # Документация
```

---

## ⚙️ Конфигурация

### Переменные окружения (.env)

| Переменная | Описание | Пример |
|------------|----------|--------|
| `IIKO_BASE_URL` | URL сервера iiko | `https://company.iiko.it` |
| `IIKO_LOGIN` | Логин iiko | `api_user` |
| `IIKO_PASSWORD` | Пароль iiko | `secret123` |
| `GOOGLE_SHEETS_ID` | ID таблицы из URL | `1ABC...xyz` |
| `GOOGLE_CREDENTIALS_FILE` | Путь к JSON-ключу | `credentials.json` |

### Где найти GOOGLE_SHEETS_ID?

URL таблицы: `https://docs.google.com/spreadsheets/d/`**`1ABC123xyz`**`/edit`

ID — это часть между `/d/` и `/edit`.

---

## 🔧 Фильтрация

Скрипт загружает только **актуальное меню**:

| Тип | Включён | Описание |
|-----|---------|----------|
| **DISH** | ✅ | Блюда |
| **MODIFIER** | ✅ | Модификаторы |
| GOODS | ❌ | Товары/ингредиенты |
| PREPARED | ❌ | Полуфабрикаты |
| SERVICE | ❌ | Услуги |

Изменить фильтр можно в `iiko_client.py`:

```python
ALLOWED_TYPES = {"DISH", "MODIFIER"}
```

---

## 🐛 Устранение неполадок

### Ошибка авторизации iiko

```
Не удалось авторизоваться в iiko
```

**Решение:**
- Проверьте `IIKO_BASE_URL` (без `/` в конце)
- Проверьте логин и пароль
- Убедитесь, что API включено в iiko

### Ошибка Google Sheets

```
credentials.json not found
```

**Решение:**
- Убедитесь, что файл `credentials.json` в папке проекта
- Проверьте `GOOGLE_CREDENTIALS_FILE` в `.env`

### Ошибка доступа к таблице

```
SpreadsheetNotFound
```

**Решение:**
- Проверьте `GOOGLE_SHEETS_ID`
- Дайте доступ Service Account к таблице

---

## 📈 Производительность

| Объём данных | Время выполнения |
|--------------|------------------|
| ~2000 позиций | ~20 сек |
| ~5000 позиций | ~40 сек |
| ~10000 позиций | ~1.5 мин |

---

## 📝 Лицензия

MIT License

---

## 🤝 Поддержка

При возникновении проблем создайте Issue в репозитории.
