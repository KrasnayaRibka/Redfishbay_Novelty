from django.db import models
from django.conf import settings
import os
from django.apps import apps
from django.core import validators
from texts.absract_models import AbstractModel
import logging
from django.dispatch import receiver
from django.utils.translation import gettext as _
from operator import itemgetter, attrgetter, methodcaller
import datetime

logger = logging.getLogger('fileLogger')


class Image(AbstractModel):
    # Attributes
    image = models.ImageField(upload_to='images')
    title = models.CharField(max_length=512, blank=True)
    description = models.CharField(max_length=1024, blank=True)
    created = models.DateTimeField(auto_created=True)
    updated = models.DateTimeField(auto_now=True)
    order = models.PositiveIntegerField(null=True, blank=True)
    image_link = models.CharField(max_length=1024, null=True, blank=True)

    def __str__(self):
        return self.title

    @property
    def img_to_json(self):
        res = {
            'image': str(self.image),
            'title': self.title,
            'description': self.description,
            'order': str(self.order)

        }
        return str(res)

    @property
    def full_path(self):
        return settings.MEDIA_ROOT +'/' + str(self.image)


# Deletes file from filesystem
# when corresponding 'MediaFile' object is deleted.
@receiver(models.signals.post_delete, sender=Image)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    if instance.image:
        if os.path.isfile(instance.image.path):
            os.remove(instance.image.path)


# Deletes old file from filesystem
# when corresponding 'MediaFile' object is updated with new file.
@receiver(models.signals.pre_save, sender=Image)
def auto_delete_file_on_change(sender, instance, **kwargs):
    if not instance.pk:
        return False

    try:
        old_file = Image.objects.get(pk=instance.pk).image
    except Image.DoesNotExist:
        return False

    new_file = instance.image
    if not old_file == new_file:
        if os.path.isfile(old_file.path):
            os.remove(old_file.path)
