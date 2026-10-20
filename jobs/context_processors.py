from .models import Notification
from .search import check_new_matches


def notification_count(request):
    user = request.user
    if user.is_authenticated and getattr(getattr(user, "account", None), "role", None) == "recruiter":
        check_new_matches(user)
        return {"unread_notification_count": Notification.objects.filter(recruiter=user, is_read=False).count()}
    return {}