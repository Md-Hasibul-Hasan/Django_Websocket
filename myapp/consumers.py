

# # Sync Consumer 
# from channels.consumer import SyncConsumer
# from channels.exceptions import StopConsumer


# class MySyncConsumer(SyncConsumer):

#     # client -> server (websocket.connect)
#     def websocket_connect(self, event):
#         print('websocket connected:', event)

#         # server -> client (websocket.accept)
#         self.send({
#             'type': 'websocket.accept'
#         })

#     # client -> server (websocket.receive)
#     def websocket_receive(self, event):
#         msg = event.get('text', None)
#         print('websocket received:', msg)
#         print('event:', event)

#         # server -> client (websocket.send)
#         self.send({
#             'type': 'websocket.send',
#             'text': f"server->client: {msg}"
#         })


#     # client -> server (websocket.disconnect)
#     def websocket_disconnect(self, event):
#         print('websocket disconnected:', event)

#         # server -> client (websocket.close)
#         # self.send({
#         #     'type': 'websocket.close'
#         # }) 
#         # no need to send close message, just raise StopConsumer

#         raise StopConsumer()



# # Async Consumer

# from channels.consumer import AsyncConsumer
# from channels.exceptions import StopConsumer

# class MyAsyncConsumer(AsyncConsumer):

#     # client -> server (websocket.connect)
#     async def websocket_connect(self, event):
#         print('websocket connected:', event)

#         # server -> client (websocket.accept)
#         await self.send({
#             'type': 'websocket.accept'
#         })

#     # client -> server (websocket.receive)
#     async def websocket_receive(self, event):
#         msg = event.get('text', None)
#         print('websocket received:', msg)

#         # server -> client (websocket.send)
#         await self.send({
#             'type': 'websocket.send',
#             'text': f"server->client: {msg}"
#         })


#     # client -> server (websocket.disconnect)
#     async def websocket_disconnect(self, event):
#         print('websocket disconnected:', event['code'])

#         raise StopConsumer()







# Topic: ChatApp with Static Group Name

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


