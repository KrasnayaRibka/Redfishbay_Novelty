from django.forms import ModelForm
import logging

logger = logging.getLogger('fileLogger')


class AbstractForm(ModelForm):
    class Meta:
        abstract = True

    def save(self, commit=True):
        self.before_save()
        super().save(commit=True)
        self.after_save()

    def before_save(self):
        return None

    def after_save(self):
        return None

    # Delete image
    def delete_image(self):
        if self.instance.image:
            self.instance.image.delete()
