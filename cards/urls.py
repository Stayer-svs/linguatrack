from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.urls import path
from .views import MatchingGameView  # Импортируем наш новый класс


urlpatterns = [
    path('', views.card_list, name='card_list'),  # http://127.0.0.1:8000/cards/
    path('add/', views.add_card, name='add_card'),  # http://127.0.0.1:8000/cards/add/
    path('edit/<int:card_id>/', views.edit_card, name='edit_card'),  # http://127.0.0.1:8000/cards/edit/1/
    path('delete/<int:card_id>/', views.delete_card, name='delete_card'),  # http://127.0.0.1:8000/cards/delete/1/
    path('review/<int:card_id>/', views.review_card, name='review_card'),  # http://127.0.0.1:8000/cards/review/1/
    path('today/', views.todays_cards, name='todays_cards'),  # http://127.0.0.1:8000/cards/today/
    path('speak/<str:word>/', views.speak_word, name='speak_word'),  # http://127.0.0.1:8000/cards/speak/hello/
    path('link-telegram/', views.link_telegram_account, name='link_telegram'),
    path('accounts/register/', views.register, name='register'),  # ДОБАВИТЬ ЭТУ СТРОЧКУ
    path('accounts/login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('matching-game/', MatchingGameView.as_view(), name='matching_game'),
    path('card/<int:card_id>/toggle-reverse/', views.toggle_reverse, name='toggle_reverse'),
    path('export/', views.export_cards, name='export_cards'),
    path('import/', views.import_cards, name='import_cards'),
    path('download-template/', views.download_template, name='download_template'),

]