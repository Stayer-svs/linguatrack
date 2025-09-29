#!/usr/bin/env python
"""Запуск на localhost (обход проблемы 127.0.0.1)"""
import os
import sys

# Принудительно отключаем HTTPS
os.environ['SECURE_SSL_REDIRECT'] = 'False'
os.environ['SESSION_COOKIE_SECURE'] = 'False'
os.environ['CSRF_COOKIE_SECURE'] = 'False'

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

    from django.core.management import execute_from_command_line

    print("=" * 50)
    print("ЗАПУСК НА LOCALHOST (альтернативный адрес)")
    print("=" * 50)

    # Запускаем на localhost вместо 127.0.0.1
    execute_from_command_line(['manage.py', 'runserver', 'localhost:8000'])
