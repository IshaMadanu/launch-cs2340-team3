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

def _conversations_for(user):
    return Conversation.objects.filter(Q(person_one=user) | Q(person_two=user))

@login_required
def inbox_list(request):
    conversations = (
        _conversations_for(request.user)
        .select_related("person_one", "person_two")
        .annotate(
            last_message_at=Max("messages__created_at"),
            unread_count=Count(
                "messages",
                filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=request.user),
            ),
        )

        .filter(last_message_at__isnull=False)
        .order_by("-last_message_at")
    )

    for conversation in conversations:
       conversation.other = conversation.other_participant(request.user)
       conversation.other_name, _ = display_for(request.user, conversation.other)
        
    return render(request, "inbox/inbox_list.html", {"conversations": conversations})

@login_required
def conversation_detail(request, pk):
    conversation = get_object_or_404(
        _conversations_for(request.user).select_related("person_one", "person_two"),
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
 
    # Opening the thread marks the OTHER person's messages as read.
    conversation.messages.filter(read_at__isnull=True).exclude(
        sender=request.user
    ).update(read_at=timezone.now())

    other = conversation.other_participant(request.user)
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

    if other == request.user:
        raise PermissionDenied

    person_one, person_two = sorted([request.user, other], key=lambda u: u.pk)

    conversation, _ = Conversation.objects.get_or_create(
        person_one=person_one, person_two=person_two
    )
    return redirect("inbox:detail", pk=conversation.pk)