from django.db.models import Q

from .models import Message


def unread_message_count(request):
    if not request.user.is_authenticated:
        return {"unread_message_count": 0}

    return {
        "unread_message_count": Message.objects.filter(
            Q(conversation__person_one=request.user)
            | Q(conversation__person_two=request.user),
            read_at__isnull=True,
        )
        .exclude(sender=request.user)
        .count()
    }
