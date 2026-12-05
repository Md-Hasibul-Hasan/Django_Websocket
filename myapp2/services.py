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