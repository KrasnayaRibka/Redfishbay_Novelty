from django.shortcuts import render
from django.http import HttpResponse
from django.apps import apps
from django.template import loader
from .models import Author, Text, UniversalTextWidget, Part, Book, Texttobook, Authortobook
from django.shortcuts import redirect
from .actions import ActionRouter, AjaxActionRouter
from .structure import StructureBuilder
import logging
import json

logger = logging.getLogger('fileLogger')


# Start page
@ActionRouter()
def index(request):
    app_conf = apps.get_app_config('texts')
    if request.META['HTTP_HOST'] == app_conf.root_domain_name:
        return redirect('root')
    template = loader.get_template('texts/main.html')
    context = UniversalTextWidget.get_main_page_context()
    return {
        'context': context,
        'template': template
    }
# Main new page
@ActionRouter()
def main_new(request):
    template = loader.get_template('texts/main_new.html')
    context = UniversalTextWidget.get_main_page_context()
    context['pageType'] = 'main_new'
    return {
        'context': context,
        'template': template
    }

# Page of texts list
@ActionRouter()
def texts(request, author_alias=''):
    template = loader.get_template('texts/texts.html')
    context = Text.texts_list_context(author_alias)
    return {
        'context': context,
        'template': template
    }


# The list of books
@ActionRouter()
def books(request, author_alias=''):
    template = loader.get_template('texts/books.html')
    context = Book.books_context(author_alias)
    return {
        'context': context,
        'template': template
    }


# The single book page
@ActionRouter()
def book(request, alias):
    template = loader.get_template('texts/book.html')
    context = Book.book_context(alias)
    return {
        'context': context,
        'template': template
    }


# The list of authors
@ActionRouter()
def authors(request):
    template = loader.get_template('texts/authors.html')
    context = Author.get_authors_list_context()
    return {
        'context': context,
        'template': template
    }


# The single author page
@ActionRouter()
def author(request, alias):
    template = loader.get_template('texts/author.html')
    context = Author.get_author_context(alias)
    return {
        'context': context,
        'template': template
    }


# The text page
@ActionRouter()
def text(request, alias, part=1):
    template = loader.get_template('texts/text.html')
    context = Text.text_context(alias, part)
    if context is None:
        url = 'texts'
        redirect(url)
    return {
        'context': context,
        'template': template
    }


# The text page in the book
@ActionRouter()
def text_in_book(request, book_alias, text_alias, part=1):
    template = loader.get_template('texts/text_in_book.html')
    context = Book.text_in_book_context(book_alias, text_alias, part)
    return {
        'context': context,
        'template': template
    }


# The search view
@ActionRouter()
def search(request):
    template = loader.get_template('texts/search.html')
    context = UniversalTextWidget.search_context(request)
    return {
        'template': template,
        'context': context
    }


# View method for every Ajax actions
@AjaxActionRouter()
def ajax_action(request):
    return {}


# Structure for Babylon Prize

# Start page
@ActionRouter()
def root(request):
    template = loader.get_template('texts/r_main.html')
    sb = StructureBuilder()
    return {
        'context': sb.root_context('root', request),
        'template': template
    }


# Root Author page
@ActionRouter()
def root_author(request, alias):
    template = loader.get_template('texts/r_author.html')
    sb = StructureBuilder()
    sb.author_alias = alias
    return {
        'context': sb.root_context('root_author', request),
        'template': template
    }


@ActionRouter()
def root_text_part(request, alias, part_id):
    template = loader.get_template('texts/r_part.html')
    sb = StructureBuilder()
    sb.author_alias = alias
    sb.part_id = part_id
    return {
        'context': sb.root_context('root_text_part', request),
        'template': template
    }


@ActionRouter()
def root_text(request, alias, text_alias):
    template = loader.get_template('texts/r_list.html')
    sb = StructureBuilder()
    sb.author_alias = alias
    sb.text_alias = text_alias
    return {
        'context': sb.root_context('root_text', request),
        'template': template
    }
