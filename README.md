markdown
# Linguatrack - Приложение для изучения иностранных слов

![Django](https://img.shields.io/badge/Django-5.2.6-green)
![Python](https://img.shields.io/badge/Python-3.10-blue)
![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)

**Linguatrack** - это веб-приложение для эффективного изучения иностранных слов с использованием системы интервального повторения (Spaced Repetition System).

## 🚀 Демо

Приложение доступно по адресу: https://stayer.pythonanywhere.com/

## ✨ Основные функции

- 📚 Добавление слов с переводом, транскрипцией и примерами
- 🎯 Система интервального повторения для эффективного запоминания
- 🔖 Организация слов по тегам и категориям
- 📊 Отслеживание прогресса обучения
- 🔊 Озвучивание слов (Text-to-Speech)
- 🔔 Уведомления и напоминания о повторении

## 🛠 Технологии

- **Backend:** Django 5.2.6
- **Frontend:** HTML, CSS, JavaScript, Django Templates
- **Database:** SQLite (разработка), PostgreSQL (продакшен)
- **Queue:** Celery + Redis для фоновых задач
- **Deployment:** PythonAnywhere
- **Static files:** WhiteNoise

## 📦 Установка и запуск

### Предварительные требования

- Python 3.10+
- Git

### Локальная установка

1. Клонируйте репозиторий:
```bash
git clone https://github.com/Stayer-svs/linguatrack.git
cd linguatrack
2.	Создайте виртуальное окружение:
bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
3.	Установите зависимости:
bash
pip install -r requirements.txt
4.	Настройте переменные окружения:
bash
cp config_template.py config.py
# отредактируйте config.py, добавив свои настройки
5.	Выполните миграции:
bash
python manage.py migrate
6.	Создайте суперпользователя:
bash
python manage.py createsuperuser
7.	Запустите сервер:
bash
python manage.py runserver
Приложение будет доступно по адресу: http://localhost:8000
8. Запустите бот:
python bots/telegram_bot.py

🚀 Деплой на PythonAnywhere
Подробная инструкция по деплою доступна в документации.
📁 Структура проекта
text
linguatrack/
├── config/           # Настройки Django
├── cards/            # Основное приложение для работы с карточками
├── manage.py         # Django management script
├── requirements.txt  # Зависимости проекта
└── README.md         # Этот файл
👥 Разработка
Для разработки рекомендуется:
1.	Создать ветку от main
2.	Внести изменения
3.	Создать Pull Request
📄 Лицензия
Проект распространяется под лицензией MIT. Подробнее см. в файле LICENSE.
🤝 Контакты
По вопросам сотрудничества и предложениям обращайтесь через Issues на GitHub.
________________________________________
Linguatrack - сделайте изучение языков эффективным и увлекательным! 🎓
text

