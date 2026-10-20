def is_recruiter(user):
    account = getattr(user, "account", None)
    return getattr(account, "role", None) == "recruiter"


def candidate_card(profile):
    """Only what the candidate has chosen to show recruiters."""
    card = {"name": "", "picture_url": "", "headline": "", "location": "", "school": "", "skills": []}
    if profile is None:
        return card

    if profile.name_visible:
        card["name"] = profile.full_name
    if profile.picture_visible and profile.profile_picture:
        card["picture_url"] = profile.profile_picture.url
    if profile.headline_visible:
        card["headline"] = profile.headline
    if profile.location_visible:
        card["location"] = profile.location

    # visible_educations / visible_skills already filter on the visibility checkboxes
    educations = profile.visible_educations
    if educations:
        card["school"] = educations[0].institution
    card["skills"] = [skill.name for skill in profile.visible_skills[:6]]

    return card


def display_for(viewer, other):
    """
    Return (display_name, card) for `other` as seen by `viewer`.

    Recruiters see a candidate only through the candidate's visibility
    settings ("Candidate" when the name is hidden). Anyone else, such as a
    candidate looking at a recruiter, just sees the plain name and no card.
    """
    if not is_recruiter(viewer):
        return other.get_full_name() or other.username, None

    # Profile.user has related_name="profile"; a missing profile gives None here.
    card = candidate_card(getattr(other, "profile", None))
    return card["name"] or "Candidate", card