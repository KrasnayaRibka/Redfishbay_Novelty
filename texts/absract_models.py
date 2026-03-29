from datetime import datetime
from django.db import models
from django.apps import apps
import logging
from django.core.serializers.json import DjangoJSONEncoder
from itertools import chain
from django.utils.translation import gettext as _
import json
from .converters import flatten_list

import sys

logger = logging.getLogger('fileLogger')


class AbstractModel(models.Model):
    class Meta:
        abstract = True

    @staticmethod
    def get_instance_of_model(app_name, class_name):
        conf = apps.get_app_config(app_name)
        return conf.get_model(class_name)

    def save(self, *args, **kwargs):
        self.before_save()
        super().save(*args, **kwargs)
        self.after_save()

    def before_save(self):
        if hasattr(self, 'created'):
            if not getattr(self, 'created'):
                self.created = datetime.now()
        if hasattr(self, 'updated'):
            self.updated = datetime.now()

    def after_save(self):
        return True

    def delete(self, *args, **kwargs):
        self.before_delete()
        super().delete(*args, **kwargs)
        self.after_save()

    def before_delete(self):
        return True

    def after_delete(self):
        return True

    @property
    def to_dict(self):
        opts = self._meta
        data = {}
        for f in chain(opts.concrete_fields, opts.private_fields):
            data[f.name] = f.value_from_object(self)
        for f in opts.many_to_many:
            data[f.name] = [i.id for i in f.value_from_object(self)]
        return data

    @property
    def to_json(self):
        cd = self.to_dict
        return self.something_to_json(cd)

    def some_fields_to_json(self, fl):
        d = {}
        for f in fl:
            d[f] = getattr(self, f)
        return self.something_to_json(d)

    @staticmethod
    def query_set_to_json(qs):
        rl = []
        for item in qs:
            rl.append(dict(item))
        rl.sort(key=AbstractModel.sort_by_order)
        return AbstractModel.something_to_json(rl)

    @staticmethod
    def sort_by_order(e):
        if 'order_in_book' in e:
            return e['order_in_book']
        if 'order' in e:
            return e['order']
        return e['id']

    @staticmethod
    def something_to_json(o):
        return json.dumps(o,
                          sort_keys=True,
                          indent=1,
                          cls=DjangoJSONEncoder)

    @staticmethod
    def get_empty_neighbors():
        return {
            'prev': '',
            'next': '',
            'len': 0
        }

    @staticmethod
    def get_neighbors_in_pool(
            pool: models.QuerySet,
            needle: models.Model,
            return_field: str = '') -> dict:
        result = AbstractModel.get_empty_neighbors()
        vl = list(pool.values_list('id', flat=True))
        c_ind = vl.index(needle.id)
        p_ind = c_ind - 1
        n_ind = c_ind + 1
        p_len = pool.count()
        result['len'] = p_len
        if p_ind >= 0:
            p_id = vl[p_ind]
            if return_field == '':
                result['prev'] = pool.get(id=p_id)
            elif return_field == 'index':
                result['prev'] = p_ind + 1
            else:
                pm = pool.get(id=p_id)
                result['prev'] = pm[return_field]

        if n_ind <= p_len - 1:
            n_id = vl[n_ind]
            if return_field == '':
                result['next'] = pool.get(id=n_id)
            elif return_field == 'index':
                result['next'] = n_ind + 1
            else:
                nm = pool.get(id=n_id)
                result['next'] = nm[return_field]
        return result

    @staticmethod
    def get_neighbors_in_list(pool: list, needle: models.Model, qs: models.QuerySet, return_field: str = ''):
        result = AbstractModel.get_empty_neighbors()
        vl = flatten_list(pool, 'id')
        c_ind = vl.index(needle.id)
        p_ind = c_ind - 1
        n_ind = c_ind + 1
        p_len = len(pool)
        result['len'] = p_len
        if p_ind >= 0:
            p_id = vl[p_ind]
            if return_field == '':
                result['prev'] = qs.get(id=p_id)
            elif return_field == 'index':
                result['prev'] = p_ind + 1
            else:
                pm = qs.get(id=p_id)
                result['prev'] = getattr(pm, return_field)

        if n_ind <= p_len - 1:
            n_id = vl[n_ind]
            if return_field == '':
                result['next'] = qs.get(id=n_id)
            elif return_field == 'index':
                result['next'] = n_ind + 1
            else:
                nm = qs.get(id=n_id)
                result['next'] = getattr(nm, return_field)
        # DO IT!!!
        return result

    @staticmethod
    def get_app_config():
        return apps.get_app_config('texts')


    @staticmethod
    def append_qs_to_list(qs, li=None):
        if not li:
            li = []
        for el in qs.iterator():
            nl = [el]
            li = list(set(li + nl))
        return li

