from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
import math  # Добавлен импорт math


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    telegram_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Telegram ID'
    )

    # Новое поле для настройки реверса по умолчанию
    default_reverse_mode = models.BooleanField(
        default=False,
        verbose_name='Режим обратного перевода по умолчанию',
        help_text='По умолчанию показывать перевод -> слово вместо слова -> перевод'
    )

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return f'Профиль {self.user.username}'

    def link_telegram(self, telegram_id):
        self.telegram_id = telegram_id
        self.save()

    def has_telegram(self):
        return bool(self.telegram_id)


class Card(models.Model):
    DIFFICULTY_LEVELS = [
        ('beginner', 'Начальный'),
        ('intermediate', 'Средний'),
        ('advanced', 'Продвинутый'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    word = models.CharField(max_length=100, verbose_name='Иностранное слово')
    translation = models.CharField(max_length=100, verbose_name='Перевод')
    example_usage = models.TextField(blank=True, null=True, verbose_name='Пример использования')
    note = models.TextField(blank=True, null=True, verbose_name='Примечание')

    difficulty = models.CharField(
        max_length=15,
        choices=DIFFICULTY_LEVELS,
        default='beginner',
        verbose_name='Уровень сложности'
    )

    repetition_interval = models.IntegerField(default=1, verbose_name='Интервал повторения (дни)')
    repetition_date = models.DateField(default=timezone.now, verbose_name='Дата следующего повторения')
    ease_factor = models.FloatField(default=2.5, verbose_name='Коэффициент легкости')
    repetition_count = models.IntegerField(default=0, verbose_name='Количество повторений')
    is_learned = models.BooleanField(default=False, verbose_name='Изучено')

    reverse_translation = models.BooleanField(
        default=False,
        verbose_name='Обратный перевод',
        help_text='Показывать перевод -> слово вместо слова -> перевод'
    )

    transcription = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Транскрипция',
        help_text='Фонетическая транскрипция слова (необязательно)'
    )

    last_reviewed = models.DateField(
        null=True,
        blank=True,
        verbose_name='Дата последнего повторения'
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        ordering = ['repetition_date']
        verbose_name = 'Карточка'
        verbose_name_plural = 'Карточки'

    def __str__(self):
        return f"{self.word} - {self.translation}"

    def get_absolute_url(self):
        return reverse('card_detail', kwargs={'pk': self.pk})

    def get_display_word(self, reverse_mode=None):
        """Возвращает слово для отображения в зависимости от режима"""
        if reverse_mode is None:
            reverse_mode = self.reverse_translation
        return self.translation if reverse_mode else self.word

    def get_display_translation(self, reverse_mode=None):
        """Возвращает перевод для отображения в зависимости от режима"""
        if reverse_mode is None:
            reverse_mode = self.reverse_translation
        return self.word if reverse_mode else self.translation

    def get_review_direction(self):
        """Возвращает направление повторения для шаблона"""
        return "reverse" if self.reverse_translation else "forward"

    def toggle_reverse_mode(self):
        """Переключает режим обратного перевода"""
        self.reverse_translation = not self.reverse_translation
        self.save()
        return self.reverse_translation

    def update_after_review(self, quality):
        """Обновляет карточку после повторения с учетом качества"""
        quality_map = {'hard': 0, 'good': 3, 'easy': 5}
        q = quality_map.get(quality, 3)

        # АЛГОРИТМ SM-2
        if q < 3:
            self.repetition_interval = 1
            self.repetition_count = 0
        else:
            if self.repetition_count == 0:
                self.repetition_interval = 1
            elif self.repetition_count == 1:
                self.repetition_interval = 6
            else:
                self.repetition_interval = max(1, math.ceil(
                    self.repetition_interval * self.ease_factor
                ))

            self.ease_factor = max(1.3, self.ease_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))

        if q >= 3:
            self.repetition_count += 1

        self.repetition_date = timezone.now().date() + timezone.timedelta(days=self.repetition_interval)
        self.is_learned = self.repetition_interval > 30
        self.last_reviewed = timezone.now().date()
        self.save()

    def update_after_game(self, is_correct: bool):
        """Обновляет статистику карточки после игры"""
        if is_correct:
            self.repetition_count += 1
            self.repetition_interval = self.repetition_interval * 2
        else:
            self.repetition_interval = max(1, self.repetition_interval // 2)

        if self.repetition_interval >= 30:
            self.is_learned = True

        self.repetition_date = timezone.now().date() + timezone.timedelta(days=self.repetition_interval)
        self.last_reviewed = timezone.now().date()
        self.save()


class TelegramLinkCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    code = models.CharField(max_length=8, verbose_name='Код привязки')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создан')
    is_used = models.BooleanField(default=False, verbose_name='Использован')

    class Meta:
        verbose_name = "Код привязки Telegram"
        verbose_name_plural = "Коды привязки Telegram"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.code} ({'использован' if self.is_used else 'активен'})"

    def is_valid(self):
        from django.utils import timezone
        from datetime import timedelta
        return (timezone.now() - self.created_at) < timedelta(minutes=10) and not self.is_used