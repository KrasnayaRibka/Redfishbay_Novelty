"""Models for texts app: Author, Text, Part, Book, Texttobook, Authortobook, UniversalTextWidget."""
# pylint: disable=too-many-lines

import logging
import re
import sys
from datetime import datetime
from typing import Optional, cast

from django.apps import apps
from django.contrib.auth.models import User
from django.core import validators
from django.db import models
from django.utils.translation import gettext as _

from images.forms import ImageForm
from images.models import Image
from texts.absract_models import AbstractModel

from .converters import (
    arrange_footnotes,
    clear_all_tags,
    clear_list_node,
    cut_string_by_white_space,
    replace_needs,
)

logger = logging.getLogger('fileLogger')
# formats
text_link_format = '/text/{0}/{1}/'
text_part_in_book_link_format = '/book/{0}/{1}/{2}'
widget_title_format = '{0} | {1}'


# Universal update image method
def update_image(request, instance):
    """Update or create image for a model instance from request FILES and POST data."""
    if 'image' in request.FILES:
        image = instance.image
        if not image:
            image = Image()
            instance.image = image
        if 'image_title' in request.POST:
            image.title = request.POST['image_title']
        if 'image_description' in request.POST:
            image.description = request.POST['image_description']
        image.order = 0  # type: ignore[assignment]
        image_form = ImageForm({
            'title': image.title,
            'description': image.description,
            'order': image.order
        }, {
            'image': request.FILES['image']
        }, instance=image)
        if image_form.is_valid():
            image.save()
        else:
            logger.error('Image data is invalid!!! errors' + str(image_form.errors))
    else:
        logger.info('Image data is absent!!!')


class Author(AbstractModel):
    """Author model: person with name, about, link to user and image; has texts and books."""

    authors = None

    # Attributes
    first_name = models.CharField(max_length=64, blank=True, null=True)
    middle_name = models.CharField(max_length=64, blank=True, null=True)
    last_name = models.CharField(max_length=64, blank=False)
    email = models.CharField(max_length=64, blank=True, validators=[validators.validate_email])
    created = models.DateTimeField(auto_created=True)
    updated = models.DateTimeField(auto_now=True)
    order = models.PositiveIntegerField()
    alias = models.CharField(max_length=64, blank=False, null=False, unique=True)
    description = models.CharField(max_length=1024, blank=True, null=True)
    about = models.TextField(blank=True, null=True)
    keywords = models.CharField(max_length=512, blank=True, null=True)
    type = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    editor = models.PositiveIntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]

    # Relations
    books = models.ManyToManyField(
        'Book',
        through='Authortobook',
        through_fields=('author', 'book'),
    )
    user = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        blank=True,
        db_column='user_connection',
        null=True,
        related_name="authors",
        related_query_name="author",

    )
    image = models.ForeignKey(
        'images.Image',
        on_delete=models.SET_NULL,
        related_name="authors",
        related_query_name="author",
        blank=True,
        null=True
    )

    @property
    def about_preview(self):
        """Short preview of about text, cut by configured length."""
        result = self.about
        if result:
            widget_cls = getattr(sys.modules[__name__], 'UniversalTextWidget')
            ctl = widget_cls.get_cut_str_len()
            result = cut_string_by_white_space(result, ctl)
        return result

    @property
    def full_name(self) -> str:
        """First and last name combined."""
        first = str(self.first_name or "")
        last = str(self.last_name or "")
        return (first + " " + last).strip()

    @property
    def min_data(self):
        """Minimal author data as JSON (id, full_name, first_name, last_name, alias)."""
        fl = ['id', 'full_name', 'first_name', 'last_name', 'alias']
        return self.some_fields_to_json(fl)

    @property
    def authors_list(self):
        """QuerySet of all authors with type=0."""
        if self.authors is None:
            self.authors = Author.objects.filter(type=0)  # type: ignore[attr-defined]  # pylint: disable=no-member
        return self.authors

    @property
    def author_list_min_data(self):
        """All authors as values list: id, order, first_name, last_name."""
        return Author.objects.all().values('id', 'order', 'first_name', 'last_name')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def author_list_min_json_data(self):
        """Author list minimal data as JSON string."""
        amd = self.author_list_min_data
        return self.query_set_to_json(amd)

    @property
    def texts_list(self):
        """Texts of this author (excluding root text), ordered by order."""
        t_conf = self.get_app_config()
        return self.texts.all().exclude(role=t_conf.rootTextRole).order_by('order')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def link(self):
        """URL path for author page."""
        return '/author/' + str(self.alias or '') + '/'

    @property
    def stared_video(self):
        """List of stared video parts from all author texts."""
        stared_video = []
        all_texts = self.texts.all()  # type: ignore[attr-defined]  # pylint: disable=no-member
        for text in all_texts:
            video_parts = text.parts.exclude(video__isnull=True).exclude(video='').filter(stared=1)
            for video in video_parts.iterator():
                stared_video.append(video)
        return stared_video

    @property
    def statements(self):
        """List of statement parts from author texts (statements role)."""
        result = []
        sa = Part.get_app_config().statementsRole
        statements = self.texts.filter(role=sa)  # type: ignore[attr-defined]  # pylint: disable=no-member
        for st in statements.iterator():
            sp = st.parts
            for part in sp.iterator():
                result.append(part)
        return result

    @property
    def root_text(self):
        """Root text for this author; creates one if missing."""
        t_conf = self.get_app_config()
        if self.texts.filter(role=t_conf.rootTextRole).exists():  # type: ignore[attr-defined]  # pylint: disable=no-member
            return self.texts.get(role=t_conf.rootTextRole)  # type: ignore[attr-defined]  # pylint: disable=no-member
        return self.create_root_text()

    def create_root_text(self):
        """Create and save the base root text for the author details page."""
        t_conf = self.get_app_config()
        bt = Text()
        bt.alias = t_conf.root_text_alias + str(self.alias)
        bt.title = self.full_name + ' ' + _('details')
        bt.order = 0  # type: ignore[assignment]
        bt.description = ''  # type: ignore[assignment]
        bt.type = t_conf.structure_text_type
        bt.role = t_conf.rootTextRole
        bt.author = self
        bt.save()
        return bt

    @staticmethod
    def get_authors_list_context() -> dict:
        """Build context dict for authors list page."""
        author = Author()
        return {
            'authors': author.authors_list,
            'authorsCount': author.authors_list.count(),
            'pageType': 'authors'
        }

    @staticmethod
    def get_author_context(alias: str) -> dict:
        """Build context dict for single author page by alias."""
        return {
            'author': Author.objects.get(alias=alias),  # type: ignore[attr-defined]  # pylint: disable=no-member
            'pageType': 'author'
        }

    def bind_user(self, request, need_save=False):
        """Set user from request POST and optionally save."""
        if request.POST['user']:
            uid = int(request.POST['user'])
            user = User.objects.get(pk=uid)
            if user:
                self.user = user
        if need_save:
            self.save()

    def __str__(self):
        """Last name and first name."""
        ln = self.last_name
        fn = ''
        if self.first_name:
            fn = self.first_name

        return '{0} {1}'.format(ln, fn)

    @staticmethod
    def search_by_phrase(phrase):
        """Return list of authors matching phrase in about, first/middle/last name."""
        result = []
        sr = Author.objects.filter(about__icontains=phrase)  # type: ignore[attr-defined]  # pylint: disable=no-member
        result = Author.append_qs_to_list(sr, result)
        pl = phrase.split()
        for p in pl:
            sr = Author.objects.filter(first_name__icontains=p)  # type: ignore[attr-defined]  # pylint: disable=no-member
            result = Book.append_qs_to_list(sr, result)
            sr = Author.objects.filter(last_name__icontains=p)  # type: ignore[attr-defined]  # pylint: disable=no-member
            result = Book.append_qs_to_list(sr, result)
            sr = Author.objects.filter(middle_name__icontains=p)  # type: ignore[attr-defined]  # pylint: disable=no-member
            result = Author.append_qs_to_list(sr, result)
        return result


class Text(AbstractModel):
    """Text model: title, parts, author, optional image; can belong to books via Texttobook."""

    textParts = None
    order_in_book = 0

    # Attributes

    title = models.CharField(max_length=512)
    about = models.TextField(blank=True, null=True)
    description = models.CharField(max_length=1024, blank=True, null=True)
    created = models.DateTimeField(auto_created=True)
    updated = models.DateTimeField(auto_now=True)
    order = models.PositiveIntegerField()
    alias = models.CharField(max_length=512, unique=True, blank=False, null=False)
    keywords = models.CharField(max_length=512, blank=True, null=True)
    source = models.CharField(max_length=2048, blank=True, null=True)
    in_progress = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    stared = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    type = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    role = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    lang = models.CharField(max_length=6, blank=True, null=True)

    # Relations
    author = models.ForeignKey(
        Author,
        on_delete=models.CASCADE,
        related_name="texts",
        related_query_name="text",
        blank=False,
    )
    image = models.ForeignKey(
        Image,
        on_delete=models.SET_NULL,
        related_name="texts",
        related_query_name="text",
        blank=True,
        null=True
    )

    books = models.ManyToManyField(
        'Book',
        through='Texttobook',
        through_fields=('text', 'book'),
    )
    tags = models.ManyToManyField(
        'Tag',
        through='Texttotag',
        through_fields=('text', 'tag'),
    )

    # Properties

    @property
    def clear_title(self):
        """Title with HTML tags stripped."""
        return clear_all_tags(self.title)

    @property
    def text_parts_list(self):
        """Parts of this text as values (id, order, title), ordered by order."""
        return self.parts.all().order_by('order').values('id', 'order', 'title').order_by('order')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def text_full_parts_list(self):
        """All parts of this text ordered by order."""
        return self.parts.all().order_by('order')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def from_the_books(self):
        """Books containing this text as values (id, order, title, alias)."""
        return self.books.all().values('id', 'order', 'title', 'alias').order_by('order')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def first_book(self):
        """First book (by order) that contains this text."""
        return self.books.first()  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def parts_count(self) -> int:
        """Number of parts in this text."""
        return self.text_parts_list.count()  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def preview_content(self):
        """Short preview from stared or first part content, cut by configured length."""
        result = ''
        part = self.parts.filter(stared=1).first()  # type: ignore[attr-defined]  # pylint: disable=no-member
        if not part:
            part = self.parts.order_by('order').first()  # type: ignore[attr-defined]  # pylint: disable=no-member
        if part:
            result = part.title + part.content
            widget_cls = getattr(sys.modules[__name__], 'UniversalTextWidget')
            ctl = widget_cls.get_cut_str_len()
            result = cut_string_by_white_space(result, ctl)
        return result

    @property
    def link(self):
        """URL path for text page."""
        return '/text/' + str(self.alias or '') + '/'

    # Static methods

    @staticmethod
    def text_context(alias: str, part: int) -> Optional[dict]:
        """Build context dict for text view: text, part, neighbors, part number/count."""
        current_text = Text.objects.get(alias=alias)  # pylint: disable=no-member  # type: ignore[attr-defined]
        if not current_text:
            return None
        if current_text.parts_count:
            current_part = current_text.current_part(part)
            neighbors = Text.get_neighbors_in_pool(current_text.text_parts_list,
                                                   current_part,
                                                   'index'),
        else:
            current_part = Part()
            neighbors = Text.get_empty_neighbors()
        # logger.info('Text neighbors::' + str(neighbors))
        if 'len' not in neighbors:
            neighbors = neighbors[0]  # type: ignore[index]
        context = {
            'text': current_text,
            'part': current_part,
            'partNumber': part,
            'partsCount': current_text.parts_count,
            'neighbors': neighbors,
            'pageType': 'text',
        }
        return context

    @staticmethod
    def texts_list_context(author_alias='') -> dict:
        """Build context for texts list page, optionally filtered by author alias."""
        auth = None
        if author_alias == '':
            texts_list = Text.objects.all().order_by('updated')  # type: ignore[attr-defined]  # pylint: disable=no-member
        else:
            auth = Author.objects.get(alias=author_alias)  # type: ignore[attr-defined]  # pylint: disable=no-member
            texts_list = auth.texts.all().order_by('-order')  # type: ignore[attr-defined]  # pylint: disable=no-member

        context = {
            'author': auth,
            'textsList': texts_list,
            'pageType': 'texts',
            'all_tags': Tag.get_all_tags(),
        }
        return context

    @staticmethod
    def text_in_book_context(book_alias: str, text_alias: str, part: int = 1) -> dict:
        """Build context for text-in-book view; delegates to Book.text_in_book_context."""
        return Book.text_in_book_context(book_alias=book_alias, text_alias=text_alias, part=part)  # type: ignore[attr-defined]

    def bind_author(self, request, need_save=False):
        """Set author from request POST and optionally save."""
        if request.POST['author']:
            aid = int(request.POST['author'])
            author = Author.objects.get(pk=aid)  # type: ignore[attr-defined]  # pylint: disable=no-member
            if author:
                self.author = author
        if need_save:
            self.save()

    def current_part(self, num: int):
        """Return part by 1-based index."""
        tpl = self.text_parts_list
        tpl = tpl.values_list('id', flat=True)
        current_id = tpl[num - 1]
        return self.parts.get(id=current_id)  # type: ignore[attr-defined]  # pylint: disable=no-member

    def before_delete(self):
        """Delete linked image and all parts before deleting text."""
        if self.image:
            self.image.delete()  # type: ignore[attr-defined]  # pylint: disable=no-member
        pl = self.parts.all()  # type: ignore[attr-defined]  # pylint: disable=no-member
        for p in pl:
            pl.delete()
        return True

    @property
    def min_data(self):
        """Minimal text data as JSON (id, title, alias)."""
        fl = ['id', 'title', 'alias']
        return self.some_fields_to_json(fl)

    def get_part_number(self, part):
        """Return 1-based index of part in this text's ordered parts."""
        pid = part.id
        parts = list(self.parts.order_by('order').values_list('id', flat=True))  # type: ignore[attr-defined]  # pylint: disable=no-member
        index = parts.index(pid) + 1
        return index

    @staticmethod
    def get_stared():
        """Return list of stared texts (type=0)."""
        result = []
        ft = Text.objects.filter(stared=1)  # type: ignore[attr-defined]  # pylint: disable=no-member
        for t in ft.iterator():
            if t.type == 0:
                result.append(t)
        return result

    # Stringify model
    def __str__(self) -> str:
        """Text title."""
        return str(self.title)

    @staticmethod
    def search_by_phrase(phrase):
        """Return list of texts whose title contains phrase."""
        result = []
        sr = Text.objects.filter(title__icontains=phrase)  # type: ignore[attr-defined]  # pylint: disable=no-member
        result = Text.append_qs_to_list(sr, result)
        return result


class Part(AbstractModel):
    """Part model: fragment of a text (content, title, order), belongs to one Text; optional image."""

    # Attributes
    content = models.TextField(blank=True, null=True)
    quote = models.TextField(blank=True, null=True)
    title = models.CharField(max_length=512)
    created = models.DateTimeField(auto_created=True)
    updated = models.DateTimeField(auto_now=True)
    order = models.IntegerField()
    description = models.CharField(max_length=1024, blank=True, null=True)
    subtitle = models.CharField(max_length=2048, blank=True, null=True)
    name = models.CharField(max_length=2048, blank=True, null=True)
    video = models.CharField(max_length=5000, blank=True, null=True)
    keywords = models.CharField(max_length=512, blank=True, null=True)
    stared = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    editor = models.IntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    # Relations
    text = models.ForeignKey(
        Text,
        on_delete=models.CASCADE,
        related_name="parts",
        related_query_name="part",
        blank=False,
    )

    image = models.ForeignKey(
        'images.Image',
        on_delete=models.SET_NULL,
        related_name="text_parts",
        related_query_name="text_part",
        blank=True,
        null=True
    )

    @property
    def clear_title(self):
        """Title with HTML tags stripped."""
        return clear_all_tags(self.title)

    @property
    def min_data(self):
        """Minimal part data as JSON (id, title)."""
        fl = ['id', 'title']
        return self.some_fields_to_json(fl)

    @property
    def cut_content(self):
        """Content for list view: quote, or content cut/formatted; respects is_cut_restricted."""
        if self.quote:
            return self.quote
        if not self.content:
            return ''
        if self.is_cut_restricted:
            return self.content
        quote = re.search(r'(?<=%%mt)(.+?)(?=mt%%)', str(self.content or ''))
        if quote:
            # return tokenizer_html5lib(quote[0])
            return clear_list_node(quote[0])
        tl = self.get_app_config().text_content_in_list_length
        res = cut_string_by_white_space(self.content, tl)
        return res

    @property
    def clear_content(self):
        """Content with replace_needs and arrange_footnotes applied."""
        cc = self.content
        res = replace_needs(cc)
        res = arrange_footnotes(res)
        return res

    @property
    def is_cut_restricted(self):
        """True if content contains iframe or img (no cutting for list view)."""
        content_str = str(self.content or '')
        if re.search('<iframe', content_str):
            return True
        if re.search('<img', content_str):
            return True
        return False

    @property
    def link(self):
        """URL path for this part (text page)."""
        t = self.text
        pn = t.get_part_number(self)  # type: ignore[attr-defined]
        text_link_format.format(t.alias, str(pn))  # type: ignore[attr-defined]  # pylint: disable=no-member
        return text_link_format.format(t.alias, str(pn))  # type: ignore[attr-defined]

    @property
    def in_book_link(self):
        """URL path for this part in book context, or text link if no book."""
        t = self.text
        b = t.first_book  # type: ignore[attr-defined]
        pn = t.get_part_number(self)  # type: ignore[attr-defined]
        if b:
            return text_part_in_book_link_format.format(b.alias, t.alias, pn)  # type: ignore[attr-defined]
        else:
            return text_link_format.format(t.alias, str(pn))  # type: ignore[attr-defined]

    def __str__(self) -> str:
        """Prefer title, else order, else id."""
        res = str(self.id or '')  # type: ignore[attr-defined]  # pylint: disable=no-member
        if self.order:
            res = str(self.order)
        if self.title:
            res = str(self.title)
        return str(res)

    def before_delete(self):
        """Delete linked image before deleting part."""
        if self.image:
            img: Image = cast(Image, self.image)
            img.delete()  # type: ignore[union-attr]  # pylint: disable=no-member
        return True

    def update_text_part_from_dict(self, dd: dict):
        """Update part from dict, save and return self."""
        self.fill_fields_from_dict(dd)
        self.save()
        return self

    def fill_fields_from_dict(self, dd: dict):
        """Set title, order, content, text from dict; update created/updated timestamps."""
        if 'title' in dd:
            self.title = dd['title']
        if 'order' in dd:
            self.order = dd['order']
        if 'content' in dd:
            self.content = dd['content']
            self.create_description_from_content()
            self.create_keywords_from_content()
        if 'text' in dd:
            self.text = dd['text']
        if not self.created:
            self.created = datetime.now()
        self.updated = datetime.now()

    def create_description_from_content(self):
        """Set description from title + content, truncated to configured length."""
        conf = Part.get_app_config()
        dl = conf.description_length
        self.description = str(self.title or '') + ' ' + str(self.content or '')
        if len(str(self.content or '')) > dl:
            self.description = str(self.content or '')[0:dl]

    def create_keywords_from_content(self):
        """Set keywords from content (placeholder: clears keywords)."""
        self.keywords = ''

    def bind_text(self, request, need_save=False):
        """Set text from request POST and optionally save."""
        if request.POST['text']:
            tid = int(request.POST['text'])
            text = Text.objects.get(pk=tid)  # type: ignore[attr-defined]  # pylint: disable=no-member
            if text:
                self.text = text
        if need_save:
            self.save()

    @staticmethod
    def get_stared():
        """Return list of stared parts (text type=0), ordered by id desc."""
        result = []
        fp = Part.objects.filter(stared=1).order_by('-id')  # type: ignore[attr-defined]  # pylint: disable=no-member
        for p in fp.iterator():
            if p.text.type == 0:
                result.append(p)
        return result

    @staticmethod
    def get_latest(num=0):
        """Return list of latest parts (one per text, type=0), by text updated."""
        result = []
        tt = Text.objects.filter(type=0).order_by('-updated')  # type: ignore[attr-defined]  # pylint: disable=no-member
        for t in tt.iterator():
            p = t.parts.order_by('updated').last()
            result.append(p)
        return result

    @staticmethod
    def search_by_phrase(phrase):
        """Return list of parts matching phrase in content or title."""
        result = []
        sr = Part.objects.filter(content__icontains=phrase)  # type: ignore[attr-defined]  # pylint: disable=no-member
        result = Part.append_qs_to_list(sr, result)
        sr = Part.objects.filter(title__icontains=phrase)  # type: ignore[attr-defined]  # pylint: disable=no-member
        result = Part.append_qs_to_list(sr, result)
        return result


class Book(AbstractModel):
    """Book model: collection of texts and authors; title, alias, optional image."""

    textsList = None
    texts_in_book_list_format = "{0} | {1}"
    # Attributes
    title = models.CharField(max_length=1024)
    description = models.CharField(max_length=1024, blank=True, null=True)
    created = models.DateTimeField(auto_created=True)
    updated = models.DateTimeField(auto_now=True)
    order = models.IntegerField()
    alias = models.CharField(max_length=512, unique=True, blank=False, null=False)
    keywords = models.CharField(max_length=512, blank=True, null=True)
    about = models.TextField(blank=True, null=True)
    editor = models.PositiveIntegerField(default=0, blank=True, null=True)  # type: ignore[assignment]
    lang = models.CharField(max_length=6, blank=True, null=True)

    # Relations
    texts = models.ManyToManyField(
        Text,
        through='Texttobook',
        through_fields=('book', 'text'),
    )
    image = models.ForeignKey(
        'images.Image',
        on_delete=models.SET_NULL,
        related_name="books",
        related_query_name="book",
        blank=True,
        null=True
    )
    authors = models.ManyToManyField(
        Author,
        through='Authortobook',
        through_fields=('book', 'author'),
    )

    # Properties

    @property
    def authors_list(self):
        """Authors of this book as values (last_name, first_name, alias, id)."""
        return self.authors.all().values('last_name', 'first_name', 'alias', 'id')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def author_string(self):
        """Comma-separated author full names."""
        res = ''
        for a in self.authors_list:
            if len(res):
                res += ', '
            res += a['first_name'] + a['last_name']
        return res

    @property
    def available_texts_list(self):
        """List of dicts of texts from all book authors (name, id, order, alias, title)."""
        al = self.authors.all()  # type: ignore[attr-defined]  # pylint: disable=no-member
        can = ''
        res = []
        for auth in al:
            can = auth.full_name
            atl = auth.texts.all()  # type: ignore[attr-defined]  # pylint: disable=no-member
            for t in atl:
                name = self.texts_in_book_list_format.format(t.title, can);
                name = name.replace('<br/>', '')
                co = {
                    'name': name,
                    'id': t.id,
                    'order': t.order,
                    'alias': t.alias,
                    'title': t.title,
                }
                res.append(co)
        return res

    @property
    def json_available_texts_list(self):
        """Available texts list as JSON string."""
        tl = self.available_texts_list
        return self.something_to_json(tl)

    @property
    def json_author_list(self):
        """Authors list as JSON string."""
        al = self.authors_list
        return self.query_set_to_json(al)

    def bind_authors(self, request, need_save=False):
        """Set authors from request POST list and optionally save."""
        aidl = request.POST.getlist('authors')
        logger.info('Book.bind_authors Post_list:: %s to book with id:: %s', str(aidl), getattr(self, 'id', '') or '')
        self.authors.clear()  # type: ignore[attr-defined]  # pylint: disable=no-member
        for aid in aidl:
            ca = Author.objects.get(pk=int(aid))  # type: ignore[attr-defined]  # pylint: disable=no-member
            if ca:
                self.authors.add(ca)  # type: ignore[attr-defined]  # pylint: disable=no-member
                logger.info('Book.bind_authors Author added:: %s to book with id:: %s', ca.full_name, getattr(self, 'id', '') or '')
        if need_save:
            self.save()

    @property
    def texts_list(self):
        """Texts in this book with order_in_book, sorted by order_in_book."""
        if self.textsList is None:
            self.textsList = self.texts.all().values('title', 'alias', 'id', 'order')  # type: ignore[attr-defined]  # pylint: disable=no-member
            self.textsList = self.add_order_in_book_to_texts_set(self.textsList)
            logger.info('Texts list in book:: %s', self.textsList or [])
            self.textsList.sort(key=self.sort_text_list)
        return self.textsList

    @property
    def full_text_list(self):
        """Texts in this book as QuerySet ordered by order."""
        return self.texts.all().order_by('order')  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def link(self):
        """URL path for book page."""
        return '/book/' + str(self.alias or '') + '/'

    def add_order_in_book_to_texts_set(self, tqs):
        """Add order_in_book from Texttobook to each dict in the texts queryset/iterable."""
        result = []
        for t in tqs:
            t = dict(t)
            t['order_in_book'] = 0
            ct = Text.objects.get(pk=t['id'])  # type: ignore[attr-defined]  # pylint: disable=no-member
            ttb = getattr(Texttobook, 'objects').get(book=self, text=ct)
            if ttb:
                t['order_in_book'] = ttb.order  # type: ignore[attr-defined]  # type: ignore[attr-defined]
            result.append(t)
        return result

    @property
    def json_text_list(self):
        """Texts list as JSON string."""
        tl = self.texts_list
        return self.query_set_to_json(tl)

    @property
    def authors_count(self) -> int:
        """Number of authors of this book."""
        return self.authors.all().count()  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def texts_count(self) -> int:
        """Number of texts in this book."""
        return self.texts.all().count()  # type: ignore[attr-defined]  # pylint: disable=no-member

    @property
    def first_text(self):
        """First text in book by order_in_book, or None."""
        if len(self.texts_list):  # type: ignore[attr-defined]  # pylint: disable=no-member
            return self.texts_list[0]
        else:
            return None

    @property
    def about_preview(self):
        """Short preview of about text, cut by configured length."""
        result = self.about
        if result:
            widget_cls = getattr(sys.modules[__name__], 'UniversalTextWidget')
            ctl = UniversalTextWidget.get_cut_str_len()
            result = cut_string_by_white_space(result, ctl)
        return result

    @property
    def min_data(self):
        """Minimal book data as JSON (id, title, alias)."""
        fl = ['id', 'title', 'alias']
        return self.some_fields_to_json(fl)

    # Static_methods

    @staticmethod
    def sort_text_list(e):
        """Sort key for text list by order_in_book."""
        return e['order_in_book']

    @staticmethod
    def books_context(author_alias='') -> dict:
        """Build context for books list page, optionally filtered by author alias."""
        auth = None
        if author_alias == '':
            books_list = Book.objects.all()  # type: ignore[attr-defined]  # pylint: disable=no-member
        else:
            auth = Author.objects.get(alias=author_alias)  # type: ignore[attr-defined]  # pylint: disable=no-member
            books_list = auth.books.all()
        context = {
            'author': auth,
            'booksList': books_list,
            'pageType': 'books',
        }
        return context

    @staticmethod
    def book_context(alias: str) -> dict:
        """Build context for single book page by alias."""
        book = Book.objects.get(alias=alias)  # type: ignore[attr-defined]  # pylint: disable=no-member
        context = {
            'book': book,
            'pageType': 'book',
        }
        return context

    @staticmethod
    def text_in_book_context(book_alias: str, text_alias: str, part: int = 1) -> dict:
        """Build context for text-in-book view: book, text, part, nav links."""
        current_book = Book.objects.get(alias=book_alias)  # type: ignore[attr-defined]  # pylint: disable=no-member
        current_text = Text.objects.get(alias=text_alias)  # type: ignore[attr-defined]  # pylint: disable=no-member
        current_part = current_text.current_part(part)
        context = {
            'book': current_book,
            'text': current_text,
            'part': current_part,
            'partNumber': part,
            'partsCount': current_text.parts_count,
            'navLinks': current_book.get_nav_links(text=current_text, current_part=current_part),
            'pageType': 'text_in_book',
        }
        return context

    @staticmethod
    def search_by_phrase(phrase):
        """Return list of books matching phrase in title or about."""
        result = []
        sr = Book.objects.filter(title__icontains=phrase)  # type: ignore[attr-defined]  # pylint: disable=no-member
        result = Text.append_qs_to_list(sr, result)
        sr = Book.objects.filter(about__icontains=phrase)  # type: ignore[attr-defined]  # pylint: disable=no-member
        result = Book.append_qs_to_list(sr, result)
        pl = phrase.split()
        if len(pl) > 1:
            for p in pl:
                sr = Book.objects.filter(title__icontains=p)  # type: ignore[attr-defined]  # pylint: disable=no-member
                result = Book.append_qs_to_list(sr, result)
        return result

    def before_delete(self):
        """Delete linked image before deleting book."""
        if self.image:
            self.image.delete()  # type: ignore[attr-defined]  # pylint: disable=no-member
        return True

    def get_nav_links(self, text: Text, current_part: Part) -> dict:
        """Build prev/next text and part URL links for text-in-book navigation."""
        result = {
            'pText': '',
            'nText': '',
            'pPart': '',
            'nPart': ''
        }
        book = self
        book_fragment = '/book/' + str(book.alias or '') + '/'
        book_text_fragment = book_fragment + str(text.alias or '') + '/'
        text_neighbors = self.get_neighbors_in_list(self.texts_list, text, self.texts.all(), 'alias')  # type: ignore[attr-defined]
        text_parts_list = text.text_parts_list
        part_neighbors = self.get_neighbors_in_pool(text_parts_list, current_part, 'index')
        if text_neighbors['prev'] != '':
            result['pText'] = book_fragment + text_neighbors['prev'] + '/1'
        if text_neighbors['next'] != '':
            result['nText'] = book_fragment + text_neighbors['next'] + '/1'
        if part_neighbors['prev'] != '':
            result['pPart'] = book_text_fragment + str(part_neighbors['prev'])
        if part_neighbors['next'] != '':
            result['nPart'] = book_text_fragment + str(part_neighbors['next'])
        if part_neighbors['prev'] == '' and text_neighbors['prev'] != '':
            prev_text = book.texts.all().get(alias=text_neighbors['prev'])  # type: ignore[attr-defined]
            result['pPart'] = book_fragment + text_neighbors['prev'] + '/' + str(prev_text.parts.count())
        if part_neighbors['next'] == '' and text_neighbors['next'] != '':
            result['nPart'] = book_fragment + text_neighbors['next'] + '/1'
        return result

    def __str__(self) -> str:
        """Book title."""
        return str(self.title)

    @texts_list.setter
    def texts_list(self, value):
        """Setter for texts_list."""
        self._texts_list = value

    def update_text_list(self, tl):
        """Replace book texts from list of dicts (id, order_in_book); returns result dict."""
        result = {
            'error': '',
            'success': True
        }
        self.texts.all().clear()  # type: ignore[attr-defined]
        for ct in tl:
            cti = int(ct['id'])
            oib = int(ct['order_in_book'])
            ctm = Text.objects.get(pk=cti)  # type: ignore[attr-defined]
            ttb = Texttobook()
            ttb.order = oib  # type: ignore[assignment]
            ttb.text = ctm
            ttb.book = self  # type: ignore[assignment]
            ttb.save()
        return result


class Texttobook(AbstractModel):
    """Through model linking Text and Book with order."""

    # Attributes
    order = models.IntegerField()
    # Relations
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="text_links",
        related_query_name="text_links"
    )
    text = models.ForeignKey(
        Text,
        on_delete=models.CASCADE,
        related_name="book_links",
        related_query_name="book_links"
    )

    def __str__(self):
        """Text and book titles."""
        return '{0} to {1}'.format(self.text.__str__(), self.book.__str__())


class Authortobook(AbstractModel):
    """Through model linking Author and Book with order."""

    # Attributes
    order = models.IntegerField()
    # Relations
    author = models.ForeignKey(
        Author,
        on_delete=models.CASCADE,
        related_name="book_links",
        related_query_name="book_links"
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="author_links",
        related_query_name="author_links"
    )

    def __str__(self):
        """Author and book titles."""
        return '{0} to {1}'.format(self.author.__str__(), self.book.__str__())


class Texttotag(AbstractModel):
    """Through model linking Text and Tag (many-to-many)."""

    # Relations
    tag = models.ForeignKey(
        'Tag',
        on_delete=models.CASCADE,
        related_name="text_links",
        related_query_name="text_links",
    )
    text = models.ForeignKey(
        Text,
        on_delete=models.CASCADE,
        related_name="tag_links",
        related_query_name="tag_links",
    )

    def __str__(self):
        """Text and tag string representation."""
        return '{0} to {1}'.format(self.text.__str__(), self.tag.__str__())


class Tag(AbstractModel):
    """Tag model with string name and alias. Author: Vadim Kalinin <vadimakalin@gmail.com>."""

    # Attributes
    name = models.CharField(max_length=255, blank=False, null=False)
    alias = models.CharField(max_length=255, blank=False, null=False)

    # Relations
    texts = models.ManyToManyField(
        'Text',
        through='Texttotag',
        through_fields=('tag', 'text'),
    )

    def __str__(self) -> str:
        """String representation of tag as 'name:alias'."""
        return f'{self.name}:{self.alias}'

    # CRUD methods
    @classmethod
    def create_tag(cls, name: str, alias: str) -> "Tag":
        """Create and return a new Tag instance."""
        return cls.objects.create(name=name, alias=alias)  # type: ignore[attr-defined]

    @classmethod
    def get_tag(cls, pk: int) -> "Tag":
        """Return Tag instance by primary key."""
        return cls.objects.get(pk=pk)  # type: ignore[attr-defined]

    @classmethod
    def update_tag(cls, pk: int, *, name: Optional[str] = None, alias: Optional[str] = None) -> "Tag":
        """Update Tag fields by primary key and return updated instance."""
        tag = cls.objects.get(pk=pk)  # type: ignore[attr-defined]
        if name is not None:
            tag.name = name
        if alias is not None:
            tag.alias = alias
        tag.save()
        return tag

    @classmethod
    def delete_tag(cls, pk: int) -> None:
        """Delete Tag instance by primary key."""
        tag = cls.objects.get(pk=pk)  # type: ignore[attr-defined]
        tag.delete()

    @classmethod
    def get_all_tags(cls):
        """Return QuerySet with all Tag instances."""
        return cls.objects.all()  # type: ignore[attr-defined]


# Data containers for views

class UniversalTextWidget:
    """Data container for main/search widgets: title, link, preview_text, image, etc."""

    title: str = ''
    part_title: str = ''
    link: str = ''
    author_name: str = ''
    image: None
    image_object: None
    preview_text: str = ''
    text: str = ''
    created: datetime = datetime.now()

    @staticmethod
    def get_main_page_context():
        """Build context for main page: stared parts/texts, latest, main_text."""
        m = None
        stared = []
        latest = []
        stared_parts = Part.get_stared()
        for part in stared_parts:
            w = UniversalTextWidget.convert_text_part_to_widget(part)
            stared.append(w)
        stared_texts = Text.get_stared()
        for text in stared_texts:
            w = UniversalTextWidget.convert_text_to_widget(text)
            stared.append(w)
        lpq = apps.get_app_config('texts').latest_publications_quantity
        latest_parts = Part.get_latest(lpq)
        for part in latest_parts:
            w = UniversalTextWidget.convert_text_part_to_widget(part)
            latest.append(w)
        stared.sort(reverse=True, key=UniversalTextWidget.widget_sorter_func)
        latest.sort(reverse=True, key=UniversalTextWidget.widget_sorter_func)
        if stared:
            m = stared[0]
            stared.pop(0)
        elif latest:
            m = latest[0]
            latest.pop(0)
        context = {
            'stared': stared,
            'latest': latest,
            'main_text': m,
            'pageType': 'main',
        }
        # logger.info('Main page context' + str(context))
        return context

    @staticmethod
    def widget_sorter_func(e):
        """Sort key for widgets by created timestamp."""
        return e.created

    @staticmethod
    def convert_texts_list_into_widget(li):
        """Convert list of text/part items into list of widgets."""
        result = []
        for t in li:
            w = UniversalTextWidget.convert_text_fragment_to_widget(t)
            result.append(w)
        return result

    @staticmethod
    def convert_text_fragment_to_widget(text):
        """Convert Text or Part to widget (dispatch by type)."""
        widget = None
        if text is Text:
            widget = UniversalTextWidget.convert_text_to_widget(text)
        elif text is Part:
            widget = UniversalTextWidget.convert_text_part_to_widget(text)
        return widget

    @staticmethod
    def convert_text_to_widget(text):
        """Build widget from Text (first part used for link/preview)."""
        widget = UniversalTextWidget()
        widget.title = text.title
        widget.part_title = ''
        widget.link = text.link
        widget.created = text.created
        if text.image:
            widget.image = text.image.image
            widget.image_object = text.image
        else:
            widget.image = None
            widget.image_object = None
        widget.author_name = text.author.first_name
        fp = None
        fp = text.parts.order_by('order').first()
        widget.link = fp.in_book_link
        widget.text = fp.content
        if fp:
            fpc = str(fp.content)
            if fpc:
                ctl = UniversalTextWidget.get_cut_str_len()
                widget.preview_text = cut_string_by_white_space(fpc, ctl)
                widget.title = clear_all_tags(widget.title)
                fp.title = clear_all_tags(fp.title)
                widget.title = widget.title
                widget.part_title = fp.title
        return widget

    @staticmethod
    def convert_text_part_to_widget(part):
        """Build widget from Part (content, title, link, image from part or text)."""
        widget = UniversalTextWidget()
        text = part.text
        widget.text = part.content
        part.title = clear_all_tags(part.title)
        text.title = clear_all_tags(text.title)
        widget.title = text.title
        widget.part_title = part.title
        widget.link = part.in_book_link
        widget.created = part.created
        if part.image:
            widget.image = part.image.image
            widget.image_object = part.image
        elif text.image:
            widget.image = text.image.image
            widget.image_object = text.image
        else:
            widget.image = None
            widget.image_object = None
        widget.author_name = text.author.first_name
        pt = part.content
        ctl = UniversalTextWidget.get_cut_str_len()
        widget.preview_text = cut_string_by_white_space(pt, ctl)
        return widget

    @staticmethod
    def convert_author_to_widget(author):
        """Build widget from Author (full_name, link, about preview, image)."""
        widget = UniversalTextWidget()
        widget.title = author.full_name
        widget.part_title = ''
        widget.author_name = author.full_name
        widget.link = author.link
        widget.text = author.about
        widget.created = author.created
        if author.image:
            widget.image = author.image.image
            widget.image_object = author.image
        else:
            widget.image = None
            widget.image_object = None
        widget.image = author.image.image
        ctl = UniversalTextWidget.get_cut_str_len()
        widget.preview_text = cut_string_by_white_space(author.about, ctl)
        return widget

    @staticmethod
    def convert_book_to_widget(book):
        """Build widget from Book (title, author_string, link, about preview, image)."""
        widget = UniversalTextWidget()
        widget.title = book.title
        widget.part_title = ''
        widget.author_name = book.author_string
        widget.link = book.link
        widget.text = book.about
        widget.created = book.created
        if book.image:
            widget.image = book.image.image
        else:
            widget.image = None
        ctl = UniversalTextWidget.get_cut_str_len()
        pt = book.title
        if book.about:
            pt = book.about
        widget.preview_text = cut_string_by_white_space(pt, ctl)
        return widget

    @staticmethod
    def get_cut_str_len():
        """Return configured cut length for preview strings."""
        ac = apps.get_app_config('texts')
        ctl = ac.cut_text_length
        return ctl

    @staticmethod
    def search_context(request):
        """Build search result context from POST search_phrase and space (type filter)."""
        search_phrase = request.POST['search_phrase']
        space = int(request.POST['space'])
        if not space:
            space = 0
        if search_phrase == "":
            return {
                'search_phrase': "",
                'search_result': []
            }
        search_result = []
        # Search in parts
        pr = Part.search_by_phrase(search_phrase)
        prs = []
        for part in pr:
            if int(part.text.type) == space:
                cp = UniversalTextWidget.convert_text_part_to_widget(part)
                prs.append(cp)
        search_result = list(set(search_result + prs))
        # Search in texts
        tr = Text.search_by_phrase(search_phrase)
        trs = []
        for text in tr:
            if int(text.type) == space:
                ct = UniversalTextWidget.convert_text_to_widget(text)
                trs.append(ct)
        search_result = list(set(search_result + trs))
        # Search in books
        brs = []
        br = Book.search_by_phrase(search_phrase)
        for book in br:
            cb = UniversalTextWidget.convert_book_to_widget(book)
            brs.append(cb)
        search_result = list(set(search_result + brs))
        # Search in authors
        ars = []
        ar = Author.search_by_phrase(search_phrase)
        for author in ar:
            ca = UniversalTextWidget.convert_author_to_widget(author)
            ars.append(ca)
        search_result = list(set(search_result + ars))
        return {
            'search_phrase': search_phrase,
            'search_result': search_result
        }
