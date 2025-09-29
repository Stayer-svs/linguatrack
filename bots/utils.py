import requests
import logging
import tempfile
import os
from django.conf import settings
from gtts import gTTS


logger = logging.getLogger(__name__)


def get_bot_username():
    """
    Автоматически получает username бота через Telegram API
    Возвращает username или fallback значение
    """
    token = settings.TELEGRAM_BOT_TOKEN

    if not token or token == "your_token_here":
        logger.warning("Telegram token not configured, using fallback username")
        return "LinguaTrackBot"  # Fallback

    try:
        # Делаем запрос к Telegram API
        response = requests.get(
            f'https://api.telegram.org/bot{token}/getMe',
            timeout=10  # Таймаут 10 секунд
        )
        response.raise_for_status()  # Проверяем HTTP ошибки

        bot_info = response.json()
        if bot_info['ok']:
            username = bot_info['result']['username']
            logger.info(f"Successfully fetched bot username: @{username}")
            return username
        else:
            logger.error(f"Telegram API error: {bot_info.get('description')}")

    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch bot username: {e}")
    except (KeyError, ValueError) as e:
        logger.error(f"Invalid response format from Telegram API: {e}")

    # Fallback в случае ошибки
    return "LinguaTrackBot"


# Кэшируем username чтобы не делать запрос каждый раз
_bot_username = None


def get_cached_bot_username():
    """
    Возвращает username бота с кэшированием
    """
    global _bot_username
    if _bot_username is None:
        _bot_username = get_bot_username()
    return _bot_username


def generate_audio_file(word: str, lang: str = 'en') -> str:
    """Генерирует аудиофайл с произношением слова и возвращает путь к файлу"""
    try:
        # Создаем временный файл
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
            # Генерируем аудио с помощью gTTS
            tts = gTTS(text=word, lang=lang, slow=False)
            tts.save(tmp_file.name)
            return tmp_file.name

    except Exception as e:
        print(f"Ошибка генерации аудио: {e}")
        return None
