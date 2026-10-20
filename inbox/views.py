from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Max, Q
from django.utils import timezone
 
from .forms import MessageForm
from .models import Conversation
from .cards import display_for
# Create your views here.

User = get_user_model()

def conversations_for(user):
    # return all the conversations where the user is involved
    convos = Conversation.objects.filter(Q(person_one=user) | Q(person_two=user))
    return convos

@login_required
def inbox_list(request):
    conversations = (
        conversations_for(request.user)
        .select_related("person_one", "person_two")
        .annotate(
            last_message_at=Max("messages__created_at"),
            unread_count=Count(
                "messages",
                # set the unread message count to be the number of messages that are unread and that were not sent by the user
                filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=request.user),
            ),
        )

        .order_by("-last_message_at")
    )

    for conversation in conversations:
       conversation.other = conversation.message_reciever(request.user)
       conversation.other_name, _ = display_for(request.user, conversation.other)
        
    return render(request, "inbox/inbox_list.html", {"conversations": conversations})

@login_required
def conversation_detail(request, pk):
    conversation = get_object_or_404(
        conversations_for(request.user).select_related("person_one", "person_two"),
        pk=pk,
    )
 
    if request.method == "POST":
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user
            message.save()
            # Redirect after POST so a refresh doesn't resend the message.
            return redirect("inbox:detail", pk=conversation.pk)
    else:
        form = MessageForm()
 
    # Opening the thread marks the other person's messages as read
    conversation.messages.filter(read_at__isnull=True).exclude(
        sender=request.user
    ).update(read_at=timezone.now())

    other = conversation.message_reciever(request.user)
    other_name, card = display_for(request.user, other)
 
    return render(
        request,
        "inbox/conversation_detail.html",
        {
            "conversation": conversation,
            "other": other,
            "other_name": other_name,
            "card": card,
            "messages_list": conversation.messages.select_related("sender"),
            "form": form,
        },
    )

@login_required
def start_conversation(request, username):
    other = get_object_or_404(User, username=username)

    # so users can't message themselves
    if other == request.user:
        raise PermissionDenied

    conversation, _ = Conversation.objects.get_or_create(
        person_one=request.user, person_two=other
    )
    return redirect("inbox:detail", pk=conversation.pk)