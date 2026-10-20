from django.urls import path

from . import views

app_name = "inbox"

urlpatterns = [
    path("", views.inbox_list, name="inbox_list"),
    path("<int:pk>/", views.conversation_detail, name="detail"),
    path("start/<str:username>/", views.start_conversation, name="start"),
]