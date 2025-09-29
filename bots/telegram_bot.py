import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import django
import logging
import asyncio
import random
from pathlib import Path
from asgiref.sync import sync_to_async
from bots.utils import generate_audio_file
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message


# Добавляем корневую папку проекта в Python path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

# Настройка Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.conf import settings
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from cards.models import TelegramLinkCode, Card, Profile
from django.contrib.auth.models import User
from django.utils import timezone

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

# Добавим глобальную переменную для хранения текущего состояния теста
current_test_session = {}

# ==================== КЛАВИАТУРЫ ====================

def main_keyboard():
    """Основная клавиатура с кнопками"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📅 Сегодня"), KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="🎯 Тест"), KeyboardButton(text="🎯 Множественный выбор")],
            [KeyboardButton(text="🔗 Привязать аккаунт")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )
    return keyboard

def test_keyboard():
    """Клавиатура для теста"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Знаю"), KeyboardButton(text="❌ Не знаю")],
            [KeyboardButton(text="↩️ Назад")]
        ],
        resize_keyboard=True
    )
    return keyboard



# ==================== ОБРАБОТЧИКИ КОМАНД ====================

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    """Обработчик команды /start"""
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n"
        "Я бот LinguaTrack - помогу тебе учить иностранные слова!\n\n"
        "Используй кнопки ниже для навигации:",
        reply_markup=main_keyboard()
    )

@dp.message(F.text == "📅 Сегодня")
@dp.message(Command("today"))
async def today_handler(message: types.Message):
    """Показывает карточки на сегодня для привязанного пользователя"""

    @sync_to_async
    def get_user_cards(telegram_id):
        try:
            user = User.objects.get(profile__telegram_id=str(telegram_id))
            today = timezone.now().date()
            cards = Card.objects.filter(
                user=user,
                repetition_date__lte=today,
                is_learned=False
            ).order_by('repetition_date')[:10]

            # ВОЗВРАЩАЕМ ТРИ ЗНАЧЕНИЯ: cards, user, has_cards
            return cards, user, bool(cards)
        except User.DoesNotExist:
            return None, None, False

    telegram_id = message.from_user.id
    cards, user, has_cards = await get_user_cards(telegram_id) # Получаем 3 значения

    if not user:
        await message.answer(
            "❌ Аккаунт не привязан!\n"
            "Используйте команду /link КОД для привязки аккаунта\n\n"
            "Получите код на сайте LinguaTrack",
            reply_markup=main_keyboard()
        )
        return

    if not cards: # Проверяем флаг has_cards вместо cards
        await message.answer(
            "🎉 Отлично! На сегодня нет карточек для повторения.\n"
            "Все запланированные повторения выполнены!\n\n"
            "Можете добавить новые слова или отдохнуть 😊",
            reply_markup=main_keyboard()
        )
        return

    # Формируем сообщение с карточками
    response = "📅 <b>Ваши слова на сегодня:</b>\n\n"
    for i, card in enumerate(cards, 1):
        response += f"{i}. <code>{card.word}</code>"
        if card.transcription:
            response += f" [{card.transcription}]"
        response += f" - {card.translation}"
        if card.example_usage:
            response += f"\n   📖 <i>{card.example_usage}</i>"
        response += "\n\n"

    response += f"📊 <b>Всего:</b> {len(cards)} слов для повторения\n\n"
    response += "Используйте кнопку \"🎯 Тест\" для начала повторения!"

    await message.answer(response, reply_markup=main_keyboard(), parse_mode='HTML')


@dp.message(F.text == "📊 Статистика")
@dp.message(Command("progress"))
async def progress_handler(message: types.Message):
    """Показывает статистику пользователя"""

    @sync_to_async
    def get_user_stats(telegram_id):
        try:
            user = User.objects.get(profile__telegram_id=str(telegram_id))
            today = timezone.now().date()

            stats = {
                'total_cards': Card.objects.filter(user=user).count(),
                'learned_total': Card.objects.filter(user=user, is_learned=True).count(),
                'learned_today': Card.objects.filter(
                    user=user,
                    repetition_date=today,
                    is_learned=True
                ).count(),
                'due_cards': Card.objects.filter(
                    user=user,
                    repetition_date__lte=today,
                    is_learned=False
                ).count(),
                'reviews_today': Card.objects.filter(
                    user=user,
                    repetition_date=today
                ).count()
            }
            return stats, user
        except User.DoesNotExist:
            return None, None

    telegram_id = message.from_user.id
    stats, user = await get_user_stats(telegram_id)

    if not user:
        await message.answer("❌ Аккаунт не привязан! Сначала привяжите аккаунт.", reply_markup=main_keyboard())
        return

    # Формируем отчет
    response = "📊 <b>Ваша статистика:</b>\n\n"
    response += f"📚 Всего слов: <b>{stats['total_cards']}</b>\n"
    response += f"✅ Изучено всего: <b>{stats['learned_total']}</b>\n"
    response += f"🎯 Изучено сегодня: <b>{stats['learned_today']}</b>\n"
    response += f"🔄 Повторений сегодня: <b>{stats['reviews_today']}</b>\n"
    response += f"📅 На очереди: <b>{stats['due_cards']}</b>\n\n"

    # Прогресс
    if stats['total_cards'] > 0:
        progress = stats['learned_total'] / stats['total_cards'] * 100
        response += f"📈 Общий прогресс: <b>{progress:.0f}%</b>\n"
        bars = int(progress / 10)
        response += "[" + "█" * bars + "░" * (10 - bars) + "]\n\n"

    # Рекомендации
    if stats['due_cards'] > 0:
        response += "🎯 <b>Рекомендации:</b>\n"
        response += f"• Повторите {stats['due_cards']} слов\n"
    else:
        response += "🎉 Отлично! Все запланированные слова изучены!\n"

    await message.answer(response, reply_markup=main_keyboard(), parse_mode='HTML')


@dp.message(F.text == "📊 Статистика")
@dp.message(F.text == "🎯 Тест")
async def test_handler(message: types.Message):
    """Запуск тестирования с реальными словами"""

    @sync_to_async
    def get_test_words(telegram_id):
        try:
            user = User.objects.get(profile__telegram_id=str(telegram_id))
            today = timezone.now().date()
            words = list(Card.objects.filter(
                user=user,
                repetition_date__lte=today,
                is_learned=False
            ).order_by('repetition_date')[:5])
            return words, user
        except User.DoesNotExist:
            return None, None

    telegram_id = message.from_user.id
    words, user = await get_test_words(telegram_id)

    if not user:
        await message.answer(
            "❌ Аккаунт не привязан! Сначала привяжите аккаунт.",
            reply_markup=main_keyboard()
        )
        return

    if not words:
        await message.answer(
            "🎉 Отлично! На сегодня нет слов для повторения.",
            reply_markup=main_keyboard()
        )
        return

    # Сохраняем слова для сессии теста
    current_test_session[telegram_id] = {
        'words': words,
        'current_index': 0,
        'results': []
    }

    # Сообщение как в заглушке + первое слово
    await message.answer(
        "🎯 Режим тестирования!\n\n"
        "Я буду показывать слова, а вы отвечайте, знаете ли вы перевод:",
        reply_markup=test_keyboard()
    )
    await asyncio.sleep(1)
    await show_next_word(message, telegram_id)


async def show_next_word(message, telegram_id):
    """Показывает следующее слово в тесте"""
    session = current_test_session.get(telegram_id)
    if not session or session['current_index'] >= len(session['words']):
        await finish_test(message, telegram_id) # временно замещали эту строку следующим кодом до "return"
        # ВРЕМЕННАЯ ЗАМЕНА. До окончания настройки Тестов. - потом возвращаем finish_test
        # await message.answer("Тест завершен! 🎉", reply_markup=main_keyboard())
        # if telegram_id in current_test_session:
            #del current_test_session[telegram_id]  # Очищаем сессию

        return

    card = session['words'][session['current_index']]

    response = f"🎯 Слово {session['current_index'] + 1}/{len(session['words'])}\n\n"
    response += f"<code>{card.word}</code>"
    if card.transcription:
        response += f" [{card.transcription}]"

    await message.answer(response, reply_markup=test_keyboard(), parse_mode='HTML')


@dp.message(F.text == "↩️ Назад")
async def back_handler(message: types.Message):
    """Возврат в главное меню"""
    await message.answer("Главное меню:", reply_markup=main_keyboard())

# ==================== ПРИВЯЗКА АККАУНТА ====================

@dp.message(F.text == "🔗 Привязать аккаунт")
async def link_handler(message: types.Message):
    """Обработчик привязки аккаунта"""
    await message.answer(
        "🔗 Для привязки аккаунта:\n\n"
        "1. Перейдите на сайт LinguaTrack\n"
        "2. Получите код привязки\n"
        "3. Введите его здесь в формате: /link КОД\n\n"
        "Пример: /link a1b2c3d4",
        reply_markup=main_keyboard()
    )

@dp.message(lambda message: message.text and message.text.strip().lower().startswith('/link'))
async def link_code_handler(message: types.Message):
    """Обработчик кода привязки"""
    print(f"DEBUG: Получено сообщение: '{message.text}'")
    print(f"DEBUG: Telegram ID пользователя: {message.from_user.id}")

    if message.text.strip().lower() == '/link':
        await message.answer(
            "🔗 Для привязки аккаунта:\n\n"
            "1. Перейдите на сайт LinguaTrack\n"
            "2. Получите код привязки\n"
            "3. Введите его здесь в формате: /link КОД\n\n"
            "Пример: /link a1b2c3d4"
        )
        return

    try:
        text = message.text.strip().lower()
        if ' ' in text:
            code = text.split(' ', 1)[1].strip().upper()
        else:
            code = text.replace('/link', '').strip().upper()

        if not code:
            await message.answer("❌ Неверный формат. Используйте: /link КОД")
            return

        print(f"DEBUG: Код извлечен: '{code}'")
        user_id = message.from_user.id

        @sync_to_async
        def get_link_code(code):
            try:
                return TelegramLinkCode.objects.get(code=code, is_used=False)
            except TelegramLinkCode.DoesNotExist:
                return None

        @sync_to_async
        def save_link_code(link_code, user_id):
            print(f"DEBUG: Сохраняем Telegram ID {user_id} для пользователя {link_code.user.username}")
            link_code.user.profile.telegram_id = str(user_id)
            link_code.user.profile.save()
            link_code.is_used = True
            link_code.save()

        link_code = await get_link_code(code)

        if not link_code:
            print(f"DEBUG: Код '{code}' не найден или уже использован")
            await message.answer("❌ Неверный код. Проверьте правильность или получите новый код на сайте.")
            return

        if link_code.is_valid():
            await save_link_code(link_code, user_id)
            print(f"DEBUG: Успешная привязка!")
            print(f"DEBUG: Пользователь: {link_code.user.username}")
            print(f"DEBUG: Telegram ID сохранен: {user_id}")

            await message.answer(
                f"✅ Аккаунт успешно привязан!\n\n"
                f"Привет, {link_code.user.username}!\n"
                f"Теперь вы можете получать уведомления о повторениях."
            )
            print(f"Успешная привязка: user={link_code.user.username}, telegram_id={user_id}")

        else:
            print(f"DEBUG: Код '{code}' устарел")
            await message.answer("❌ Код устарел или уже использован. Получите новый код на сайте.")

    except Exception as e:
        print(f"ERROR: {e}")
        await message.answer("❌ Ошибка обработки кода.")


@dp.message(F.text == "✅ Знаю")
async def know_handler(message: types.Message):
    """Пользователь знает слово"""
    telegram_id = message.from_user.id
    session = current_test_session.get(telegram_id)

    if session:
        card = session['words'][session['current_index']]
        session['results'].append((card, True))
        session['current_index'] += 1

        await message.answer("✅ Отлично! Следующее слово...")
        await show_next_word(message, telegram_id)
    else:
        await message.answer("❌ Нет активного теста.", reply_markup=main_keyboard())


@dp.message(F.text == "❌ Не знаю")
async def dont_know_handler(message: types.Message):
    """Пользователь не знает слово"""
    telegram_id = message.from_user.id
    session = current_test_session.get(telegram_id)

    if session:
        card = session['words'][session['current_index']]
        session['results'].append((card, False))
        session['current_index'] += 1

        response = f"❌ Не страшно! Повторим позже...\n\n"
        response += f"Правильно: {card.translation}"
        if card.example_usage:
            response += f"\n📖 Пример: {card.example_usage}"

        await message.answer(response)
        await asyncio.sleep(3)  # Даем время прочитать ответ
        await show_next_word(message, telegram_id)
    else:
        await message.answer("❌ Нет активного теста.", reply_markup=main_keyboard())


async def finish_test(message, telegram_id):
    """Завершает тест и обновляет статистику"""
    session = current_test_session.get(telegram_id)
    if not session:
        return

    # Подсчитываем результаты
    total = len(session['results'])
    correct = sum(1 for card, result in session['results'] if result)

    # Обновляем карточки в базе данных
    @sync_to_async
    def update_cards_stats():
        for card, result in session['results']:
            # Обновляем статистику карточки
            card.refresh_from_db()  # Загружаем свежие данные

            card.last_reviewed = timezone.now().date()  # Записываем дату повторения

            # Упрощенный алгоритм SM-2
            if result:
                # Правильный ответ
                card.repetition_count += 1
                card.repetition_interval = card.repetition_interval * 2  # Удваиваем интервал
            else:
                # Неправильный ответ
                card.repetition_interval = max(1, card.repetition_interval // 2)  # Уменьшаем интервал

            # Добавляем логику "изученности"
            if card.repetition_interval >= 30:  # Если интервал больше 30 дней
                card.is_learned = True
            else:
                card.is_learned = False

            # Обновляем дату следующего повторения
            card.repetition_date = timezone.now().date() + timezone.timedelta(days=card.repetition_interval)
            card.save()

    # Обновляем данные в базе
    await update_cards_stats()

    # Формируем сообщение со статистикой теста
    response = f"🎉 Тест завершен!\n\n"
    response += f"📊 Результаты:\n"
    response += f"✅ Правильно: {correct}/{total}\n"
    response += f"📈 Успешность: {correct / total * 100:.0f}%\n\n"

    if correct == total:
        response += "🏆 Идеальный результат! Вы молодец! 🎯"
    elif correct >= total * 0.7:
        response += "👍 Хороший результат! Продолжайте в том же духе!"
    else:
        response += "💪 Не сдавайтесь! Повторение - мать учения!"

    await message.answer(response, reply_markup=main_keyboard())

    # Очищаем сессию
    if telegram_id in current_test_session:
        del current_test_session[telegram_id]

@dp.message(Command("help"))
async def help_handler(message: types.Message):
    """Помощь по командам"""
    await message.answer(
        "📚 Помощь по командам:\n\n"
        "/start - начать работу\n"
        "/today - слова для повторения сегодня\n"
        "/progress - ваша статистика\n"
        "/help - эта справка\n\n"
        "Или используйте кнопки меню!",
        reply_markup=main_keyboard()
    )
# Статистика

@dp.message(F.text == "📊 Статистика")
@dp.message(Command("progress"))
async def progress_handler(message: types.Message):
    """Показывает статистику пользователя"""

    @sync_to_async
    def get_user_stats(telegram_id):
        try:
            user = User.objects.get(profile__telegram_id=str(telegram_id))
            stats = {
                'total_cards': Card.objects.filter(user=user).count(),
                'learned_cards': Card.objects.filter(user=user, is_learned=True).count(),
                'due_cards': Card.objects.filter(
                    user=user,
                    repetition_date__lte=timezone.now().date(),
                    is_learned=False
                ).count(),
                'recent_accuracy': 0  # Можно добавить расчет точности
            }
            return stats, user
        except User.DoesNotExist:
            return None, None

    telegram_id = message.from_user.id
    stats, user = await get_user_stats(telegram_id)

    if not user:
        await message.answer(
            "❌ Аккаунт не привязан! Сначала привяжите аккаунт.",
            reply_markup=main_keyboard()
        )
        return

    # Формируем красивый отчет
    response = "📊 <b>Ваша статистика:</b>\n\n"
    response += f"📚 Всего слов: <b>{stats['total_cards']}</b>\n"
    response += f"✅ Изучено: <b>{stats['learned_cards']}</b>\n"
    response += f"📅 На повторении: <b>{stats['due_cards']}</b>\n\n"

    # Прогресс-бар (упрощенный)
    if stats['total_cards'] > 0:
        progress = stats['learned_cards'] / stats['total_cards'] * 100
        response += f"📈 Прогресс: <b>{progress:.0f}%</b>\n"

        # Визуальный прогресс-бар
        bars = int(progress / 10)
        response += "[" + "█" * bars + "░" * (10 - bars) + "]\n\n"

    # Рекомендации
    if stats['due_cards'] > 0:
        response += "🎯 <b>Рекомендации:</b>\n"
        response += f"• Повторите {stats['due_cards']} слов\n"
    else:
        response += "🎉 Отлично! Все слова изучены!\n"

    await message.answer(response, reply_markup=main_keyboard(), parse_mode='HTML')

###
@dp.message(F.text == "🎯 Множественный выбор")
async def multiple_choice_handler(message: types.Message):
    """Тест с множественным выбором"""

    @sync_to_async
    def get_question(telegram_id):
        try:
            user = User.objects.get(profile__telegram_id=str(telegram_id))
            today = timezone.now().date()

            # Берем случайную карточку
            card = Card.objects.filter(
                user=user,
                repetition_date__lte=today,
                is_learned=False
            ).order_by('?').first()

            if not card:
                return None, None, None

            # Берем 3 случайных неправильных варианта
            wrong_answers = list(Card.objects.filter(
                user=user
            ).exclude(id=card.id).order_by('?')[:3])

            # Формируем варианты ответов
            options = [card.translation] + [w.translation for w in wrong_answers]
            random.shuffle(options)

            return card, options, user

        except User.DoesNotExist:
            return None, None, None

    telegram_id = message.from_user.id
    card, options, user = await get_question(telegram_id)

    if not user:
        await message.answer("❌ Аккаунт не привязан! Сначала привяжите аккаунт.", reply_markup=main_keyboard())
        return

    if not card or not options or len(options) < 4:
        await message.answer("❌ Недостаточно слов для теста с множественным выбором! Добавьте больше слов.",
                             reply_markup=main_keyboard())
        return

    # СОЗДАЕМ КЛАВИАТУРУ СРАЗУ С КНОПКАМИ
    buttons = []
    for option in options:
        buttons.append(InlineKeyboardButton(
            text=option,
            callback_data=f"choice_{option}_{card.translation}"
        ))

    # Создаем клавиатуру с кнопками в один столбец
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[button] for button in buttons])

    await message.answer(
        f"🎯 Выберите перевод слова:\n\n<code>{card.word}</code>",
        reply_markup=keyboard,
        parse_mode='HTML'
    )


###

@dp.callback_query(F.data.startswith("choice_"))
async def handle_choice(callback: types.CallbackQuery):
    """Обработчик выбора варианта ответа"""
    data = callback.data.split('_')
    selected_option = data[1]
    correct_answer = data[2]

    if selected_option == correct_answer:
        await callback.message.edit_text(
            f"✅ Правильно! Слово переведено верно.",
            reply_markup=None
        )
    else:
        await callback.message.edit_text(
            f"❌ Неправильно. Правильный ответ: {correct_answer}",
            reply_markup=None
        )

    await callback.answer()


@dp.message(Command("say"))
async def say_command(message: types.Message):
    """Озвучивание слова через голосовое сообщение"""
    if not message.text or len(message.text.split()) < 2:
        await message.answer("Использование: /say <слово>")
        return

    word = ' '.join(message.text.split()[1:])

    try:
        audio_path = generate_audio_file(word)
        if audio_path:
            # ПРАВИЛЬНЫЙ СПОСОБ ДЛЯ НОВОЙ ВЕРСИИ AIOGRAM
            with open(audio_path, 'rb') as audio_file:
                await message.answer_voice(
                    voice=types.BufferedInputFile(audio_file.read(), filename=f"{word}.mp3"),
                    caption=f"Произношение: {word}"
                )
            # Удаляем временный файл
            os.unlink(audio_path)
        else:
            await message.answer("Не удалось сгенерировать произношение")

    except Exception as e:
        await message.answer(f"Ошибка: {str(e)}")


@dp.message(Command("cards"))
async def cards_command(message: types.Message):
    """Показывает все карточки пользователя"""

    @sync_to_async
    def get_user_cards(telegram_id):
        try:
            user = User.objects.get(profile__telegram_id=str(telegram_id))
            cards = list(Card.objects.filter(user=user).order_by('word'))  # ← ДОБАВЬТЕ list()
            return cards, user
        except User.DoesNotExist:
            return None, None

    telegram_id = message.from_user.id
    cards, user = await get_user_cards(telegram_id)  # ← ДОБАВЬТЕ await

    if not user:
        await message.answer("❌ Аккаунт не привязан! Сначала привяжите аккаунт.")
        return

    if not cards:
        await message.answer("📝 У вас пока нет карточек. Добавьте первые слова!")
        return

    # Разбиваем на сообщения по 10 карточек
    for i in range(0, len(cards), 10):
        batch = cards[i:i + 10]
        response = "📚 <b>Ваши карточки:</b>\n\n"

        for card in batch:
            mode = "🔁" if card.reverse_translation else "➡️"
            response += f"{mode} <code>{card.word}</code> - {card.translation}\n"
            if card.transcription:
                response += f"   📝 [{card.transcription}]\n"
            response += "\n"

        await message.answer(response, parse_mode='HTML')

    # Общая статистика
    total = len(cards)
    learned = sum(1 for card in cards if card.is_learned)

    stats = f"\n📊 <b>Статистика:</b>\n"
    stats += f"• Всего: {total} карточек\n"
    stats += f"• Изучено: {learned}\n"
    stats += f"• В процессе: {total - learned}\n"

    if total > 0:
        progress = learned / total * 100
        stats += f"• Прогресс: {progress:.0f}%\n"
        bars = int(progress / 10)
        stats += "[" + "█" * bars + "░" * (10 - bars) + "]"

    await message.answer(stats, parse_mode='HTML')


@dp.message(Command("test"))
async def test_command_handler(message: types.Message):
    """Запуск тестирования через команду /test"""
    # Просто вызываем существующий обработчик кнопки "Тест"
    await test_handler(message)


async def main():
    """Запуск бота"""
    try:
        print("🤖 Бот запущен с кнопками...")
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(main())