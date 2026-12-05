# Django WebSocket with Channels

A collection of learning notes and examples for WebSocket connections, group chat, database persistence, and authentication with Django Channels.

## Table of Contents

- [Project Setup](#project-setup)
- [Basic WebSocket Consumers](#basic-websocket-consumers)
- [Channel Layers](#channel-layers)
- [Group Chat](#group-chat)
- [Database and Authentication](#database-and-authentication)
- [Generic Consumers](#generic-consumers)
- [Database-backed Generic Chat](#database-backed-generic-chat)
- [JSON WebSocket Consumers](#json-websocket-consumers)

## Project Setup

### Dependencies and Django Project

```shell
uv add django djangorestframework channels[daphne]

uv run django-admin startproject config .

uv run python manage.py startapp myapp
```

### `settings.py`

```python
INSTALLED_APPS = [
    'channels',
    'daphne',
    ..........
    'myapp',
]

ASGI_APPLICATION = 'config.asgi.application'
```


### `asgi.py`

```python
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
import myapp.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# application = get_asgi_application()
application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": URLRouter(
        myapp.routing.ws_urlpatterns
    )
})
```


## Basic WebSocket Consumers

### `myapp/consumers.py`

```python
# Sync Consumer
from channels.consumer import SyncConsumer
from channels.exceptions import StopConsumer


class MySyncConsumer(SyncConsumer):

    # client -> server (websocket.connect)
    def websocket_connect(self, event):
        print('websocket connected:', event)

        # server -> client (websocket.accept)
        self.send({
            'type': 'websocket.accept'
        })

    # client -> server (websocket.receive)
    def websocket_receive(self, event):
        msg = event.get('text', None)
        print('websocket received:', msg)

        # server -> client (websocket.send)
        self.send({
            'type': 'websocket.send',
            'text': f"server->client: {msg}"
        })


    # client -> server (websocket.disconnect)
    def websocket_disconnect(self, event):
        print('websocket disconnected:', event['code'])

        # server -> client (websocket.close)
        # self.send({
        #     'type': 'websocket.close'
        # }) 
        # no need to send close message, just raise StopConsumer

        raise StopConsumer()
```



```python
# Async Consumer

from channels.consumer import AsyncConsumer
from channels.exceptions import StopConsumer

class MyAsyncConsumer(AsyncConsumer):

    # client -> server (websocket.connect)
    async def websocket_connect(self, event):
        print('websocket connected:', event)

        # server -> client (websocket.accept)
        await self.send({
            'type': 'websocket.accept'
        })

    # client -> server (websocket.receive)
    async def websocket_receive(self, event):
        msg = event.get('text', None)
        print('websocket received:', msg)

        # server -> client (websocket.send)
        await self.send({
            'type': 'websocket.send',
            'text': f"server->client: {msg}"
        })


    # client -> server (websocket.disconnect)
    async def websocket_disconnect(self, event):
        print('websocket disconnected:', event['code'])

        raise StopConsumer()
```


### `myapp/routing.py`

```python
from django.urls import path
from . import consumers

ws_urlpatterns = [
    path('ws/sc/', consumers.MySyncConsumer.as_asgi()),
    path('ws/ac/', consumers.MyAsyncConsumer.as_asgi()),
]
```



## Channel Layers

Channels supports two channel layer backends:

1. Redis channel layer
2. In-memory channel layer

Install the Redis package and start a local Redis server:

```shell
uv add channels-redis

docker run --rm -d --name redis-c1 -p 6380:6379 redis:7
```

Configure the channel layer in `settings.py`:

```python
redis_url = "redis://127.0.0.1:6380/0"

# redis_url = None

if redis_url is not None:

    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [redis_url],
            },
        },
    }

else:

    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        },
    }
```




## Group Chat

### Static group name

Synchronous consumer:

```python
# Sync Consumer
from channels.consumer import SyncConsumer
from channels.exceptions import StopConsumer
from asgiref.sync import async_to_sync


class MySyncConsumer(SyncConsumer):

    def websocket_connect(self, event):
        print('websocket connected:', event)
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)

        self.group_name = 'mygroup'
        async_to_sync(self.channel_layer.group_add)(
            self.group_name,
            self.channel_name
        )

        self.send({
            'type': 'websocket.accept'
        })

    def websocket_receive(self, event):
        msg = event.get('text', None)

        async_to_sync(self.channel_layer.group_send)(
            self.group_name,
            {
                'type': 'chat.message',
                'message': msg
            }
        )

    def chat_message(self, event):
        msg = event.get('message', None)
        print('chat message:', msg)

        self.send({
            'type': 'websocket.send',
            'text': msg
        })

    def websocket_disconnect(self, event):
        print('websocket disconnected:', event)

        async_to_sync(self.channel_layer.group_discard)(
            self.group_name,
            self.channel_name
        )

        raise StopConsumer()
```


Asynchronous consumer:

```python
# Async Consumer
from channels.consumer import AsyncConsumer
from channels.exceptions import StopConsumer


class MyAsyncConsumer(AsyncConsumer):

    async def websocket_connect(self, event):
        print('websocket connected:', event)
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)

        self.group_name = 'mygroup'
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.send({
            'type': 'websocket.accept'
        })

    async def websocket_receive(self, event):
        msg = event.get('text', None)

        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'chat.message',
                'message': msg
            }
        )

    async def chat_message(self, event):
        msg = event.get('message', None)
        print('chat message:', msg)

        await self.send({
            'type': 'websocket.send',
            'text': msg
        })

    async def websocket_disconnect(self, event):
        print('websocket disconnected:', event)

        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

        raise StopConsumer()
```


### Dynamic group name

Read the room name from the URL and use it as the channel group name:

```python
ws_urlpatterns = [
    path('ws/sc/<str:room_name>/', consumers.MySyncConsumer.as_asgi()),
    path('ws/ac/<str:room_name>/', consumers.MyAsyncConsumer.as_asgi()),
]

# self.group_name = 'mygroup'
self.group_name = self.scope['url_route']['kwargs']['room_name']
```



## Database and Authentication

### `asgi.py`

```python
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import myapp.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# application = get_asgi_application()
application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            myapp.routing.ws_urlpatterns
        )
    )
})
```


### `myapp/models.py`

```python
from django.db import models

class ChatGroup(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Chat(models.Model):
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    group = models.ForeignKey('ChatGroup', on_delete=models.CASCADE, related_name='chats')

    def __str__(self):
        return self.message
```


### `myapp/consumers.py`

```python
# Sync Consumer
import json

from channels.consumer import SyncConsumer
from channels.exceptions import StopConsumer
from asgiref.sync import async_to_sync

from .models import ChatGroup, Chat


class MySyncConsumer(SyncConsumer):

    def websocket_connect(self, event):
        print('websocket connected:', event)
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)

        self.group_name = self.scope['url_route']['kwargs']['room_name']
        async_to_sync(self.channel_layer.group_add)(
            self.group_name,
            self.channel_name
        )

        self.send({
            'type': 'websocket.accept'
        })

    def websocket_receive(self, event):
        msg = event.get('text', None) # string message from client
        data = json.loads(msg) # convert string to dict

        print('authenticated user:', self.scope['user'])

        if  self.scope['user'].is_authenticated:

            data['user'] = self.scope['user'].username
            
            group = ChatGroup.objects.get(name=self.group_name)
            chat = Chat.objects.create(message=data['message'], group=group)

            print('all data:', data)

            async_to_sync(self.channel_layer.group_send)(
                self.group_name,
                {
                    'type': 'chat.message',
                    'message': json.dumps(data) # string message to send to group
                }
            )

        else:
            print('User is not authenticated. Message not saved or sent.')
            self.send({
                'type': 'websocket.send',
                'text': json.dumps({'message': 'User is not authenticated. Login required.'})
            })

    def chat_message(self, event):
        msg = event.get('message', None)
        print('chat message:', msg)

        self.send({
            'type': 'websocket.send',
            'text': msg
        })

    def websocket_disconnect(self, event):
        print('websocket disconnected:', event)

        async_to_sync(self.channel_layer.group_discard)(
            self.group_name,
            self.channel_name
        )

        raise StopConsumer()
```


```python
# Async Consumer
from channels.consumer import AsyncConsumer
from channels.exceptions import StopConsumer
import json
from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from .models import ChatGroup, Chat


class MyAsyncConsumer(AsyncConsumer):

    async def websocket_connect(self, event):
        print('websocket connected:', event)
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)


        # self.group_name = 'mygroup'
        self.group_name = self.scope['url_route']['kwargs']['room_name']
        print('Group name:', self.group_name)
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.send({
            'type': 'websocket.accept'
        })

    async def websocket_receive(self, event):
        msg = event.get('text', None)
        data = json.loads(msg) # convert string to dict

        if self.scope['user'].is_authenticated:
            data['user'] = self.scope['user'].username

            group = await database_sync_to_async(ChatGroup.objects.get)(name=self.group_name)
            chat = await database_sync_to_async(Chat.objects.create)(message=data['message'], group=group)

            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'chat.message',
                    'message': json.dumps(data)
                }
            )

        else:
            print('User is not authenticated. Message not saved or sent.')
            await self.send({
                'type': 'websocket.send',
                'text': json.dumps({'message': 'User is not authenticated. Login required.'})
            })

    async def chat_message(self, event):
        msg = event.get('message', None)
        print('chat message:', msg)

        await self.send({
            'type': 'websocket.send',
            'text': msg
        })

    async def websocket_disconnect(self, event):
        print('websocket disconnected:', event)

        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

        raise StopConsumer()
```



## Generic Consumers

The generic WebSocket consumer types used in these examples are:

1. `WebsocketConsumer`
2. `AsyncWebsocketConsumer`
3. `JsonWebsocketConsumer`
4. `AsyncJsonWebsocketConsumer`

### Basic echo consumers

#### `myapp2/consumers.py`

```python
from channels.generic.websocket import WebsocketConsumer, AsyncWebsocketConsumer


class MyWebsocketConsumer(WebsocketConsumer):

    def connect(self):
        print("WebSocket connected...")
        self.accept()

    def receive(self, text_data=None, bytes_data=None):
        print('Received data from client...', text_data)
        self.send(text_data=f"Server received: {text_data}")

    def disconnect(self, close_code):
        print('WebSocket disconnected...', close_code)


class MyAsyncWebsocketConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        print("WebSocket connected...")
        await self.accept()

    async def receive(self, text_data=None, bytes_data=None):
        print('Received data from client...', text_data)
        await self.send(text_data=f"Server received: {text_data}")

    async def disconnect(self, close_code):
        print('WebSocket disconnected...', close_code)
```

#### `myapp2/routing.py`

```python
from django.urls import path
from . import consumers

ws_urlpatterns = [
    path('ws/wsc/', consumers.MyWebsocketConsumer.as_asgi()),
    path('ws/wac/', consumers.MyAsyncWebsocketConsumer.as_asgi())
]
```


## Database-backed Generic Chat

### Models

```python
from django.db import models

class Group(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name
    
class Chat(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='related_chats')
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.group.name}: {self.message[:20]}..."
```


### `myapp2/services.py`

```python
from .models import Group, Chat


def save_message(group_name, message):
    group, created = Group.objects.get_or_create(name=group_name)

    chat = Chat.objects.create(
        group=group,
        message=message
    )

    return chat


def get_chat_history(group_name):
    grp = Group.objects.filter(name=group_name).first()

    if grp is None:
        return []

    chats = grp.related_chats.order_by('timestamp')

    res = []
    for chat in chats:
        res.append({
            'id': chat.id,
            'message': chat.message,
            'timestamp': chat.timestamp.isoformat()
        })

    return res
```


### `config/asgi.py`

```python
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import myapp.routing
import myapp2.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# application = get_asgi_application()
application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            myapp.routing.ws_urlpatterns +
            myapp2.routing.ws_urlpatterns
        )
    )
})
```


### `myapp2/consumers.py`

```python
from channels.generic.websocket import WebsocketConsumer, AsyncWebsocketConsumer
from asgiref.sync import async_to_sync
from .services import save_message, get_chat_history
import json



class MyWebsocketConsumer(WebsocketConsumer):

    def connect(self):
        print("WebSocket connected...")
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)
        

        # Get and set group name from url
        self.group_name = self.scope['url_route']['kwargs']['grp_name']

        async_to_sync(self.channel_layer.group_add)(
            self.group_name,
            self.channel_name
        )

        self.accept()

        if not self.scope['user'].is_authenticated:
            self.send(text_data=json.dumps({
                'error': 'User is not authenticated'
            }))
            print('User is not authenticated')
            return

        # Fetch chat history from database and send to client
        history = get_chat_history(self.group_name)
        self.send(text_data=json.dumps({
            'type': 'chat_history',
            'history': history
        }))

    def receive(self, text_data=None, bytes_data=None):
        print('Server get the message sender...', text_data)

        data = json.loads(text_data) # string to dict
        message = data['msg'] # get message from dict key 'msg'

        if self.scope['user'].is_authenticated:
            
            # Save message to database
            chat = save_message(self.group_name, message)

            async_to_sync(self.channel_layer.group_send)(
                self.group_name,
                {
                    'type': 'chat.message',
                    'id': chat.id,
                    'message': chat.message,
                    'timestamp': chat.timestamp.isoformat()
                }
            )

        else:
            self.send(text_data=json.dumps({
                'error': 'User is not authenticated'
            }))

            print('User is not authenticated')

    def chat_message(self, event):
        print('Sending message to client:', event['message'])

        self.send(text_data=json.dumps({
            'id': event['id'],
            'msg': event['message'],
            'timestamp': event['timestamp']
        }))

    def disconnect(self, close_code):
        print('WebSocket disconnected...', close_code)

        async_to_sync(self.channel_layer.group_discard)(
            self.group_name,
            self.channel_name
        )




from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
import json

from .services import save_message


class MyAsyncWebsocketConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        print("WebSocket connected...")
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)

       
        # Get and set group name from url
        self.group_name = self.scope['url_route']['kwargs']['grp_name']

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

        if not self.scope['user'].is_authenticated:
            await self.send(text_data=json.dumps({
                'error': 'User is not authenticated'
            }))
            print('User is not authenticated')
            return

        # Fetch chat history from database and send to client
        history = await database_sync_to_async(get_chat_history)(self.group_name)
        await self.send(text_data=json.dumps({
            'type': 'chat_history',
            'history': history
        }))

    async def receive(self, text_data=None, bytes_data=None):
        print('Server get the message sender...', text_data)

        data = json.loads(text_data) # string to dict
        message = data['msg'] # get message from dict key 'msg'

        if self.scope['user'].is_authenticated:

            # Save message to database
            chat = await database_sync_to_async(save_message)(
                self.group_name,
                message
            )

            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'chat.message',
                    'id': chat.id,
                    'message': chat.message,
                    'timestamp': chat.timestamp.isoformat()
                }
            )

        else:
            await self.send(text_data=json.dumps({
                'error': 'User is not authenticated'
            }))
            print('User is not authenticated')

    async def chat_message(self, event):
        print('Sending message to client:', event['message'])

        await self.send(text_data=json.dumps({
            'id': event['id'],
            'msg': event['message'],
            'timestamp': event['timestamp']
        }))

    async def disconnect(self, close_code):
        print('WebSocket disconnected...', close_code)

        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )
```


### `myapp2/routing.py`

```python
from django.urls import path
from . import consumers

ws_urlpatterns = [
    path('ws/wsc/<str:grp_name>/', consumers.MyWebsocketConsumer.as_asgi()),
    path('ws/awsc/<str:grp_name>/', consumers.MyAsyncWebsocketConsumer.as_asgi())
]
```


## JSON WebSocket Consumers

### Synchronous JSON consumer

```python
from channels.generic.websocket import JsonWebsocketConsumer
from asgiref.sync import async_to_sync
from .services import save_message, get_chat_history


class MyJsonWebsocketConsumer(JsonWebsocketConsumer):

    def connect(self):
        print("WebSocket connected...")
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)

        # Get and set group name from url
        self.group_name = self.scope['url_route']['kwargs']['grp_name']

        async_to_sync(self.channel_layer.group_add)(
            self.group_name,
            self.channel_name
        )

        self.accept()

        if not self.scope['user'].is_authenticated:
            self.send_json({
                'error': 'User is not authenticated'
            })
            print('User is not authenticated')
            return

        # Fetch chat history from database and send to client
        history = get_chat_history(self.group_name)

        self.send_json({
            'type': 'chat_history',
            'history': history
        })

    def receive_json(self, content, **kwargs):
        print('Server get the message sender...', content)

        message = content['msg']

        if self.scope['user'].is_authenticated:

            # Save message to database
            chat = save_message(self.group_name, message)

            async_to_sync(self.channel_layer.group_send)(
                self.group_name,
                {
                    'type': 'chat.message',
                    'id': chat.id,
                    'message': chat.message,
                    'timestamp': chat.timestamp.isoformat()
                }
            )

    def chat_message(self, event):
        print('Sending message to client:', event['message'])

        self.send_json({
            'id': event['id'],
            'msg': event['message'],
            'timestamp': event['timestamp']
        })

    def disconnect(self, close_code):
        print('WebSocket disconnected...', close_code)

        async_to_sync(self.channel_layer.group_discard)(
            self.group_name,
            self.channel_name
        )
```



### Asynchronous JSON consumer

```python
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async

from .services import save_message, get_chat_history


class MyAsyncJsonWebsocketConsumer(AsyncJsonWebsocketConsumer):

    async def connect(self):
        print("WebSocket connected...")
        print('Channel layer:', self.channel_layer)
        print('Channel name:', self.channel_name)

        # Get and set group name from url
        self.group_name = self.scope['url_route']['kwargs']['grp_name']


        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

        if not self.scope['user'].is_authenticated:
            await self.send_json({
                'error': 'User is not authenticated'
            })
            print('User is not authenticated')
            return

        # Fetch chat history from database and send to client
        history = await database_sync_to_async(get_chat_history)(self.group_name)

        await self.send_json({
            'type': 'chat_history',
            'history': history
        })

    async def receive_json(self, content, **kwargs):
        print('Server get the message sender...', content)

        message = content['msg']

        if self.scope['user'].is_authenticated:

            # Save message to database
            chat = await database_sync_to_async(save_message)(
                self.group_name,
                message
            )

            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'chat.message',
                    'id': chat.id,
                    'message': chat.message,
                    'timestamp': chat.timestamp.isoformat()
                }
            )

    async def chat_message(self, event):
        print('Sending message to client:', event['message'])

        await self.send_json({
            'id': event['id'],
            'msg': event['message'],
            'timestamp': event['timestamp']
        })

    async def disconnect(self, close_code):
        print('WebSocket disconnected...', close_code)

        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )
```