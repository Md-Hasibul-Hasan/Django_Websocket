from django.urls import path
from . import consumers

# ws_urlpatterns = [
#     path('ws/wsc/<str:grp_name>/', consumers.MyWebsocketConsumer.as_asgi()),
#     path('ws/awsc/<str:grp_name>/', consumers.MyAsyncWebsocketConsumer.as_asgi())
# ]



ws_urlpatterns = [
    path('ws/wsc/<str:grp_name>/', consumers.MyJsonWebsocketConsumer.as_asgi()),
    path('ws/awsc/<str:grp_name>/', consumers.MyAsyncJsonWebsocketConsumer.as_asgi())
]