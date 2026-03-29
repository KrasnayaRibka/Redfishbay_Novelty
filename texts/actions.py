from django.apps import apps  # type: ignore
from django.http import HttpResponse, HttpResponseRedirect  # type: ignore
from django.contrib.auth import authenticate, login, logout  # type: ignore
from django.utils.translation import gettext as _  # type: ignore
import logging
import json
from .context_processors import current_user_js, texts_config_js
from .models import Author, Text, Part, Book, Texttobook, Authortobook, update_image
from .forms import TextForm, AuthorForm, BookForm, PartForm
from django.http import JsonResponse  # type: ignore
from .converters import EpubConverter

logger = logging.getLogger('fileLogger')


# Checking users access for the text editing
def text_access_control(fn):
    def wrapper(*args, **kwargs):
        cl = args[0]
        c_user = cl.request.user
        if c_user.is_authenticated:
            return fn(*args, **kwargs)
        else:
            cl.result['success'] = False
            cl.result['error'] = _('Access to this action is disable for this user!')

    return wrapper


# Checking users access for the text editing
def author_access_control(fn):
    def wrapper(*args, **kwargs):
        cl = args[0]
        c_user = cl.request.user
        if c_user.is_authenticated:
            return fn(*args, **kwargs)
        else:
            cl.result['success'] = False
            cl.result['error'] = _('Access to this action is disable for this user!')

    return wrapper


# Checking users access for the book editing
def book_access_control(fn):
    def wrapper(*args, **kwargs):
        cl = args[0]
        c_user = cl.request.user
        if c_user.is_authenticated:
            return fn(*args, **kwargs)
        else:
            cl.result['success'] = False
            cl.result['error'] = _('Access to this action is disable for this user!')

    return wrapper


# Standard POST request actions router
class ActionRouter:
    """Router and decorator for POST request actions; dispatches to action methods and returns HTTP responses."""
    result = {
        'error': '',
        'message': '',
        'success': True,
        'action': '',
        'data': {}
    }
    POST = {}
    FILES = {}
    request = None
    postActionRedirect = False

    def __call__(self, fn):
        def wrapper(*args, **kwargs):
            request = args[0]
            self.request = request
            if request.method == 'POST':
                self.POST = request.POST
                self.FILES = request.FILES
                if 'action' in self.POST:
                    self.drop_result()
                    self.result['action'] = self.POST['action']
                    action_name = self.result['action'] + '_action'
                    # logger.info('Calling action name::' + action_name)
                    try:
                        getattr(self, action_name)
                    except AttributeError:
                        self.default_action()
                        logger.info('Action ' + action_name + ' returned some errors!')
                    url = request.build_absolute_uri()
                    self.postActionRedirect = True
                    return HttpResponseRedirect(url)
                else:
                    self.drop_result()
                    ct = fn(*args, **kwargs)
                    self.postActionRedirect = False
                    return self.return_http_response(ct)

            else:
                if not self.postActionRedirect:
                    self.drop_result()
                ct = fn(*args, **kwargs)
                self.postActionRedirect = False
                return self.return_http_response(ct)

        return wrapper

    # Collect and return HTTP data to template
    def return_http_response(self, ct):
        if type(ct) is not dict:
            return ct
        ct['context']['ar'] = json.dumps(self.result)
        ct['context']['TEXTS_CONFIG_JS'] = self.get_app_config()
        ct['context']['CURRENT_USER_JS'] = self.get_current_user()
        ct['context']['JS_TRANSLATION'] = self.get_js_translation()
        # logger.info('Standard response::' + ct['context']['ar'])
        return HttpResponse(ct['template'].render(ct['context'], self.request))

    # Returns current web user in JSON format
    def get_current_user(self):
        cu = current_user_js(self.request)
        return cu['CURRENT_USER_JS']

    # Returns current app config in JSON format
    def get_app_config(self):
        ac = texts_config_js(self.request)
        return ac['TEXTS_CONFIG_JS']

    # Get js translation
    @staticmethod
    def get_js_translation():
        ac = apps.get_app_config('texts')
        return ac.js_trans

    # drop result
    def drop_result(self):
        self.result = {
            'error': '',
            'message': '',
            'success': True,
            'action': '',
            'data': {}
        }

    # Actions:
    # User and authentication
    # Login on frontend action
    @property
    def login_action(self):
        username = self.POST['username']
        password = self.POST['password']
        user = authenticate(self.request, username=username, password=password)
        if user is not None:
            login(self.request, user)
            self.result['success'] = True
            self.result['message'] = _('You have been login successfully!')
        else:
            self.result['error'] = _('Login or password does not true!')
            self.result['success'] = False
        return self.result

    # Logout on frontend action
    @property
    def logout_action(self):
        logout(self.request)
        self.result['success'] = True
        self.result['message'] = _('You have been logout successfully!')
        return self.result

    # Text entity CRUD
    # Edit text
    @property
    @text_access_control
    def text_edit_action(self):
        logger.info('The text_edit action calling!')
        if self.POST['id']:
            text_id = int(self.POST['id'])
            text = Text.objects.get(pk=text_id)  # type: ignore[attr-defined]  # pylint: disable=no-member
        else:
            text = Text()
        update_image(self.request, text)
        text.bind_author(self.request)
        f = TextForm(self.POST, instance=text)
        if f.is_valid():
            # f.update_text_from_source_if_need()
            f.save()
            self.result['success'] = True
            self.result['message'] = _('Text was updated correctly')
        else:
            self.result['success'] = False
            self.result['error'] = f.errors
            self.result['message'] = _('Text was not updated correctly!!!')
        return self.result

    # Delete text
    @property
    @text_access_control
    def text_delete_action(self):
        logger.info('The text_edit action calling!')
        if self.POST['text_id']:
            tid = int(self.POST['text_id'])
            text = Text.objects.get(pk=tid)  # type: ignore[attr-defined]  # pylint: disable=no-member
            text.delete()
            self.result['success'] = True
            self.result['message'] = _('Text was deleted correctly')
        else:
            self.result['success'] = False
            self.result['error'] = {'Text': ['Text absent in the system!']}
            self.result['message'] = _('Text was not deleted correctly!!!')

    # Synchronise text
    @property
    @text_access_control
    def synchronise_text_action(self):
        logger.info('The synchronise_text_action action calling!')
        if self.POST['text_id']:
            text_id = int(self.POST['text_id'])
            text = Text.objects.get(pk=text_id)  # type: ignore[attr-defined]  # pylint: disable=no-member
            d = {'update_from_source': 1,
                 'source': text.source,
                 'alias': text.alias,
                 'title': text.title,
                 'order': text.order,
                 'id': self.POST['text_id']
                 }
            f = TextForm(d, instance=text)
            # f.self.update_text_from_gd()
            # f.instance.save()
            if f.is_valid():
                f.save()
            else:
                self.result['success'] = False
                self.result['error'] = f.errors
                self.result['message'] = _('Text was not updated correctly!!!')
                return self.result
        else:
            self.result['success'] = False
            self.result['message'] = _('Text id undefined!!!')
            return self.result
        # DO IT!!!
        self.result['success'] = True
        self.result['message'] = _('Text was synchronised correctly')
        return self.result

    # Text part entity CRUD
    # Edit text part
    @property
    @text_access_control
    def text_part_edit_action(self):
        logger.info('The text_part_edit_action calling!')
        if self.POST['id']:
            part_id = int(self.POST['id'])
            part = Part.objects.get(pk=part_id)  # type: ignore[attr-defined]  # pylint: disable=no-member
        else:
            part = Part()
        update_image(self.request, part)
        part.bind_text(self.request)
        f = PartForm(self.POST, instance=part)
        # DO IT!!! Image
        if f.is_valid():
            f.save()
            self.result['success'] = True
            self.result['message'] = _('Text part was updated correctly')
        else:
            self.result['success'] = False
            self.result['error'] = f.errors
            self.result['message'] = _('Text part was not updated correctly!!!')
            logger.error('text_part_edit_action error::' + str(f.errors))
        return self.result

    # Delete text part
    @property
    @text_access_control
    def text_part_delete_action(self):
        logger.info('The text_part_delete_action calling!')
        if self.POST['text_part_id']:
            tpId = int(self.POST['text_part_id'])
            part = Part.objects.get(pk=tpId)  # type: ignore[attr-defined]  # pylint: disable=no-member
            part.delete()
            self.result['success'] = True
            self.result['message'] = _('Text was deleted correctly')
        else:
            self.result['success'] = False
            self.result['error'] = {'Text': ['Text absent in the system!']}
            self.result['message'] = _('Text was not deleted correctly!!!')

    # Author entity CRUD
    # Edit Author
    @property
    @author_access_control
    def author_edit_action(self):
        logger.info('The author_edit action calling!')
        if self.POST['id']:
            author_id = int(self.POST['id'])
            author = Author.objects.get(pk=author_id)  # type: ignore[attr-defined]  # pylint: disable=no-member
        else:
            author = Author()
        update_image(self.request, author)
        author.bind_user(self.request)
        f = AuthorForm(self.POST, instance=author)
        if f.is_valid():
            f.save()
            self.result['success'] = True
            self.result['message'] = _('Author was updated correctly')
        else:
            self.result['success'] = False
            self.result['error'] = f.errors
            self.result['message'] = _('Author was not updated correctly!!!')
        return self.result

    # Delete Author
    @property
    @author_access_control
    def author_delete_action(self):
        logger.info('The author_delete action calling!')
        if self.POST['author_id']:
            aid = int(self.POST['author_id'])
            author = Author.objects.get(pk=aid)  # type: ignore[attr-defined]  # pylint: disable=no-member
            author.delete()
            self.result['success'] = True
            self.result['message'] = _('Author was deleted correctly')
        else:
            self.result['success'] = False
            self.result['error'] = {'Author': ['Author absent in the system!']}
            self.result['message'] = _('Author was not deleted correctly!!!')

    # Book entity CRUD
    # Edit book
    @property
    @book_access_control
    def book_edit_action(self):
        logger.info('The book_edit action calling!')
        if self.POST['id']:
            book_id = int(self.POST['id'])
            book = Book.objects.get(pk=book_id)  # type: ignore[attr-defined]  # pylint: disable=no-member
        else:
            book = Book()
        update_image(self.request, book)
        f = BookForm(self.POST, instance=book)
        if f.is_valid():
            f.save()
            self.result['success'] = True
            self.result['message'] = _('Book was updated correctly')
            book.bind_authors(self.request)
        else:
            self.result['success'] = False
            self.result['error'] = f.errors
            self.result['message'] = _('Book was not updated correctly!!!')
        return self.result

    # Delete Book
    @property
    @author_access_control
    def book_delete_action(self):
        logger.info('The book_delete action calling!')
        if self.POST['book_id']:
            aid = int(self.POST['book_id'])
            book = Book.objects.get(pk=aid)  # type: ignore[attr-defined]  # pylint: disable=no-member
            book.delete()
            self.result['success'] = True
            self.result['message'] = _('Bool was deleted correctly')
        else:
            self.result['success'] = False
            self.result['error'] = {'Book': ['Book absent in the system!']}
            self.result['message'] = _('Book was not deleted correctly!!!')

    # Default action
    def default_action(self):
        self.result['success'] = False
        self.result['action'] = 'default'
        self.result['error'] = _('Called action absents in the system!')
        return self.result


# Ajax POST request actions router
class AjaxActionRouter(ActionRouter):

    def __call__(self, fn):
        def wrapper(*args, **kwargs):
            self.request = args[0]
            self.drop_result()
            if self.request.method == 'POST':
                self.POST = json.loads(self.request.body)
                # logger.info('Action wrapper called! Data::' + str(self.POST))
                if 'action' in self.POST:
                    self.result['action'] = self.POST['action']
                    action_name = self.result['action'] + '_action'
                    # logger.info('Calling action name::' + action_name)
                    try:
                        getattr(self, action_name)
                    except AttributeError:
                        self.default_action()
                        logger.info('Action ' + action_name + ' returned some errors!')
                    ct = fn(*args, **kwargs)
                    return self.return_json_response(ct)
                else:
                    self.default_action()
                    self.result['error'] = _('Action field is absent in the request! POST::' + str(self.POST))
                    ct = fn(*args, **kwargs)
                    return self.return_json_response(ct)
            else:
                self.default_action()
                self.result['error'] = _('Wrong request format!')
                ct = fn(*args, **kwargs)
                return self.return_json_response(ct)

        return wrapper

    def return_json_response(self, ct):
        result = {**ct, **self.result}
        return JsonResponse(result)

    @property
    @book_access_control
    def book_text_list_action(self):
        if not self.POST['attrs']:
            self.result['success'] = False
            self.result['error'] = _('Attrs container is absent in the data!')
            return self.result
        if not self.POST['attrs']['book']:
            self.result['success'] = False
            self.result['error'] = _('Book entity is absent in the data!')
            return self.result
        if not self.POST['attrs']['texts']:
            self.result['success'] = False
            self.result['error'] = _('Texts collection is absent in the data!')
            return self.result
        bid = self.POST['attrs']['book']['id']
        cb = Book.objects.get(pk=bid)  # type: ignore[attr-defined]  # pylint: disable=no-member
        if not cb:
            self.result['success'] = False
            self.result['error'] = _('Book was not find in the system!')
            return self.result
        lur = cb.update_text_list(self.POST['attrs']['texts'])
        if not lur['success']:
            self.result['success'] = False
            self.result['error'] = lur['error']
            return self.result
        self.result['success'] = True
        self.result['message'] = _('Book text list updated successfully!')
        return self.result

    @property
    def convert_epub_action(self):
        if not self.POST['attrs']:
            self.result['success'] = False
            self.result['error'] = _('Attrs container is absent in the data!')
            return self.result
        entity_id = str(self.POST['attrs']['id'])
        entity_type = str(self.POST['attrs']['type'])
        # logger.info('convert_epub_action called for entity type:: ' + entity_type + ' with id:: ' + entity_id)
        if entity_type == 'Text':
            entity = Text  # type: ignore[attr-defined]
        elif entity_type == 'Book':
            entity = Book  # type: ignore[attr-defined]
        else:
            self.result['success'] = False
            self.result['error'] = _('Wrong entity type!')
            return self.result
        ce = entity.objects.get(id=int(entity_id))  # type: ignore[attr-defined]  # pylint: disable=no-member,attr-defined
        if not ce:
            self.result['success'] = False
            self.result['error'] = entity_type + ' with ID ' + entity_id + ' was not found in the system!'
            return self.result
        epub_converter = EpubConverter()
        data = {
            'entity_id': ce.id,
            'link': epub_converter(ce)
        }
        self.result['data'] = data
        return self.result
