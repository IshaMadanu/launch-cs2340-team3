def is_recruiter(user):
    account = getattr(user, "account", None)
    return getattr(account, "role", None) == "recruiter"


def candidate_card(profile):
    # create card with info that the candidate has marked as visible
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

    # if the candidate has some visible educations then put the first one in their card
    educations = profile.visible_educations
    if educations:
        card["school"] = educations[0].institution

    return card


def display_for(viewer, other):
    # if viewer is not a recruiter, we can only see candidate name or username
    if not is_recruiter(viewer):
        return other.get_full_name() or other.username, None

    # otherwise, we can see name (or "Candidate", if name is not visible) and the card with the candidate's info
    card = candidate_card(getattr(other, "profile", None))
    return card["name"] or "Candidate", card