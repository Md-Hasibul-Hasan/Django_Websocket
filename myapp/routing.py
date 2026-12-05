from django.urls import path
from . import consumers

ws_urlpatterns = [
    path('ws/sc/<str:room_name>/', consumers.MySyncConsumer.as_asgi()),
    path('ws/ac/<str:room_name>/', consumers.MyAsyncConsumer.as_asgi()),
]