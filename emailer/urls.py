from django.urls import path

from . import views

app_name = "emailer"

urlpatterns = [
    path("send/<str:username>/", views.send_email, name="send"),
]