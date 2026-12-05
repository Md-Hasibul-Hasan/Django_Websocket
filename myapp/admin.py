from django.contrib import admin
from .models import ChatGroup, Chat

# Register your models here.

@admin.register(ChatGroup)
class ChatGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('id', 'message', 'timestamp', 'group')
    search_fields = ('message',)
    list_filter = ('timestamp', 'group')
