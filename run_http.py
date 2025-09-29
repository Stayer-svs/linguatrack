#!/usr/bin/env python
"""Запуск Django с принудительным HTTP (решение проблемы HTTPS)"""
import os
import sys

# Принудительно отключаем HTTPS перенаправление
os.environ['SECURE_SSL_REDIRECT'] = 'False'
os.environ['SESSION_COOKIE_SECURE'] = 'False'
os.environ['CSRF_COOKIE_SECURE'] = 'False'

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

    from django.core.management import execute_from_command_line

    print("=" * 50)
    print("ЗАПУСК LINGUATRACK В РЕЖИМЕ HTTP")
    print("Решение проблемы автоматического HTTPS")
    print("=" * 50)

    # Запускаем сервер на порту 8000
    execute_from_command_line(['manage.py', 'runserver', '8000'])