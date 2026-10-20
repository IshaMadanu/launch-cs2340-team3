from django.db.models import Q
from accounts.models import Profile
from .models import Notification


def search_profiles(q):
    """Candidates matching q on skills, location, projects, headline, bio, work, education.
    Respects each candidate's privacy toggles."""
    q = (q or "").strip()
    profiles = Profile.objects.filter(user__account__role="candidate")

    if q:
        profiles = profiles.filter(
            (Q(skills__name__icontains=q) & Q(skills__skills_visible=True))
            | (Q(location__icontains=q) & Q(location_visible=True))
            | (Q(projects__name__icontains=q) & Q(projects__visible=True))
            | (Q(projects__description__icontains=q) & Q(projects__visible=True))
            | (Q(headline__icontains=q) & Q(headline_visible=True))
            | Q(bio__icontains=q)
            | (Q(work_experiences__company__icontains=q) & Q(work_experiences__visible=True))
            | (Q(work_experiences__description__icontains=q) & Q(work_experiences__visible=True))
            | (Q(educations__institution__icontains=q) & Q(educations__visible=True))
        )

    return profiles.distinct().order_by("-updated_at")


def check_new_matches(user):
    """Create a Notification for every candidate matching a saved search
    that this recruiter hasn't been notified about yet."""
    for saved in user.saved_searches.all():
        already = list(saved.notifications.values_list("profile_id", flat=True))
        new = search_profiles(saved.query).exclude(id__in=already)
        Notification.objects.bulk_create(
            [Notification(recruiter=user, saved_search=saved, profile=p) for p in new]
        )