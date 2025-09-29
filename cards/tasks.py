from celery import shared_task
from django.utils import timezone
from django.conf import settings
from .models import Card, Profile
import requests
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_daily_reminders():
    """Отправляет напоминания пользователям о карточках на сегодня"""
    import asyncio
    from bots.telegram_bot import bot

    today = timezone.now().date()
    profiles_with_telegram = Profile.objects.exclude(telegram_id__isnull=True).exclude(telegram_id='')

    for profile in profiles_with_telegram:
        try:
            due_cards = Card.objects.filter(
                user=profile.user,
                repetition_date__lte=today,
                is_learned=False
            ).count()

            if due_cards > 0:
                message = f"📚 Привет! У тебя {due_cards} слов для повторения сегодня!\n\n"
                message += "Используй команду /today чтобы посмотреть слова"

                # СОЗДАЕМ АСИНХРОННУЮ ФУНКЦИЮ И ЗАПУСКАЕМ
                async def send_msg():
                    await bot.send_message(
                        chat_id=profile.telegram_id,
                        text=message
                    )

                # ЗАПУСКАЕМ АСИНХРОННУЮ ФУНКЦИЮ
                asyncio.run(send_msg())
                logger.info(f"Напоминание отправлено пользователю {profile.user.username}")

        except Exception as e:
            logger.error(f"Ошибка отправки напоминания для {profile.user.username}: {e}")


@shared_task
def send_weekly_progress():
    """Отправляет еженедельную статистику"""
    pass  # Пока заглушка