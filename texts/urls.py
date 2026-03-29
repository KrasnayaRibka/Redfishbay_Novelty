from django.urls import path

from . import views

urlpatterns = [
    # My realtime nowelry structure
    path('', views.index, name='index'),
    path('books/<slug:author_alias>', views.books, name='authors_books'),
    path('books', views.books, name='books'),
    path('book/<slug:alias>/', views.book, name='book'),
    path('book/<slug:book_alias>/<slug:text_alias>/<int:part>', views.text_in_book, name='text_in_book'),
    path('authors', views.authors, name='authors'),
    path('author/<slug:alias>/', views.author, name='author'),
    path('texts/<slug:author_alias>', views.texts, name='authors_texts'),
    path('text/<slug:alias>/<int:part>/', views.text, name='text'),
    path('text/<slug:alias>/', views.text, name='text'),
    path('search', views.search, name='search'),
    path('ajax', views.ajax_action, name='ajax'),
]
