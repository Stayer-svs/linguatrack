from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.http import FileResponse, HttpResponse

from django.conf import settings
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.views.generic import TemplateView
from django.urls import reverse
from django.utils import timezone
from .import_forms import ImportForm # наша форма импорта
from datetime import timedelta
import math
import secrets
import os
import random
import tempfile
import csv
import json
from io import TextIOWrapper # для обработки файлов
from gtts import gTTS
from .models import Card, TelegramLinkCode
from .forms import CardForm
from .models import Profile



@login_required
def card_list(request):
    """Представление для отображения списка всех карточек текущего пользователя с пагинацией"""
    cards = Card.objects.filter(user=request.user).order_by('word')

    # Пагинация - 20 карточек на страницу
    paginator = Paginator(cards, 20)
    page = request.GET.get('page')
    view_type = request.GET.get('view', 'list')  # По умолчанию список

    try:
        cards = paginator.page(page)
    except PageNotAnInteger:
        cards = paginator.page(1)
    except EmptyPage:
        cards = paginator.page(paginator.num_pages)

    context = {
        'cards': cards,
        'view_type': view_type,
        'is_paginated': True,
        'page_obj': cards  # Для совместимости с шаблоном
    }
    return render(request, 'cards/card_list.html', context)


@login_required
def add_card(request):
    """Представление для добавления новой карточки."""
    if request.method == 'POST':
        form = CardForm(request.POST)
        if form.is_valid():
            new_card = form.save(commit=False)
            new_card.user = request.user
            new_card.save()
            return redirect('card_list')
    else:
        form = CardForm()
    return render(request, 'cards/add_card.html', {'form': form})


@login_required
def edit_card(request, card_id):
    """Представление для редактирования существующей карточки."""
    card = get_object_or_404(Card, id=card_id, user=request.user)
    if request.method == 'POST':
        form = CardForm(request.POST, instance=card)
        if form.is_valid():
            form.save()
            return redirect('card_list')
    else:
        form = CardForm(instance=card)
    return render(request, 'cards/edit_card.html', {'form': form, 'card': card})


@login_required
def delete_card(request, card_id):
    """Представление для удаления карточки."""
    card = get_object_or_404(Card, id=card_id, user=request.user)
    if request.method == 'POST':
        card.delete()
        return redirect('card_list')
    return render(request, 'cards/confirm_delete.html', {'card': card})
###

@login_required
def toggle_reverse(request, card_id):
    """Быстрое переключение направления перевода карточки"""
    card = get_object_or_404(Card, id=card_id, user=request.user)

    if request.method == 'POST':
        # Используем метод модели для переключения
        new_mode = card.toggle_reverse_mode()

        messages.success(request,
                         f'Режим изменен: {"перевод → слово" if new_mode else "слово → перевод"}')

        # РЕДИРЕКТ НА СТРАНИЦУ ПОВТОРЕНИЯ ТЕКУЩЕЙ КАРТОЧКИ!
        return redirect('review_card', card_id=card_id)

    else:
        # Для GET запросов - тоже на страницу повторения
        return redirect('review_card', card_id=card_id)

###
@login_required
def review_card(request, card_id):
    """Обработка повторения карточки по алгоритму SM-2."""
    card = get_object_or_404(Card, id=card_id, user=request.user)

    # Используем методы модели для определения отображаемого слова и направления
    word_to_show = card.get_display_word()
    direction = card.get_review_direction()

    if request.method == 'POST':
        quality = request.POST.get('answer')

        # Используем новый метод модели для обновления
        card.update_after_review(quality)
        return redirect('todays_cards')

    # ПЕРЕДАЕМ ДАННЫЕ В ШАБЛОН
    context = {
        'card': card,
        'word_to_show': word_to_show,
        'direction': direction
    }

    return render(request, 'cards/review_card.html', context)


@login_required
def todays_cards(request):
    """Показывает карточки для повторения на сегодня."""
    today = timezone.now().date()
    cards_to_review = Card.objects.filter(
        user=request.user,
        repetition_date__lte=today,
        is_learned=False
    ).order_by('repetition_date')

    return render(request, 'cards/todays_cards.html', {'cards': cards_to_review})


@login_required
def link_telegram_account(request):
    """Генерирует код привязки Telegram аккаунта"""
    # Удаляем старые коды пользователя
    TelegramLinkCode.objects.filter(user=request.user).delete()

    # Генерируем уникальный код
    link_code = secrets.token_hex(4).upper()

    # Сохраняем код в базу данных
    TelegramLinkCode.objects.create(
        user=request.user,
        code=link_code
    )

    # Автоматически получаем username бота
    from bots.utils import get_cached_bot_username
    bot_username = get_cached_bot_username()

    return render(request, 'cards/link_telegram.html', {
        'link_code': link_code,
        'bot_username': bot_username
    })


def speak_word(request, word):
    """Генерирует и возвращает аудиофайл с произношением слова"""
    try:
        # Создаем временный файл
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
            # Генерируем аудио с помощью gTTS
            tts = gTTS(text=word, lang='en', slow=False)
            tts.save(tmp_file.name)

            # Возвращаем аудиофайл как ответ
            response = FileResponse(open(tmp_file.name, 'rb'), content_type='audio/mpeg')
            response['Content-Disposition'] = f'attachment; filename="{word}_pronunciation.mp3"'
            return response

    except Exception as e:
        # В случае ошибки возвращаем пустой ответ
        return HttpResponse(status=500)


def register(request):
    """Регистрация нового пользователя"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()

            # Создаем профиль для пользователя
            Profile.objects.create(user=user)

            # Автоматически входим под новым пользователем
            login(request, user)
            return redirect('card_list')  # Перенаправляем на список карточек
    else:
        form = UserCreationForm()

    return render(request, 'registration/register.html', {'form': form})


###
class MatchingGameView(LoginRequiredMixin, TemplateView):
    """Представление для игры в сопоставление слов и переводов"""
    template_name = 'cards/matching_game.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Получаем карточки для повторения сегодня
        today = timezone.now().date()
        cards = Card.objects.filter(
            user=self.request.user,
            repetition_date__lte=today,
            is_learned=False
        )[:8]  # Берем до 8 карточек для игры

        if len(cards) >= 4:  # Минимум 4 карточки для игры
            # Создаем пары: слово - перевод
            word_translation_pairs = []
            for card in cards:
                word_translation_pairs.append({
                    'id': card.id,
                    'type': 'word',
                    'content': card.word,
                    'transcription': card.transcription,
                    'match_id': f'trans_{card.id}'
                })
                word_translation_pairs.append({
                    'id': f'trans_{card.id}',
                    'type': 'translation',
                    'content': card.translation,
                    'match_id': card.id
                })

            # Перемешиваем карточки
            random.shuffle(word_translation_pairs)

            context['game_cards'] = word_translation_pairs
            context['can_play'] = True
        else:
            context['can_play'] = False
            context['message'] = "Недостаточно слов для игры. Добавьте больше карточек!"

        return context

## Реализуем Экспорт

@login_required
def export_cards(request):
    """Экспорт карточек в CSV или JSON"""
    format_type = request.GET.get('format', 'csv')
    cards = Card.objects.filter(user=request.user)

    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="my_cards.csv"'

        writer = csv.writer(response)
        writer.writerow(['word', 'transcription', 'translation', 'example_usage', 'difficulty', 'reverse_translation'])

        for card in cards:
            writer.writerow([
                card.word,
                card.transcription or '',
                card.translation,
                card.example_usage or '',
                card.difficulty,
                'да' if card.reverse_translation else 'нет'
            ])

    elif format_type == 'json':
        response = HttpResponse(content_type='application/json')
        response['Content-Disposition'] = 'attachment; filename="my_cards.json"'

        cards_data = []
        for card in cards:
            cards_data.append({
                'word': card.word,
                'transcription': card.transcription,
                'translation': card.translation,
                'example_usage': card.example_usage,
                'difficulty': card.difficulty,
                'reverse_translation': card.reverse_translation
            })

        json.dump(cards_data, response, ensure_ascii=False, indent=2)

    return response


@login_required
def download_template(request):
    """Скачать шаблон для импорта"""
    format_type = request.GET.get('format', 'csv')

    if format_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="template.csv"'

        writer = csv.writer(response)
        writer.writerow(['word', 'transcription', 'translation', 'example_usage', 'difficulty', 'reverse_translation'])
        writer.writerow(['apple', '[ˈæp.əl]', 'яблоко', 'I eat an apple every day', 'beginner', 'нет'])
        writer.writerow(['book', '[bʊk]', 'книга', 'I read a book', 'beginner', 'да'])

    return response

## Реализуем Импорт

@login_required
def import_cards(request):
    """Импорт карточек из файла"""
    if request.method == 'POST':
        form = ImportForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                file = form.cleaned_data['file']
                format_type = form.cleaned_data['format']
                conflict_resolution = form.cleaned_data['conflict_resolution']

                imported_count = 0
                skipped_count = 0

                if format_type == 'csv':
                    imported_count, skipped_count = import_from_csv(
                        file, request.user, conflict_resolution
                    )
                elif format_type == 'json':
                    imported_count, skipped_count = import_from_json(
                        file, request.user, conflict_resolution
                    )

                messages.success(
                    request,
                    f'Импорт завершен! Добавлено: {imported_count}, Пропущено: {skipped_count}'
                )
                return redirect('card_list')

            except Exception as e:
                messages.error(request, f'Ошибка импорта: {str(e)}')
    else:
        form = ImportForm()

    return render(request, 'cards/import_cards.html', {'form': form})


def import_from_csv(file, user, conflict_resolution):
    """Импорт из CSV файла"""
    imported_count = 0
    skipped_count = 0

    decoded_file = TextIOWrapper(file.file, encoding='utf-8')
    reader = csv.DictReader(decoded_file)

    for row in reader:
        # Пропускаем пустые строки
        if not row.get('word') or not row.get('translation'):
            skipped_count += 1
            continue

        # Обрабатываем конфликты
        if conflict_resolution == 'skip':
            if Card.objects.filter(user=user, word=row['word'], translation=row['translation']).exists():
                skipped_count += 1
                continue

        # Создаем карточку
        Card.objects.create(
            user=user,
            word=row['word'].strip(),
            transcription=row.get('transcription', '').strip(),
            translation=row['translation'].strip(),
            example_usage=row.get('example_usage', '').strip(),
            difficulty=row.get('difficulty', 'beginner'),
            reverse_translation=row.get('reverse_translation', 'нет').lower() in ['да', 'true', '1', 'yes']
        )
        imported_count += 1

    return imported_count, skipped_count


def import_from_json(file, user, conflict_resolution):
    """Импорт из JSON файла"""
    imported_count = 0
    skipped_count = 0

    data = json.load(file)

    for item in data:
        if not item.get('word') or not item.get('translation'):
            skipped_count += 1
            continue

        if conflict_resolution == 'skip':
            if Card.objects.filter(user=user, word=item['word'], translation=item['translation']).exists():
                skipped_count += 1
                continue

        Card.objects.create(
            user=user,
            word=item['word'].strip(),
            transcription=item.get('transcription', '').strip(),
            translation=item['translation'].strip(),
            example_usage=item.get('example_usage', '').strip(),
            difficulty=item.get('difficulty', 'beginner'),
            reverse_translation=item.get('reverse_translation', False)
        )
        imported_count += 1

    return imported_count, skipped_count
