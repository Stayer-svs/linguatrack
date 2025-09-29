from django import forms
from django.core.exceptions import ValidationError

class ImportForm(forms.Form):
    file = forms.FileField(
        label='Файл для импорта',
        help_text='Поддерживаются CSV и JSON форматы'
    )
    format = forms.ChoiceField(
        choices=[('csv', 'CSV'), ('json', 'JSON')],
        label='Формат файла',
        widget=forms.RadioSelect
    )
    conflict_resolution = forms.ChoiceField(
        choices=[
            ('skip', 'Пропускать дубликаты'),
            ('update', 'Обновлять существующие'),
            ('replace', 'Заменять все')
        ],
        label='При конфликте',
        initial='skip'
    )

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            if not file.name.endswith(('.csv', '.json')):
                raise ValidationError('Поддерживаются только CSV и JSON файлы')
            if file.size > 5 * 1024 * 1024:  # 5MB
                raise ValidationError('Файл слишком большой (макс. 5MB)')
        return file