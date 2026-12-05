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

