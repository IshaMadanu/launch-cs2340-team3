from django.shortcuts import render

# Create your views here.
import smtplib

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMessage
from django.shortcuts import get_object_or_404, redirect, render

# The one tie to the inbox app: reuses its visibility-aware name/card helper
# so recruiters only see what the candidate chose to show.
from inbox.cards import display_for, is_recruiter

from .forms import EmailForm

User = get_user_model()

# Each recruiter may send at most EMAIL_LIMIT emails per EMAIL_WINDOW seconds.
EMAIL_LIMIT = 10
EMAIL_WINDOW = 60 * 60


@login_required
def send_email(request, username):
    # Enforced in the view (not just by hiding the button): anyone can type the URL.
    if not is_recruiter(request.user):
        raise PermissionDenied

    candidate = get_object_or_404(User, username=username)
    if candidate == request.user or is_recruiter(candidate):
        raise PermissionDenied

    # Replies go to the recruiter's company email; without one, a reply would go nowhere.
    reply_to = request.user.account.company_email
    if not reply_to:
        messages.error(request, "Add a company email to your account so candidates can reply.")
        return redirect("jobs.candidate_search")

    # The candidate's address is used here on the server only; it is never shown to the recruiter.
    if not candidate.email:
        messages.error(request, "This candidate hasn't added an email address yet.")
        return redirect("jobs.candidate_search")

    candidate_name, card = display_for(request.user, candidate)

    if request.method == "POST":
        form = EmailForm(request.POST)
        if form.is_valid():
            key = f"emailer:sent:{request.user.pk}"
            cache.add(key, 0, EMAIL_WINDOW)  # starts the window only if one isn't already running

            if cache.get(key, 0) >= EMAIL_LIMIT:
                messages.error(request, "You've reached the hourly email limit. Please try again later.")
            else:
                account = request.user.account
                sender = request.user.get_full_name() or request.user.username
                company = account.company_name or "a recruiter"
                body = (
                    f"{form.cleaned_data['body']}\n\n"
                    f"--\nSent through Launch by {sender} ({company}). "
                    "Reply to this email to respond to them directly."
                )

                email = EmailMessage(
                    subject=form.cleaned_data["subject"],
                    body=body,
                    to=[candidate.email],  # from_email defaults to DEFAULT_FROM_EMAIL
                    reply_to=[reply_to],
                )
                try:
                    email.send()
                except (smtplib.SMTPException, OSError) as exc:
                    print("EMAIL ERROR:", repr(exc))   # temporary, remove once it works
                    messages.error(request, "The email couldn't be sent. Please try again.")
                else:
                    cache.incr(key)
                    messages.success(request, f"Email sent to {candidate_name}.")
                    return redirect("jobs.candidate_search")
    else:
        form = EmailForm()

    return render(
        request,
        "emailer/send_email.html",
        {"form": form, "candidate_name": candidate_name, "card": card},
    )