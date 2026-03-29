from django.db import models
from django.forms import ModelForm
from texts.abstracts_forms import AbstractForm
from .models import Image
import logging

logger = logging.getLogger('fileLogger')


# Image Form
class ImageForm(AbstractForm):
    class Meta:
        model = Image
        fields = ['image', 'title', 'description', 'order', 'image_link']
