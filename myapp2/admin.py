from django.contrib import admin
from .models import Group, Chat

# Register your models here.

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'message', 'timestamp')
    list_filter = ('group', 'timestamp')
    search_fields = ('message',)
