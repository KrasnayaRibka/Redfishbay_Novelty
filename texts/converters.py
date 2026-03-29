from django.core.serializers.json import DjangoJSONEncoder
from texts.secrets import get_google_drive_settings
from django.conf import settings
from django.apps import apps
from django.db import models
import logging
import re
import pathlib
# import urllib
# import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
# from httplib2 import Http
# from oauth2client import client
# from oauth2client import file
# from oauth2client import tools
# from .models import Text, Part, Book, Author
from ebooklib import epub

logger = logging.getLogger('fileLogger')


# Converting methods


def get_app_config():
    return apps.get_app_config('texts')


def flatten_list(li: list, f: str):
    result = []
    for d in li:
        result.append(d[f])
    return result


# replace mani cases of string
def replace_by_list(cases: list, rep: str, s: str) -> str:
    for case in cases:
        s = s.replace(case, rep)
    return s


def get_line_separators_list():
    return ['\r\n', '\r', '\n', '']


# Convert dict or list to the string
def dict_to_string(arr):
    result = ''
    if type(arr) is list:
        result += '[ '
        for node in arr:
            result += node_to_string(node)
        result += ']'
    elif type(arr) is dict:
        result += '{ '
        for key in arr:
            result += key + ' : ' + node_to_string(arr[key]) + ','
        result += ' }'
    return result


def node_to_string(node):
    result = ''
    if type(node) is list or type(node) is dict:
        result += dict_to_string(node)
    else:
        result += str(node)
    return result


# Cut a string by a last white spase
def cut_string_by_white_space(st, le):
    st = clear_list_node(st)
    ss = st[0:le]
    if ss == '':
        return ''
    try:
        li = ss.rindex(" ")
    except:
        return st
    ss = st[0:li]
    return ss


# Simplify and fix HTML fragment for a preview quote
def clear_list_node(t):
    res = repl_all_tags_by_list(t, '<br/>')
    res = re.sub('(<((?!br)[^>]+)>)', '', res)
    res = re.sub('^(?:<br\s*\/?>\s*)+', '', res)
    res = res.replace('<br/><br/>', '<br/>')
    return res


# clear all specified tags
def repl_all_tags_by_list(st, repp='', tl=None):
    res = st
    hold = '%hhh%'
    if tl is None:
        tl = ['div', 'p']
    for tn in tl:
        r = '</' + tn + '>'
        res = res.replace(r, '')
        rr = '<' + tn + '[^>]*>'
        res = re.sub(rr, hold, res)
    res = res.replace(hold, repp)
    return res


# clear all tags
def clear_all_tags(s):
    return re.sub('<[^<]+?>', '', s)


# clear text from serving symbols
def replace_needs(cc):
    rem = get_app_config().part_clear_repl
    if not cc:
        return ''
    for st in rem:
        cc = cc.replace(st, '')
    return cc


# arrange footnotes in the text
def arrange_footnotes(cc):
    p = '%[\d\w\s]+fn'
    pa = '%%([\d\w\s]+)fa'
    pac = 'fa%%'
    cc = re.sub(p, repl_footnote, cc)
    cc = cc.replace(pac, '</i></span>')
    cc = re.sub(pa, repl_footnote_anchor, cc)
    return cc


# replace footnote link
def repl_footnote(m):
    fn = str(m[0])
    fn = fn.replace('%', '')
    fn = fn.replace('fn', '')
    r = '<footnote :anchor="' + fn + '" ></footnote>'
    return r


def repl_footnote_anchor(m):
    fa = str(m[1])
    r = '<span id="fa' + fa + '" ><i>(' + fa + ')'
    return r


class LazyEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, models.Model):
            return str(obj)
        return super().default(obj)


# Classes of converters

# Class converting standard Google Dock to the site format
class GoogleDockConverter:
    source = ''
    source_json = None
    google_cloud_settings = None
    app_conf = None
    store = None
    creds = None
    service = None
    flow = None
    text_structure = {
        'title': '',
        'parts': []
    }
    c_part_number = -1
    c_part = None
    list_started = 0
    list_opener = ''
    # Formats
    subtitle_format = '<p class="subtitle">{}</p>'
    jh_format = '<h{hn}>{cc}</h{hn}>'
    italic_format = '<i>{}</i>'
    bold_format = '<b>{}</b>'
    strikethrough_format = '<s>{}</s>'
    underline_format = '<u>{}</u>'
    SUPERSCRIPT_format = '<sup>{}</sup>'
    SUBSCRIPT_format = '<sub>{}</sub>'
    image_format = '<div class="image_container"><img class="image_in_text" src="{}"/></div>'
    # List formats
    li_format = '<li>{}</li>'
    ul_format = '<ul>{}</ul>'
    ol_format = '<ol>{}</ol>'
    # Table formats
    td_format = '<td>{}</td>'
    tr_format = '<tr>{}</tr>'
    table_format = '<table class="table table-in-content"><tbody class="table-body-in-content">{}</tbody></table>'
    # Link format
    linc_format = '<a target="_blank" class="link-in-text" href="{1}">{0}</a>'

    def __call__(self, source_id):
        self.set_vars(source_id)
        self.build_credentials()
        self.build_service()
        log_str = 'GoogleDockConverter called for the source ID:: {}'.format(self.source)
        logger.info(log_str)
        self.load_source_file()
        self.parse_gd_json()
        if self.text_structure:
            logger.info('Text structure was created successful!')
            # logger.info(dict_to_string(self.text_structure))
        else:
            logger.error('Text structure was not created!')
        return self.text_structure

    def set_vars(self, source_id):
        self.app_conf = apps.get_app_config('texts')
        # Get Google Drive settings from the app instance
        # If not initialized yet, initialize it now
        if self.app_conf.google_drive_settings is None:
            self.app_conf.google_drive_settings = get_google_drive_settings()
        self.google_cloud_settings = self.app_conf.google_drive_settings
        self.source = source_id

    def build_credentials(self):
        self.creds = service_account.Credentials.from_service_account_file(
            self.google_cloud_settings['SERVICE_ACCOUNT_FILE'], scopes=self.google_cloud_settings['SCOPES'])

    def build_service(self):
        self.service = build('docs', 'v1', credentials=self.creds)

    # Loading GoogleDoc Source file
    def load_source_file(self, su=None):
        if su is None:
            su = self.source
        self.source_json = self.service.documents().get(documentId=su, fields='*').execute()
        # logger.info('Maine data:: ' + str(self.source_json))

    # Parse Google Doc JSON
    def parse_gd_json(self):
        # logger.info('Got a Google Doc with title:: {}'.format(self.source_json['title']))
        if not self.source_json:
            self.text_structure = None
            logger.error('Error of getting Google Doc file!')
            return
        self.drop_text_structure()
        if 'body' in self.source_json:
            if 'content' in self.source_json['body']:
                c = self.source_json['body']['content']
                for node in c:
                    self.parse_gd_element(node)
                if not self.check_ready_text_structure():
                    self.text_structure = None
        else:
            self.text_structure = None
            logger.error('Google Doc content is empty!!!!')

    # Drop text structure
    def drop_text_structure(self):
        self.text_structure = {
            'title': '',
            'parts': []
        }

    # Parse GD single element
    def parse_gd_element(self, el):
        if 'paragraph' in el:
            cp = el['paragraph']
            if 'paragraphStyle' in cp:
                ps = cp['paragraphStyle']
                st = ps['namedStyleType']
                if 'textRun' in cp['elements'][0]:
                    cp['elements'][0]['textRun']['paragraphStyle'] = ps
                    if 'bullet' in cp:
                        cp['elements'][0]['textRun']['bullet'] = cp['bullet']
                pm = self.parse_method_switcher(st)
                if pm:
                    if pm == self.parse_junior_heading_element:
                        self.parse_junior_heading_element(cp, ps['namedStyleType'])
                    else:
                        pm(cp)
                else:
                    self.parse_normal_text_element(cp)
        if 'table' in el:
            self.parse_table(el['table'])

    def parse_method_switcher(self, key):
        # logger.info('GoogleDockConverter.parse_method_switcher Parse method key::' + key)
        methods = {
            'TITLE' == key: self.parse_title_element,
            'HEADING_1' == key: self.parse_heading_one_element,
            'HEADING_2' == key: self.parse_junior_heading_element,
            'HEADING_3' == key: self.parse_junior_heading_element,
            'HEADING_4' == key: self.parse_junior_heading_element,
            'HEADING_5' == key: self.parse_junior_heading_element,
            'HEADING_6' == key: self.parse_junior_heading_element,
            'SUBTITLE' == key: self.parse_subtitle_element,
            'NORMAL_TEXT' == key: self.parse_normal_text_element
        }
        if True in methods:
            return methods[True]
        else:
            return self.parse_normal_text_element

    # Parse GD title element
    def parse_title_element(self, cp):
        if self.text_structure['title'] == '':
            self.text_structure['title'] = self.get_content_from_element(cp)
        else:
            self.parse_heading_one_element(cp)

    # Parse GD Heading-1 element
    def parse_heading_one_element(self, cp):
        # logger.info('GoogleDockConverter.parse_heading_one_element called!!!')
        content = self.get_content_from_element(cp)
        if content:
            self.create_new_part_dict()
            self.c_part['title'] = content

    # Parse junior heading elements
    def parse_junior_heading_element(self, cp, hed: str):
        c = self.get_content_from_element(cp)
        hed = hed.replace('HEADING_', '')
        if c:
            if not self.c_part:
                self.create_new_part_dict()
                self.c_part['title'] = self.format_auto_title(c)
        self.c_part['content'] += self.jh_format.format(cc=c, hn=hed)

    # Parse subtitle element
    def parse_subtitle_element(self, cp):
        c = self.get_content_from_element(cp)
        if c:
            if not self.c_part:
                self.create_new_part_dict()
                self.c_part['title'] = self.format_auto_title(c)
        self.c_part['content'] += self.subtitle_format.format(c)

    def create_new_part_dict(self):
        # logger.info('GoogleDockConverter.create_new_part_dict called!!!')
        self.c_part_number += 1
        # logger.info('GoogleDockConverter.create_new_part_dict part number:: ' + str(self.c_part_number))
        np = {
            'title': '',
            'content': ''
        }
        self.text_structure['parts'].append(np)
        self.c_part = self.text_structure['parts'][self.c_part_number]
        # logger.info(
        #   'GoogleDockConverter.create_new_part_dict Current part created:: ' + dict_to_string(self.c_part))
        return self.c_part

    # Parse GD Normal Text element
    def parse_normal_text_element(self, cp):
        c = self.get_content_from_element(cp)
        if not self.c_part:
            self.create_new_part_dict()
            self.c_part['title'] = self.format_auto_title(c)
        self.c_part['content'] += c

    # Get content from GD element
    def get_content_from_element(self, cp):
        # logger.info('GoogleDockConverter.get_content_from_element called!!!')
        cs = ''
        if 'elements' in cp:
            els = cp['elements']
            for node in els:
                # logger.info('Node retrieved:: ' + str(node))
                if 'inlineObjectElement' in node:
                    cs += self.retrieve_image_to_element(node)
                if 'textRun' in node:
                    cs += self.build_stiled_content(node['textRun'])
        # logger.info('GoogleDockConverter.get_content_from_element Content got::: ' + cs)
        return cs

    # Parse table
    def parse_table(self, tb):
        c = ''
        if not self.c_part:
            self.create_new_part_dict()
            self.c_part['title'] = 'Table'
        trs = tb['tableRows']
        tbc = ''
        for tr in trs:
            rc = ''
            tcs = tr['tableCells']
            for tc in tcs:
                cs = self.parse_table_ceil(tc)
                cs = self.td_format.format(cs)
                rc += cs
            rc = self.tr_format.format(rc)
            tbc += rc
        c = self.table_format.format(tbc)
        self.c_part['content'] += c

    # Parse table ceil content
    def parse_table_ceil(self, tc):
        result = ''
        for ce in tc['content']:
            cp = ce['paragraph']
            result = self.get_content_from_element(cp)
        return result

    # Retrieve objects

    # Retrieve image to element
    def retrieve_image_to_element(self, node):
        string = ''
        link = ''
        io = node['inlineObjectElement']
        if 'inlineObjectId' in io:
            ioid = io['inlineObjectId']
            if 'inlineObjects' in self.source_json:
                ioBlock = self.source_json['inlineObjects']
                if ioid in ioBlock:
                    cd = ioBlock[ioid]
                    logger.info('Image data found!!!')
                    ip = cd['inlineObjectProperties']['embeddedObject']['imageProperties']
                    if 'sourceUri' in ip:
                        link = ip['sourceUri']
                    elif 'contentUri' in ip:
                        link = ip['contentUri']
                    if not link == '':
                        # logger.info('Inline object link retrieved:: ' + link)
                        string = self.image_format.format(link)
        return string

    # Retrieve list settings
    def retrieve_list_settings(self, tr):
        list_id = tr['bullet']['listId']
        lists_block = self.source_json['lists']
        lpr = lists_block[list_id]
        lp = lpr['listProperties']['nestingLevels'][0]
        result = {
            'numeric': 0,
            'startNumber': lp['startNumber'],
            'glyphSymbol': ''
        }
        if 'glyphType' in lp:
            result['numeric'] = 1
        if 'glyphSymbol' in lp:
            result['glyphSymbol'] = lp['glyphSymbol']
        return result

    # Different check content methods
    # Check full text structure
    def check_ready_text_structure(self):
        if not self.text_structure['title'] and not len(self.text_structure['parts']):
            logger.error('All elements of the text structure are empty!!!')
            return False
        elif not self.text_structure['title'] and len(self.text_structure['parts']):
            self.text_structure['title'] = self.text_structure['parts'][0]['title']
        return True

    # Different format methods
    # Format automatically generated title
    def format_auto_title(self, con: str):
        atl = self.app_conf.auto_title_max_length
        con = con[0:atl]
        # DO IT!!!
        return con

    @staticmethod
    def convert_string_break(s):
        # s = s.strip()
        s = replace_by_list(get_line_separators_list(), '<br/>', s)
        return s

    # Put styles to string
    def build_stiled_content(self, tr):
        if 'content' in tr:
            # logger.info('GoogleDockConverter.build_stiled_content textRun node:: ' + str(tr))
            ccs = tr['content']
            ts = tr['textStyle']
            ccs = self.convert_string_break(ccs)
            if 'link' in ts:
                ts['underline'] = False
                url = ts['link']['url']
                ccs = self.linc_format.format(ccs, url)
            closer = ''
            if 'bullet' in tr:
                l_res = self.format_list_el(tr)
                css = l_res['cont']
                sett = l_res['set']
                if self.list_started == 0:
                    if sett['numeric'] == 0:
                        self.list_opener = '<ul>'
                    else:
                        self.list_opener = '<ol>'
                    css = self.list_opener + css
                self.start_list()
                return css
            else:
                if self.list_started == 1:
                    if self.list_opener == '<ul>':
                        closer = '</ul>'
                    if self.list_opener == '<ol>':
                        closer = '</ol>'
                    self.stop_list()
            for key in ts:
                if ts[key]:
                    if key == 'baselineOffset':
                        key = ts[key]
                    fa = key + '_format'
                    logger.info('Format key detected::' + fa + ' ' + str(ts))
                    if hasattr(self, fa):
                        fs = getattr(self, fa)
                        ccs = fs.format(ccs)
            # logger.info('GoogleDockConverter.build_stiled_content Content stylised:: ' + ccs)
            return closer + ccs

    # start list
    def start_list(self):
        if self.list_started == 0:
            self.list_started = 1

    # stop list
    def stop_list(self):
        if self.list_started == 1:
            self.list_started = 0

    # Build list element
    def format_list_el(self, tr):
        result = ''
        cont = tr['content']
        ls = self.retrieve_list_settings(tr)
        logger.info('GoogleDockConverter.format_list_el listSettings:: ' + str(ls))
        lif = self.li_format
        result = {
            'cont': lif.format(cont),
            'set': ls
        }
        return result


# Class converting site entity to epub
class EpubConverter:
    simple_html_format = u'<html><body>{content}</html></body>'
    chapter_html_format = u'<html><body><h2>{title}</h2><div="content_body">{content}</div></html></body>'
    image_content_format = u'<p><img src="{image_name}"></p>'
    image_subtitle_format = u'<p class="subtitle"><b>{image_subtitle}</b></p>'
    image_name_format = u'<p class="name"><i>{image_name}</i></p>'
    footnote_link_format = '<a href="#fn{id}" id="fnref{id}" epub:type="noteref">[{id}]</a>'
    footnote_format = '''
        <aside id="fn{id}" epub:type="footnote">
            <p>{content}</p>
            <a href="#fnref{id}">↩</a>
        </aside>
    '''
    source = None
    source_type = ''
    ebook = None
    ebook_identifier = ''
    result = ''
    error = None
    error_code = 0
    lang = 'ru'
    books_path = ''
    result_path = ''
    chapters_list = []
    current_chapter = {
        'name': '',
        'chapter_cover_item': None,
        'sub_chapters': []
    }
    spine = []
    toc = []
    authors_list = []

    def clear_all(self):
        self.source = None
        self.source_type = ''
        self.ebook = None
        self.ebook_identifier = ''
        self.result = ''
        self.error = None
        self.error_code = 0
        self.lang = 'ru'
        self.books_path = ''
        self.result_path = ''
        self.chapters_list = []
        self.current_chapter = {
            'name': '',
            'chapter_cover_item': None,
            'sub_chapters': []
        }
        self.spine = []
        self.toc = []
        self.authors_list = []

    def __call__(self, entity):
        from .models import Text, Book
        self.clear_all()
        self.source = entity
        if entity.lang:
            self.lang = entity.lang
        self.create_ebook(entity)
        logger.info('EpubConverter. Ebook created with ID ' + self.ebook_identifier)
        if type(self.source) is Book:
            logger.info('EpubConverter for Book  ' + entity.__str__())
            self.source_type = 'Book'
            self.convert_book(self.source)
        elif type(self.source) is Text:
            logger.info('EpubConverter for Text  ' + entity.__str__())
            self.source_type = 'Text'
            self.convert_text(self.source)
        else:
            self.error_code = 1
            self.error = 'Wrong epub source format!'
        self.create_book_navigation()
        self.finish_ebook()
        if not self.error:
            self.write_epub_file()
            self.result = self.get_epub_link()
        else:
            logger.error(self.error)
        return self.result

    def new_current_chapter(self):
        self.current_chapter = {
            'name': '',
            'chapter_cover_item': None,
            'sub_chapters': []
        }

    def convert_book(self, book):
        logger.info('Converting book in epub')
        self.add_authors_to_book(book)
        for text in book.full_text_list.iterator():
            self.convert_text_in_book(text)

    def convert_text_in_book(self, text):
        self.new_current_chapter()
        self.create_chapter_cover(text)
        tpl = text.text_full_parts_list
        self.current_chapter['name'] = text.title
        for p in tpl.iterator():
            self.create_text_chapter(p)
        self.chapters_list.append(self.current_chapter)

    def create_chapter_cover(self, text):
        st = '<div class="chapter_cover_content">'
        st += '<h1 class="chapter_cover_header">' + text.title + '</h1>'
        if text.about:
            st += '<quote class="chapter_cover_about">' + text.about + '</quote>'
        st += '</div>'
        content = self.simple_html_format.format(content=st)
        file_name = 'text_id_' + str(text.id) + '.xhtml'
        item = epub.EpubHtml(title=text.title,
                             file_name=file_name)
        item.set_content(content)
        self.current_chapter['chapter_cover_item'] = item
        self.spine.append(item)
        self.ebook.add_item(item)

    def wrap_html_content(self, p):
        return self.chapter_html_format.format(content=p.content, title=p.title)

    def create_text_chapter(self, p):
        title = p.title
        content = p.content
        if p.image:
            self.add_image(p)
            ic = self.build_image_content(p)
            content += ic
        # Обработка сносок
        #content = self.process_footnotes(content)
        #content = self.wrap_html_content(p)
        file_name = 'part_id_' + str(p.id) + '.xhtml'
        it = clear_all_tags(title)
        item = epub.EpubHtml(title=it,
                             file_name=file_name)
        item.set_content(content)
        self.current_chapter['sub_chapters'].append(item)
        self.spine.append(item)
        self.ebook.add_item(item)
        logger.info('Epub chapter content created:: ' + str(item.get_content()))

    def add_image(self, p):
        image_path = p.image.full_path
        image_content = open(image_path, 'rb').read()
        image_ext = str(pathlib.Path(image_path).suffix)
        image_ext = image_ext.replace('.', '')
        image_name = self.build_image_name(p)
        media_type = 'image/' + image_ext
        img = epub.EpubImage()
        img.file_name = image_name
        img.media_type = media_type
        img.set_content(image_content)
        self.ebook.add_item(img)

    def build_image_content(self, p):
        image_name = self.build_image_name(p)
        ic = self.image_content_format.format(image_name=image_name)
        if p.subtitle or p.name:
            ic = '<div>' + ic
            if p.subtitle:
                ic += self.image_subtitle_format.format(image_subtitle=p.subtitle)
            if p.name:
                ic += self.image_name_format.format(image_name=p.name)
            ic += '</div>'
        return ic

    def build_image_name(self, p):
        image_path = p.image.full_path
        return 'static/' + str(pathlib.Path(image_path).name)

    def convert_text(self, text):
        logger.info('Converting text in epub')
        self.add_author_to_text()
        self.convert_text_in_book(text)

    def create_ebook(self, entity):
        self.gen_ebook_identifier()
        self.ebook = epub.EpubBook()
        self.ebook.set_identifier(self.ebook_identifier)
        self.ebook.set_language(self.lang)
        self.ebook.set_title(entity.title)
        self.add_cover(entity)
        self.add_meta_data(entity)
        return self.ebook

    def add_cover(self, entity):
        if entity.image:
            cover_path = entity.image.full_path
            c_name = str(pathlib.Path(cover_path).name)
            self.ebook.set_cover(c_name, open(cover_path, 'rb').read())
            self.spine.append('cover')

    def add_meta_data(self, entity):
        if not entity.description:
            return
        self.ebook.add_metadata('DC', 'description', entity.description)

    def gen_ebook_identifier(self):
        self.ebook_identifier = str(self.source.alias) + '_' + str(self.source.id)
        return self.ebook_identifier

    def add_author_to_text(self):
        self.ebook.add_author(self.source.author.full_name)

    def add_authors_to_book(self, book):
        al = book.authors
        for a in al.iterator():
            self.ebook.add_author(a.full_name)
            self.authors_list.append(a.full_name)
        logger.info('Books author list::' + str(self.authors_list))
        return self.ebook

    def write_epub_file(self):
        self.books_path = settings.MEDIA_ROOT + '/books'
        self.result_path = self.books_path + '/' + self.ebook_identifier + '.epub'
        epub.write_epub(self.result_path, self.ebook, {})

    def get_epub_link(self):
        return settings.MEDIA_URL + 'books/' + self.ebook_identifier + '.epub'

    def create_book_navigation(self):
        self.spine.append('nav')
        for chapter in self.chapters_list:
            sn = clear_all_tags(chapter['name'])
            cs = [
                epub.Section(sn, chapter['chapter_cover_item'].file_name),
                chapter['sub_chapters']
            ]
            self.toc.append(cs)
        self.ebook.toc = self.toc
        self.ebook.spine = self.spine
        self.ebook.add_item(epub.EpubNcx())
        self.ebook.add_item(epub.EpubNav())
        return

    def finish_ebook(self):
        self.add_styles()
        return

    def add_styles(self):
        css_item = epub.EpubItem()
        css_item.file_name = 'style/epub.css'
        css_item.media_type = 'text/css'
        css_item.content = self.get_css_content()
        self.ebook.add_item(css_item)

    @staticmethod
    def get_css_content():
        conf = get_app_config()
        version = conf.js_app_version
        if hasattr(settings, 'STATIC_ROOT') and settings.STATIC_ROOT:
            spd = settings.STATIC_ROOT
        else:
            spd = settings.STATICFILES_DIRS[0]
        css_path = spd + '/app' + version + '/css/epub.css'
        return open(css_path, 'rb').read()
    
    def process_footnotes(self, content):
        """Обработка сносок в контенте"""
        # Находим все сноски в формате %123fn (как в вашем коде)
        footnotes = []
        footnote_section = ''
        
        # Регулярное выражение для поиска сносок
        pattern = r'%(\d+)fn'
        
        # Находим все сноски
        matches = re.finditer(pattern, content)
        for match in matches:
            fn_id = match.group(1)
            # Заменяем метку сноски на ссылку
            content = content.replace(
                f'%{fn_id}fn',
                self.footnote_link_format.format(id=fn_id)
            )
            
            # Находим содержимое сноски (предполагая, что оно находится в формате %123fa...fa%%)
            fn_pattern = f'%{fn_id}fa(.*?)fa%%'
            fn_match = re.search(fn_pattern, content)
            if fn_match:
                fn_content = fn_match.group(1)
                footnotes.append((fn_id, fn_content))
                # Удаляем оригинальный текст сноски
                content = re.sub(fn_pattern, '', content)
        
        # Если есть сноски, добавляем их в конец
        if footnotes:
            footnote_section = '<hr/><section epub:type="footnotes">'
            for fn_id, fn_content in footnotes:
                footnote_section += self.footnote_format.format(
                    id=fn_id,
                    content=fn_content
                )
            footnote_section += '</section>'
            
        return content + footnote_section
