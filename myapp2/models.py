from django.db import models

# Create your models here.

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
