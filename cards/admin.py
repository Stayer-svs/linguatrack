from django.contrib import admin
from .models import Card, TelegramLinkCode, Profile


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = [
        'word',
        'translation',
        'transcription',  # ДОБАВЛЕНО
        'user',
        'difficulty',
        'repetition_date',
        'is_learned'
    ]
    list_filter = [
        'difficulty',
        'is_learned',
        'reverse_translation',  # ДОБАВЛЕНО
        'repetition_date',
        'created_at'
    ]
    search_fields = [
        'word',
        'translation',
        'transcription',  # ДОБАВЛЕНО
        'user__username'
    ]
    list_editable = ['difficulty', 'is_learned']
    list_per_page = 20

    fieldsets = (
        (None, {
            'fields': (
                'user',
                'word',
                'transcription',  # ДОБАВЛЕНО
                'translation',
                'example_usage',
                'note'
            )
        }),
        ('Настройки изучения', {
            'fields': (
                'difficulty',
                'reverse_translation'
            )
        }),
        ('Интервальное повторение', {
            'fields': (
                'repetition_interval',
                'repetition_date',
                'ease_factor',
                'repetition_count',
                'is_learned'
            ),
            'classes': ('collapse',)
        }),
        ('Системная информация', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ['created_at', 'updated_at']

    # ДОБАВИТЬ ЭТИ СТРОЧКИ:
    actions = ['mark_as_learned', 'reset_intervals', 'export_cards']

    def mark_as_learned(self, request, queryset):
        """Пометить выбранные карточки как изученные"""
        updated = queryset.update(is_learned=True, repetition_interval=30)
        self.message_user(request, f"{updated} карточек помечено как изученные")

    mark_as_learned.short_description = "Пометить как изученные"

    def reset_intervals(self, request, queryset):
        """Сбросить интервалы повторения"""
        from django.utils import timezone  # ← ДОБАВИТЬ ИМПОРТ
        today = timezone.now().date()
        updated = queryset.update(
            repetition_interval=1,
            repetition_count=0,
            is_learned=False,
            repetition_date=today  # ← ДОБАВИТЬ ОБНОВЛЕНИЕ ДАТЫ
        )
        self.message_user(request, f"Интервалы сброшены для {updated} карточек")



@admin.register(TelegramLinkCode)
class TelegramLinkCodeAdmin(admin.ModelAdmin):
    list_display = ['user', 'code', 'created_at', 'is_used']
    list_filter = ['is_used', 'created_at']  # Только простые поля

    search_fields = ['user__username', 'code']
    readonly_fields = ['created_at']

class DifficultyFilter(admin.SimpleListFilter):
    """Фильтр по уровню сложности"""
    title = 'Уровень сложности'
    parameter_name = 'difficulty'

    def lookups(self, request, model_admin):
        return Card.DIFFICULTY_LEVELS

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(difficulty=self.value())

class LearnedFilter(admin.SimpleListFilter):
    """Фильтр по статусу изучения"""
    title = 'Статус изучения'
    parameter_name = 'is_learned'

    def lookups(self, request, model_admin):
        return [
            ('learned', 'Изученные'),
            ('not_learned', 'Не изученные'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'learned':
            return queryset.filter(is_learned=True)
        elif self.value() == 'not_learned':
            return queryset.filter(is_learned=False)





@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'telegram_id', 'has_telegram']
    search_fields = ['user__username', 'telegram_id']

    def has_telegram(self, obj):
        return bool(obj.telegram_id)

    has_telegram.boolean = True
    has_telegram.short_description = 'Telegram привязан'