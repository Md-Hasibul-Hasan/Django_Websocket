# from channels.generic.websocket import WebsocketConsumer, AsyncWebsocketConsumer
# from asgiref.sync import async_to_sync
# import json


# class MyWebsocketConsumer(WebsocketConsumer):

#     def connect(self):
#         print("WebSocket connected...")
#         print('Channel layer:', self.channel_layer)
#         print('Channel name:', self.channel_name)

#         self.group_name = self.scope['url_route']['kwargs']['grp_name']

#         async_to_sync(self.channel_layer.group_add)(
#             self.group_name,
#             self.channel_name
#         )

#         self.accept()

#     def receive(self, text_data=None, bytes_data=None):
#         print('Server get the message sender...', text_data)
#         data = json.loads(text_data)  # string to dict
#         message = data['msg']
#         async_to_sync(self.channel_layer.group_send)(
#             self.group_name,
#             {
#                 'type': 'chat.message',
#                 'message': message
#             }
#         )

#     def chat_message(self, event):
#         message = event['message']
#         print('Sending message to client:', message)
#         self.send(text_data=json.dumps({'msg': message})) # dict to string

#     def disconnect(self, close_code):
#         print('WebSocket disconnected...', close_code)
#         async_to_sync(self.channel_layer.group_discard)(
#             self.group_name,
#             self.channel_name
#         )


# class MyAsyncWebsocketConsumer(AsyncWebsocketConsumer):

#     async def connect(self):
#         print("WebSocket connected...")
#         print('Channel layer:', self.channel_layer)
#         print('Channel name:', self.channel_name)

#         self.group_name = self.scope['url_route']['kwargs']['grp_name']

#         await self.channel_layer.group_add(
#             self.group_name,
#             self.channel_name
#         )
#         await self.accept()

#     async def receive(self, text_data=None, bytes_data=None):
#         print('Server get the message sender...', text_data)
#         data = json.loads(text_data)  # string to dict
#         message = data['msg']

#         await self.channel_layer.group_send(
#             self.group_name,
#             {
#                 'type': 'chat.message',
#                 'message': message
#             }
#         )

#     async def chat_message(self, event):
#         message = event['message']
#         print('Sending message to client:', message)
#         await self.send(text_data=json.dumps({'msg': message})) # dict to string

#     async def disconnect(self, close_code):
#         print('WebSocket disconnected...', close_code)
#         await self.channel_layer.group_discard(
#             self.group_name,
#             self.channel_name
#         )




'''

# Connecting database and authentication with WebSocket with WebsocketConsumer, AsyncWebsocketConsumer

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


'''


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