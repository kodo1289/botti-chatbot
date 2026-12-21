# Ботти — чат-бот

Ботти отвечает на вопросы по ключевым словам. Например, на «Как тебя зовут?» он представится, а на «Что ты можешь?» покажет список тем. Чтобы добавить новый ответ, нужно изменить `answers.json` и перезапустить сервер.

Сервер написан на Python и FastAPI, для работы с SQLite используется SQLAlchemy. Интерфейс сделан на HTML, CSS и JavaScript.

## Структура проекта

```text
backend/
  main.py          запуск приложения
  api/
    routes/
      auth.py      регистрация и вход
      chat.py      диалоги, сообщения и история
    deps.py        текущий пользователь и подключение к базе
  core/            настройки, авторизация и логирование
  services/bot.py  подбор ответа по ключевым словам
  database.py      подключение к SQLite
  models.py        таблицы пользователей, диалогов и сообщений
  schemas.py       проверка входных данных и формат ответов
frontend/          страница чата, стили и JavaScript
migrations/        миграции Alembic
tests/             тесты сервера и интерфейса
answers.json       ключевые слова и ответы бота
```

## Как запустить

Нужен Python 3.10 или новее. Откройте PowerShell в папке с `requirements.txt`.
Если у вас уже есть база `data/botti.db`, перед обновлением остановите сервер и сделайте копию файла.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Откройте [чат](http://127.0.0.1:8000/), введите email и пароль от 8 до 128 символов. Нажмите «Регистрация», затем «Войти». Для старых аккаунтов есть кнопка «Войти по старому логину».

После обновления страницы переписка восстановится. Кнопка «Очистить чат» начинает новый диалог. Старые сообщения остаются в базе.

## Миграции

Миграция `001` создаёт таблицы, а `ae749bc560d2` добавляет email и сохраняет старые аккаунты. Файлы миграций лежат в `migrations/versions/`.

Команды Alembic можно выполнить в отдельном окне PowerShell из той же папки.

- `.\.venv\Scripts\python.exe -m alembic current` — узнать текущую версию базы.
- `.\.venv\Scripts\python.exe -m alembic history` — посмотреть историю изменений.
- `.\.venv\Scripts\python.exe -m alembic upgrade head` — применить все новые миграции.
- `.\.venv\Scripts\python.exe -m alembic check` — проверить, совпадает ли структура базы с моделями.

После изменения моделей создайте миграцию и проверьте получившийся файл перед применением.

```powershell
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "add_message_status"
```

Для отката на один шаг есть команда `.\.venv\Scripts\python.exe -m alembic downgrade -1`. Проверяйте её на копии базы. Если уже есть аккаунты с email, откат к `001` заблокирован, чтобы сохранить данные.

## API

Все запросы можно проверить в [Swagger](http://127.0.0.1:8000/docs).

- `POST /auth/register` и `POST /auth/login` — регистрация и вход.
- `POST /chat/session` — создать диалог.
- `POST /chat/message` — отправить сообщение и получить ответ.
- `GET /chat/history/{session_id}` — загрузить историю диалога.
- `GET /health` — проверить доступ сервера к базе.

Для работы с чатом в Swagger нажмите **Authorize** и вставьте `access_token`, полученный при входе.

## Логи и тесты

Сервер выводит в консоль и записывает в `logs/app.log` метод, маршрут, статус и время обработки запроса.

Тесты Python используют временную базу. Для проверки формы входа и регистрации нужен Node.js 22.12 или новее.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/frontend.test.mjs
```
