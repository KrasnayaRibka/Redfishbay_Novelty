from django.apps import apps
from django.utils.translation import gettext as _
import logging
import random as r
import json
from .models import Author, Text, Part, Book, Texttobook, Authortobook, update_image
from .forms import TextForm, AuthorForm, BookForm, PartForm

logger = logging.getLogger('fileLogger')


# Build app's structure
class StructureBuilder:
    page_type = 'root'
    request = None
    root_text_var = None
    root_text_part_var = None
    root_author_list_var = None
    author_alias = ''
    part_id = 0
    text_alias = ''
    c_author_var = None
    c_author_text_var = None
    c_author_videos_text_var = None
    c_author_curators_text_var = None
    random_poem_var = None
    random_video_var = None
    stared_video_var = None
    statements_var = None

    def root_context(self, pt: str, request):
        self.page_type = pt
        self.request = request
        return {
            'builder': self,
            'pageType': self.page_type,
        }

    @property
    def root_text_part(self) -> Part:
        if self.root_text_part_var:
            return self.root_text_part_var
        self.root_text_part_var = self.root_text.parts.first()
        if not self.root_text_part_var:
            self.create_root_text_part()
        return self.root_text_part_var

    @property
    def root_text(self) -> Text:
        if self.root_text_var:
            return self.root_text_var
        rta = apps.get_app_config('texts').root_text_alias
        if Text.objects.filter(alias=rta).exists():
            logger.info('Text exists')
            self.root_text_var = Text.objects.get(alias=rta)
            return self.root_text_var
        if not self.root_text_var:
            self.root_text_var = self.create_root_text()
        return self.root_text_var

    @property
    def last_author(self):
        return self.authors_list.last()

    @property
    def authors_list(self):
        if not self.root_author_list_var:
            self.root_author_list_var = Author.objects.filter(type=1).order_by('-order')
        return self.root_author_list_var

    @property
    def author_list_min_data(self):
        return Author.objects.filter(type=1).values('id', 'order', 'first_name', 'last_name')

    @property
    def author_list_min_json_data(self):
        al = self.author_list_min_data
        return Author.query_set_to_json(al)

    @property
    def author_list_count(self):
        return self.authors_list.count()

    @property
    def c_author(self):
        if not self.c_author_var:
            self.c_author_var = Author.objects.get(alias=self.author_alias)
        return self.c_author_var

    @property
    def c_author_text(self):
        if self.c_author_text_var:
            return self.c_author_text_var
        if Text.objects.filter(alias=self.author_text_alias).exists():
            self.c_author_text_var = Text.objects.get(alias=self.author_text_alias)
            return self.c_author_text_var
        self.c_author_text_var = self.create_author_text()
        return self.c_author_text_var

    @property
    def author_text_alias(self):
        result = ''
        if self.c_author:
            result = self.c_author.alias + '_main_text'
        return result

    @property
    def author_text_parts_count(self):
        return self.c_author_text.parts.count()

    @property
    def c_part(self):
        return Part.objects.get(pk=self.part_id)

    @property
    def c_text(self):
        return Text.objects.get(alias=self.text_alias)

    @property
    def random_poem(self):
        rpa = Part.get_app_config().random_poem_source_alias
        if not self.random_poem_var:
            self.random_poem_var = self.random_material(rpa)
        return self.random_poem_var

    @property
    def random_video(self):
        rva = Part.get_app_config().random_video_source_alias
        if not self.random_video_var:
            self.random_video_var = self.random_material(rva)
        return self.random_video_var

    @property
    def statements(self):
        if not self.statements_var:
            sa = Part.get_app_config().statements_source_alias
            self.statements_var = Text.objects.get(alias=sa)
        return self.statements_var

    @property
    def stared_video(self):
        rva = Part.get_app_config().random_video_source_alias
        if not self.stared_video_var:
            vt = Text.objects.get(alias=rva)
            self.stared_video_var = vt.parts.filter(stared=1)
        return self.stared_video_var

    @staticmethod
    def random_material(alias: str):
        source = Text.objects.get(alias=alias)
        qsl = list(source.parts.values_list('id', flat=True))
        rb = len(qsl) - 1
        rv = r.randint(0, rb)
        rid = qsl[rv]
        return Part.objects.get(pk=rid)

    # Creating base text for the root page
    def create_root_text(self) -> Text:
        t_conf = apps.get_app_config('texts')
        self.root_text_var = Text()
        self.root_text_var.alias = t_conf.root_text_alias
        self.root_text_var.title = t_conf.root_title
        self.root_text_var.order = t_conf.root_text_order
        self.root_text_var.description = t_conf.root_description
        self.root_text_var.type = t_conf.structure_text_type
        self.root_text_var.save()
        return self.root_text_var

    # Creating text part of declaration
    def create_root_text_part(self) -> Part:
        t_conf = apps.get_app_config('texts')
        self.root_text_part_var = Part()
        self.root_text_part_var.content = t_conf.root_text_part_default_content
        self.root_text_part_var.title = t_conf.root_text_part_default_title
        self.root_text_part_var.order = t_conf.root_text_part_default_order
        self.root_text_part_var.text = self.root_text
        self.root_text_part_var.save()
        return self.root_text_part_var

    # Creating base text for the author page
    def create_author_text(self) -> Text:
        t_conf = apps.get_app_config('texts')
        c_author = self.c_author
        self.c_author_text_var = Text()
        self.c_author_text_var.alias = self.author_text_alias
        self.c_author_text_var.title = c_author.full_name + ' ' + _('details')
        self.c_author_text_var.order = 0
        self.c_author_text_var.description = ''
        self.c_author_text_var.type = t_conf.structure_text_type
        self.c_author_text_var.save()
        return self.c_author_text_var
