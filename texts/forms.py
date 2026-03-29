from django.db import models
from django.forms import ModelForm
from .models import Author, Text, Part, Book, Texttobook, Authortobook, Tag
from .abstracts_forms import AbstractForm
from .converters import GoogleDockConverter
import logging

logger = logging.getLogger('fileLogger')


class TextForm(AbstractForm):
    currentConverter = None
    text_structure = None
    textPartsQuerySet = None
    textPastsCounter = 0
    incomePartsNumber = 0
    textPartsNumber = 0

    class Meta(AbstractForm.Meta):
        model = Text
        fields = ['title', 'description', 'order', 'alias', 'keywords', 'source', 'in_progress', 'stared', 'type',
                  'about', 'role']

    def clean_in_progress(self):
        in_progress = self.cleaned_data['in_progress']
        if not in_progress:
            in_progress = 0
        return int(in_progress)

    def clean_stared(self):
        stared = self.cleaned_data['stared']
        if not stared:
            stared = 0
        return int(stared)

    # Before save event handler
    def before_save(self):

        return None

    # After save event handler
    def after_save(self):
        if 'is_need_to_delete_image' in self.data and self.data['is_need_to_delete_image']:
            logger.info('TextForm.after_save. Image deleting!')
            self.delete_image()
        if 'update_from_source' in self.data and self.data['source']:
            logger.info('TextForm.before_save. Text updating starting!')
            self.update_text_from_gd()
        else:
            logger.info('TextForm.after_save. Text updating is prohibited in the request!')
        return None

    # get collection of current text parts
    def get_text_parts_list(self):
        self.textPartsQuerySet = self.instance.parts.order_by('order').all()
        self.textPartsNumber = len(self.textPartsQuerySet)
        return self.textPartsQuerySet

    # build text parts from text structure that came from Google Doc
    def update_text_from_gd(self):
        self.currentConverter = GoogleDockConverter()
        self.text_structure = self.currentConverter(self.instance.source)
        if self.text_structure:
            self.incomePartsNumber = len(self.text_structure['parts'])
            self.rebuild_text_model_by_ts()
            self.rebuild_text_parts()
            if self.textPastsCounter <= self.incomePartsNumber:
                self.add_new_text_parts()

    # rebuild text model by text structure
    def rebuild_text_model_by_ts(self):
        if self.text_structure and 'title' in self.text_structure:
            self.instance.title = self.text_structure['title']

    # rebuild text parts of the current text model instance
    def rebuild_text_parts(self):
        self.textPastsCounter = 0
        tpqs = self.get_text_parts_list()
        for part in tpqs:
            part_exists = self.update_text_part(part)
            self.textPastsCounter += 1
            if not part_exists:
                part.delete()

    # add new text parts from the dict
    def add_new_text_parts(self):
        si = self.textPastsCounter
        ei = self.incomePartsNumber
        for x in range(si, ei):
            cd = self.text_structure['parts'][x] if self.text_structure and 'parts' in self.text_structure else None
            if cd:
                cd['text'] = self.instance
                cd['order'] = x
                cp = Part()
                cp.update_text_part_from_dict(cd)

    # update single text part with data in dict
    def update_text_part(self, part: Part) -> bool:
        part_exists = False
        tp = self.text_structure['parts'] if self.text_structure and 'parts' in self.text_structure else None
        if tp and self.textPastsCounter < self.incomePartsNumber:
            cpd = tp[self.textPastsCounter]
            cpd['order'] = self.textPastsCounter
            part.update_text_part_from_dict(cpd)
            part_exists = True
        return part_exists


class PartForm(AbstractForm):
    class Meta(AbstractForm.Meta):
        model = Part
        fields = ['content', 'title', 'order', 'description', 'keywords', 'stared', 'subtitle', 'name', 'editor',
                  'video', 'quote']

    def clean_stared(self):
        stared = self.cleaned_data['stared']
        if not stared:
            stared = 0
        return int(stared)

    def clean_editor(self):
        editor = self.cleaned_data['editor']
        if not editor:
            editor = 0
        return int(editor)

    # Before save event handler
    def before_save(self):
        # logger.info('TextForm.before_save. Text before save event caught')
        return None

    # After save event handler
    def after_save(self):
        if 'is_need_to_delete_image' in self.data and self.data['is_need_to_delete_image']:
            logger.info('PartForm.after_save. Image deleting!')
            self.delete_image()
        return None


class AuthorForm(AbstractForm):
    class Meta(AbstractForm.Meta):
        model = Author
        fields = ['first_name', 'middle_name', 'last_name', 'email', 'order', 'alias', 'description', 'about',
                  'keywords', 'type', 'editor']

    def clean_editor(self):
        editor = self.cleaned_data['editor']
        if not editor:
            editor = 0
        return int(editor)

    # Before save event handler
    def before_save(self):
        # logger.info('TextForm.before_save. Text before save event caught')
        return None

    # After save event handler
    def after_save(self):
        if 'is_need_to_delete_image' in self.data and self.data['is_need_to_delete_image']:
            logger.info('AuthorForm.after_save. Image deleting!')
            self.delete_image()
        return None


class BookForm(AbstractForm):
    class Meta(AbstractForm.Meta):
        model = Book
        fields = ['title', 'order', 'alias', 'description', 'keywords', 'about', 'editor']

    def clean_editor(self):
        editor = self.cleaned_data['editor']
        if not editor:
            editor = 0
        return int(editor)

    # Before save event handler
    def before_save(self):
        # logger.info('TextForm.before_save. Text before save event caught')
        return None

    # After save event handler
    def after_save(self):
        if 'is_need_to_delete_image' in self.data and self.data['is_need_to_delete_image']:
            logger.info('BookForm.after_save. Image deleting!')
            self.delete_image()
        return None


class TagForm(AbstractForm):
    """Form for Tag model. Author: Vadim Kalinin <vadimakalin@gmail.com>."""

    class Meta(AbstractForm.Meta):
        model = Tag
        fields = ['name', 'alias']
