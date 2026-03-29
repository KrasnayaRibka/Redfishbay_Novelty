from django.contrib import admin

# Register your models here.
from .models import Author, Text, Part, Book, Texttobook, Authortobook

admin.site.register(Author)
admin.site.register(Text)
admin.site.register(Part)
admin.site.register(Book)
admin.site.register(Texttobook)
admin.site.register(Authortobook)
