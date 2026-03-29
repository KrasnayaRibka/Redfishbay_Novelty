from django.apps import AppConfig
from django.utils.translation import gettext as _
import json
from .secrets import get_google_drive_settings


class TextsConfig(AppConfig):
    # base Text app settings
    is_debug_mod = True
    js_app_version = '1.20'
    name = 'texts'
    # base Meta tags
    site_name = 'My realtime nowelry'
    site_name_new = 'My realtime nowelry'
    base_title = 'My realtime nowelry'
    base_image = 'images/default.png'
    base_description = 'My realtime nowelry'
    base_keywords = 'my realtime nowelry'
    # Google drive settings
    google_drive_settings = None
    
    def ready(self):
        """Initialize Google Drive settings when app is ready"""
        self.google_drive_settings = get_google_drive_settings()
    # text parts settings
    description_length = 150
    auto_title_max_length = 150
    # Main page settings
    cut_text_length = 170
    default_pubs_quantity = 10
    latest_publications_quantity = 10
    download_is_active = True
    # Babylon structure settings
    # structure Meta tags
    root_domain_name = 'myrealtimenowelry.com'
    structure_name = 'My realtime nowelry'
    structure_text_type = 2
    root_title = 'My realtime nowelry'
    root_description = 'My realtime nowelry'
    root_keywords = 'my realtime nowelry'
    # Default root text settings
    root_text_alias = 'root_text'
    root_text_order = 0
    # Default root text part settings
    root_text_part_default_title = 'Declaration of curators'
    root_text_part_default_content = 'Put the declaration here!'
    root_text_part_default_order = 0
    str_author_definition = 'Laureate'
    text_content_in_list_length = 500
    random_poem_source_alias = 'poems'
    random_video_source_alias = 'video'
    statements_source_alias = 'statements'
    statementsRole = 2
    rootTextRole = 3
    # final content replacement
    part_clear_repl = ['%%mt', 'mt%%']

    @property
    def css_link(self) -> str:
        return 'app' + self.js_app_version + '/css/main.css'

    @property
    def js_app_link(self) -> str:
        return 'app' + self.js_app_version + '/js/redfish.js'

    @property
    def js_settings(self) -> str:
        d = {
            "is_debug_mod": self.is_debug_mod,
            'name': self.name,
            'base_title': self.base_title,
            'roles_list': [
                {'val': 0, 'key': 'Standard'},
                {'val': 1, 'key': 'Gallery'},
                {'val': 2, 'key': 'Statements'}
            ],
            'epub_btn': {
                'active_for_text': True,
                'active_for_book': True
            }
        }
        return json.dumps(d)

    @property
    def js_trans(self) -> str:
        d = {
            "Login": _("Login"),
            "Logout": _("Logout"),
            "Username or email": _("Username or email"),
            "Email": _("Email"),
            "Password": _("Password"),
            "Send": _("Send"),
            "Insert registration data:": _("Insert registration data:"),
            "No": _("No"),
            "Yes": _("Yes"),
            "Read": _("Read"),
            "Do you really want to logout?": _("Do you really want to logout?"),
            "Alias": _("Alias"),
            "Title": _("Title"),
            "ID": _("ID"),
            "Edt text": _("Edt text"),
            "Description": _("Description"),
            "Order": _("Order"),
            "Source": _("Source"),
            "Cover": _("Cover"),
            "Author": _("Author"),
            "Authors": _("Authors"),
            "Create text": _("Create text"),
            "Create author": _("Create author"),
            "Edt author": _("Edt author"),
            "User of author": _("User of author"),
            "First name": _("First name"),
            "Middle name": _("Middle name"),
            "Last name": _("Last name"),
            "Photo": _("Photo"),
            "About": _("About"),
            'Do you really want to delete text "%n" ?': _('Do you really want to delete text "%n" ?'),
            'Do you really want to delete author - %n ?': _('Do you really want to delete author - %n ?'),
            'Do you really want to delete book "%n" ?': _('Do you really want to delete book "%n" ?'),
            'Do you really want to delete text part "%n" ?': _('Do you really want to delete text part "%n" ?'),
            "Add text": _("Add text"),
            "Content": _("Content"),
            "Edt text part": _("Edt text part"),
            "Picture": _("Picture"),
            "in progress": _('in progress'),
            "Type": _('Type'),
            "Subtitle": _('Subtitle'),
            "Name": _('Name'),
            "Video": _('Video'),
            "Download epub": _('Download epub'),
            "Your download link:": _('Your download link:'),
        }
        return json.dumps(d)
