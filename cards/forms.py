from django import forms
from django.core.exceptions import ValidationError
from .models import Card
import html  # Для защиты от XSS


class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = [
            'word',
            'transcription',
            'translation',
            'example_usage',
            'difficulty',
            'reverse_translation'
        ]
        widgets = {
            'word': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Напишите слово или фразу'
            }),
            'transcription': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: [ˈæp.əl]'
            }),
            'translation': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите перевод'
            }),
            'example_usage': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Приведите пример использования (необязательно)'
            }),
            'difficulty': forms.Select(attrs={
                'class': 'form-select'
            }),
            'reverse_translation': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        help_texts = {
            'transcription': 'Фонетическая транскрипция (например: [ˈæp.əl])',
            'example_usage': 'Необязательное поле',
        }

    # 🔒 ВАЛИДАЦИЯ ПОЛЕЙ
    def clean_word(self):
        word = self.cleaned_data.get('word')
        if not word:
            raise ValidationError('Слово не может быть пустым')

        # Защита от XSS - экранируем HTML
        word = html.escape(word.strip())

        # Проверка длины
        if len(word) > 100:
            raise ValidationError('Слово не может быть длиннее 100 символов')

        return word

    def clean_translation(self):
        translation = self.cleaned_data.get('translation')
        if not translation:
            raise ValidationError('Перевод не может быть пустым')

        # Защита от XSS
        translation = html.escape(translation.strip())

        if len(translation) > 100:
            raise ValidationError('Перевод не может быть длиннее 100 символов')

        return translation

    def clean_transcription(self):
        transcription = self.cleaned_data.get('transcription', '')

        # Защита от XSS
        transcription = html.escape(transcription.strip())

        if len(transcription) > 100:
            raise ValidationError('Транскрипция не может быть длиннее 100 символов')

        return transcription

    def clean_example_usage(self):
        example_usage = self.cleaned_data.get('example_usage', '')

        # Защита от XSS
        example_usage = html.escape(example_usage.strip())

        if len(example_usage) > 500:
            raise ValidationError('Пример использования не может быть длиннее 500 символов')

        return example_usage

    # 🔒 ПРОВЕРКА НА УНИКАЛЬНОСТЬ СЛОВА ДЛЯ ПОЛЬЗОВАТЕЛЯ
    def clean(self):
        cleaned_data = super().clean()
        word = cleaned_data.get('word')
        translation = cleaned_data.get('translation')

        if word and translation:
            # Проверяем, что у пользователя нет такой же карточки
            existing_cards = Card.objects.filter(
                user=self.instance.user if self.instance.user else None,
                word=word,
                translation=translation
            )

            # Если это редактирование, исключаем текущую карточку
            if self.instance.pk:
                existing_cards = existing_cards.exclude(pk=self.instance.pk)

            if existing_cards.exists():
                raise ValidationError('У вас уже есть карточка с таким словом и переводом')

        return cleaned_data