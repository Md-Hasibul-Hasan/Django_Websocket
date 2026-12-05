from django.shortcuts import render
from .models import ChatGroup, Chat

# Create your views here.

def home(request):
    return render(request, 'myapp/index.html')
def room(request, room_name):
    group, created = ChatGroup.objects.get_or_create(name=room_name)

    chats = []

    if created:
        print(f'Created new chat group: {group.name}')
    else:
        chats = Chat.objects.filter(group=group).order_by('timestamp')



    return render(request, 'myapp/index2.html', {'room_name': room_name , 'chats': chats},)
