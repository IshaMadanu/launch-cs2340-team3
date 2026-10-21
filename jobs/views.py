from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Job, CartItem, Application, SavedSearch, Notification, Report
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from .search import search_profiles, check_new_matches
from urllib.parse import urlencode
from accounts.models import Profile
from .forms import JobForm
from django.urls import reverse
from django.core.exceptions import PermissionDenied
from functools import wraps
from django.contrib import messages
from django.db.models import Q
from accounts.models import Profile
from django.conf import settings
from django.http import JsonResponse
from launch.geocoding import geocode_address
from django.core.cache import cache

# Create your views here.

#Recruiter:

def is_recruiter(user):
    return user.is_superuser or (getattr(user, 'account', None) and user.account.role == 'recruiter')

def recruiter_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        account = getattr(request.user, 'account', None)
        if not is_recruiter(request.user):
            messages.error(request, 'Must be a Recruiter to access this page')
            return redirect('jobs.index')
        return view_func(request, *args, **kwargs)
    return wrapper


@recruiter_required
def recruiter_jobs(request):
    jobs = list(request.user.jobs.all())
    
    candidates = (
        Profile.objects
        .filter(user__account__role='candidate')
        .select_related('user')
        .prefetch_related('skills')
    )

    for job in jobs:
        job_skills = {
            normalize_skill(skill)
            for skill in job.skills.split(',')
            if skill.strip()
        }

        matched_candidates = []

        for profile in candidates:
            candidate_skills = {
                normalize_skill(skill.name)
                for skill in profile.skills.all()
                if skill.skills_visible and skill.name.strip()
            }

            matched_skills = sorted(job_skills & candidate_skills)

            if matched_skills:
                profile.matched_skills = matched_skills
                profile.match_count = len(matched_skills)
                matched_candidates.append(profile)

        matched_candidates.sort(
            key=lambda profile: (
                -profile.match_count,
                profile.user.username.casefold(),
            )
        )
        job.recommended_candidates = matched_candidates[:5]


    return render(
        request, 
        'jobs/recruiter_jobs.html',
        {'title' : 'Job Postings',
         'jobs': jobs}
    )

@recruiter_required
def job_applicants(request, id):
    job = get_object_or_404(Job, id=id, recruiter=request.user)

    applications = (
        Application.objects
        .filter(job=job)
        .select_related('user', 'user__profile')
    )

    return render(request, 'jobs/job_applicants.html', {
        'job': job,
        'applications': applications,
    })


@recruiter_required
def applicant_detail(request, id, application_id):
    application = get_object_or_404(
        Application.objects.select_related('user', 'user__profile'),
        id=application_id,
        job__id=id,
        job__recruiter=request.user,
    )

    return render(request, 'jobs/applicant_detail.html', {
        'application': application,
        'profile': application.user.profile,
    })    


@recruiter_required
def application_pipeline(request, id):
    job = get_object_or_404(
        Job, id=id, recruiter=request.user
    )

    applications = list(
        Application.objects
        .filter(job=job)
        .select_related('user', 'user__profile', 'job')
        .prefetch_related(
            'user__profile__skills',
            'user__profile__educations'
        )
        .order_by('-date')
    )

    for application in applications:
        profile = getattr(application.user, 'profile', None)
        application.applicant_profile = profile

        if profile:
            application.skills_list = list(profile.skills.all())[:5]
            application.first_education = next(
                iter(profile.educations.all()), None
            )
        else:
            application.skills_list = []
            application.first_education = None

    return render(request, 'jobs/application_board.html', {
        'columns': build_application_board(applications),
        'page_title': 'Tracking your trajectory',
        'page_description': 'Use this candidate board to easily manage hiring stages!',
        'can_manage': True,
        'selected_job': job,
        'recruiter_jobs': request.user.jobs.all().order_by('title'),
    })


@recruiter_required
def update_application_status(request, application_id):
    if request.method != 'POST':
        return redirect('jobs.recruiter')

    application = get_object_or_404(
        Application,
        id=application_id,
        job__recruiter=request.user
    )

    stages = [
        'applied',
        'review',
        'interview',
        'offer',
        'closed',
    ]

    action = request.POST.get('action')

    if action == 'closed':
        application.status = 'closed'

    elif action == 'next':
        current_index = stages.index(application.status)

        if current_index < len(stages) - 1:
            application.status = stages[current_index + 1]

    else:
        messages.error(request, 'Invalid status action.')
        return redirect('jobs.pipeline', id=application.job.id)

    application.save(update_fields=['status'])

    messages.success(request, 'Application status updated.')

    return redirect('jobs.pipeline', id=application.job.id)

@recruiter_required
def create_job(request):
    if request.method == 'POST':
        form = JobForm(request.POST, request.FILES)

        if form.is_valid():
            job = form.save(commit=False)
            job.recruiter = request.user
            job.save()
            return redirect('jobs.recruiter')
    else: 
        form = JobForm() 
    

    return render(request, 'jobs/job_form.html', {
        'form' : form,
        'page_title': 'Post a Job',
        'editing': False,
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY,
    })



@recruiter_required
def edit_job(request, id):
    job = get_object_or_404(Job, id=id, recruiter=request.user)

    if request.method == 'POST':
        form = JobForm(request.POST, request.FILES, instance=job)

        if form.is_valid():
            form.save()
            return redirect('jobs.index')

    else:
        form = JobForm(instance=job)


    return render(request, 'jobs/job_form.html', {
        'form': form,
        'page_title': 'Edit Job',
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY,
        'editing': True,
    })

@recruiter_required
def delete_job(request, id):
    job = get_object_or_404(Job, id=id, recruiter=request.user)

    if request.method == 'POST':
        job.delete()

    return redirect('jobs.recruiter')

#Both:
def normalize_skill(skill):
    return skill.strip().casefold()


def index(request):
    jobs = Job.objects.all()

    search = request.GET.get('search', '')
    location = request.GET.get('location', '')
    min_salary = request.GET.get('min_salary', '')
    max_salary = request.GET.get('max_salary', '')
    work_type = request.GET.get('work_type', '')
    visa = request.GET.get('visa', '')

    if search:
        jobs = jobs.filter(
            Q(title__icontains=search) |
            Q(skills__icontains=search)
        )

    if location:
        jobs = jobs.filter(location__icontains=location)

    if min_salary:
        jobs = jobs.filter(salary__gte=min_salary)

    if max_salary:
        jobs = jobs.filter(salary__lte=max_salary)

    if work_type:
        jobs = jobs.filter(work_type=work_type)

    if visa == 'yes':
        jobs = jobs.filter(visa_sponsorship=True)
    elif visa == 'no':
        jobs = jobs.filter(visa_sponsorship=False)


    
    recommended_jobs = []

    is_candidate = (
        request.user.is_authenticated
        and getattr(getattr(request.user, 'account', None), 'role', None) == 'candidate'
    )

    if is_candidate:
        profile = Profile.objects.filter(user=request.user).prefetch_related('skills').first()

        if profile:
            candidate_skills = {
                normalize_skill(skill.name)
                for skill in profile.skills.all()
                if skill.name.strip()
            }

            for job in jobs:
                job_skills = {
                    normalize_skill(skill)
                    for skill in job.skills.split(',')
                    if skill.strip()
                }

                job.matched_skills = sorted(candidate_skills & job_skills)
                job.match_count = len(job.matched_skills)

            recommended_jobs = [
                job for job in jobs
                if job.match_count > 0
            ]
            recommended_jobs.sort(
                key=lambda job: (-job.match_count, job.title.casefold())
            )
            recommended_jobs = recommended_jobs[:5]


    template_data = {
        'title': 'Jobs',
        'jobs': jobs,
    
    }

    return render(request, 'jobs/index.html', {
        'template_data': template_data,
        'recommended_jobs': recommended_jobs,
        'show_recommendations': is_candidate,

    })

def show(request, id):
    job = Job.objects.get(id=id)
    template_data = {}
    template_data['title'] = job.title
    template_data['job'] = job
    return render(request, 'jobs/show.html',
                  {'template_data': template_data})

@login_required
def cart(request):
    cart_items = CartItem.objects.filter(
        user=request.user
    ).select_related('job')

    for item in cart_items:
        item.skills_list = [
            skill.strip()
            for skill in item.job.skills.split(',')
            if skill.strip()
        ]

    return render(request, 'jobs/cart.html', {
        'cart_items': cart_items
    })


@login_required
def addCart(request, id):
    job = get_object_or_404(Job, id=id)

    if request.method == 'POST':
        CartItem.objects.get_or_create(
            user=request.user,
            job=job
        )

    return redirect('jobs.cart')


@login_required
def remove_from_cart(request, id):
    cart_item = get_object_or_404(
        CartItem,
        user=request.user,
        job_id=id
    )

    if request.method == 'POST':
        cart_item.delete()

    return redirect('jobs.cart')

@login_required
def apply(request, id):
    job = get_object_or_404(Job, id=id)

    if request.method == 'POST':
        Application.objects.create(
            note=request.POST['note'],
            job=job,
            user=request.user
        )
        messages.success(request, 'Application submitted successfully!')
        return redirect('jobs.my_applications')

    return redirect('jobs.show', id=id)


def build_application_board(applications):
    columns = []

    for value, label in Application.STATUS_CHOICES:
        columns.append({
            'status': value,
            'label': label,
            'applications': [
                app for app in applications
                if app.status == value
            ]
        })

    return columns

@login_required
def my_applications(request):
    applications = list(
        Application.objects
        .filter(user=request.user)
        .select_related('job', 'job__recruiter')
        .order_by('-date')
    )

    for application in applications:
        application.skills_list = [
            skill.strip()
            for skill in application.job.skills.split(',')
            if skill.strip()
        ]

    columns = build_application_board(applications)

    return render(request, 'jobs/application_board.html', {
        'columns': columns,
        'page_title': 'Tracking your trajectory',
        'page_description': 'Track what stage your applications are in for different jobs!',
        'can_manage': False,
    })

# Report a user
@login_required
@require_POST
def report_user(request, username):
    reported_user = get_object_or_404(User, username=username)

    if reported_user == request.user:
        messages.error(request, "You cannot report yourself.")
        return redirect('detail_public', username=username)

    reason = request.POST.get('reason', '').strip()
    description = request.POST.get('description', '').strip()

    if not reason or len(reason) > 255:
        messages.error(request, "Please provide a valid reason.")
        return redirect('detail_public', username=username)

    Report.objects.create(
        reporter=request.user,
        reported_user=reported_user,
        reason=reason,
        description=description,
    )

    messages.success(request, "Report submitted successfully.")
    return redirect('detail_public', username=username)

@recruiter_required
def candidate_search_legacy(request):
    """
    Lets a recruiter search candidate profiles by skill, headline,
    bio, work experience, or education.
    """
    query = request.GET.get("q", "").strip()
    jobs = list(Job.objects.filter(recruiter=request.user))

    candidate_profiles = (
        Profile.objects
        .filter(user__account__role="candidate")
        .select_related("user")
        .prefetch_related("skills")
    )
    recommended_candidates = []

    for profile in candidate_profiles:
        candidate_skills = {
            normalize_skill(skill.name)
            for skill in profile.skills.all()
            if skill.skills_visible and skill.name.strip()
        }

        best_match = None

        for job in jobs:
            job_skills = {
                normalize_skill(skill)
                for skill in job.skills.split(",")
                if skill.strip()
            }
            matched_skills = sorted(candidate_skills & job_skills)

            if not matched_skills:
                continue

            if (
                best_match is None
                or len(matched_skills) > len(best_match["matched_skills"])
                or (
                    len(matched_skills) == len(best_match["matched_skills"])
                    and job.title.casefold() < best_match["job"].title.casefold()
                )
            ):
                best_match = {
                    "job": job,
                    "matched_skills": matched_skills,
                }
        if best_match:
            profile.recommended_job = best_match["job"]
            profile.matched_skills = best_match["matched_skills"]
            profile.match_count = len(best_match["matched_skills"])
            recommended_candidates.append(profile)

            recommended_candidates.sort(
        key=lambda profile: (
            -profile.match_count,
            profile.user.username.casefold(),
        )
    )

    results = Profile.objects.filter(
        user__account__role="candidate"
    )

    # results = Profile.objects.all()

    if query:
        results = results.filter(
            Q(skills__name__icontains=query)
            | Q(headline__icontains=query)
            | Q(bio__icontains=query)
            | Q(work_experiences__company__icontains=query)
            | Q(work_experiences__description__icontains=query)
            | Q(educations__institution__icontains=query)
        )

    results = (
        results
        .distinct()
        .prefetch_related(
            "skills",
            "educations",
            "work_experiences",
        )
    )

    
    return render(
        request,
        "jobs/candidate_search.html",
        {
            "query": query,
            "results": results,
            "recruiter_jobs": request.user.jobs.all().order_by('title'),
        },
    )


@login_required
def job_map(request):
    # fill any job missing coords (Job.save geocodes it)
    missing = (
        Job.objects
        .filter(Q(latitude__isnull=True) | Q(longitude__isnull=True))
        .exclude(location='')
        .exclude(work_type='remote')[:25]
    )
    for job in missing:
        job.save(update_fields=['latitude', 'longitude'])

    jobs = (
        Job.objects
        .exclude(latitude__isnull=True)
        .exclude(longitude__isnull=True)
    )

    jobs_data = [
        {
            'id': job.id,
            'title': job.title,
            'location': job.location,
            'salary': job.salary,
            'work_type': job.get_work_type_display(),
            'lat': job.latitude,
            'lng': job.longitude,
            'url': reverse('jobs.show', args=[job.id]),
        }
        for job in jobs
    ]

    return render(request, 'jobs/map.html', {
        'jobs_data': jobs_data,
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY,
    })


@login_required
def geocode_lookup(request):
    """Server-side address -> lat/lng for the map's address box (login + rate limited)."""
    # max 30 lookups per user per minute
    rate_key = f"geocode_rate:{request.user.id}"
    cache.add(rate_key, 0, 60)
    try:
        count = cache.incr(rate_key)
    except ValueError:
        count = 1
    if count > 30:
        return JsonResponse({'error': 'Too many lookups, try again in a minute'}, status=429)

    q = request.GET.get('q', '').strip()[:200]
    if not q:
        return JsonResponse({'error': 'Missing address'}, status=400)

    coords = geocode_address(q)
    if not coords:
        return JsonResponse({'error': 'Not found'}, status=404)

    return JsonResponse({'lat': coords[0], 'lng': coords[1]})

######################

CARD_PREFETCH = ("skills", "educations")

@recruiter_required
def candidate_search(request):
    job = request.user.jobs.order_by('title').first()

    if job:
        return redirect('jobs.pipeline', id=job.id)

    messages.info(request, 'Post a job to manage applications.')
    return redirect('jobs.recruiter')


@recruiter_required
def recruiter_dashboard(request):
    query = request.GET.get("q", "").strip()
    results = None
    recommended = []

    if query:
        results = list(search_profiles(query).prefetch_related(*CARD_PREFETCH))
    else:
        ids = list(
            Notification.objects.filter(recruiter=request.user, is_read=False)
            .values_list("profile_id", flat=True)
        )
        recommended = list(Profile.objects.filter(id__in=ids).prefetch_related(*CARD_PREFETCH)[:6])
        if not recommended:
            recommended = list(search_profiles("").prefetch_related(*CARD_PREFETCH)[:6])

    saved_searches = request.user.saved_searches.all()
    already_saved = bool(query) and saved_searches.filter(query__iexact=query).exists()

    return render(request, "jobs/dashboard.html", {
        "query": query,
        "results": results,
        "recommended": recommended,
        "saved_searches": saved_searches,
        "already_saved": already_saved,
    })


@recruiter_required
def save_search(request):
    if request.method != "POST":
        return redirect("jobs.dashboard")

    query = request.POST.get("q", "").strip()
    if not query:
        messages.error(request, "Type a search first, then save it.")
        return redirect("jobs.dashboard")

    _, created = SavedSearch.objects.get_or_create(recruiter=request.user, query=query)
    check_new_matches(request.user)

    if created:
        messages.success(request, f'Saved "{query}". You\'ll be notified when new candidates match.')
    else:
        messages.info(request, f'"{query}" is already saved.')

    return redirect(f"{reverse('jobs.dashboard')}?{urlencode({'q': query})}")


@recruiter_required
def delete_search(request, id):
    saved = get_object_or_404(SavedSearch, id=id, recruiter=request.user)
    if request.method == "POST":
        saved.delete()
    return redirect("jobs.notifications")


@recruiter_required
def notifications(request):
    check_new_matches(request.user)
    items = list(
        Notification.objects.filter(recruiter=request.user)
        .select_related("profile", "profile__user", "saved_search")
        .prefetch_related("profile__skills", "profile__educations")[:50]
    )
    # items is already evaluated, so "New" tags still show on this load
    Notification.objects.filter(recruiter=request.user, is_read=False).update(is_read=True)

    return render(request, "jobs/notifications.html", {
        "notifications": items,
        "saved_searches": request.user.saved_searches.all(),
    })

@recruiter_required
def candidate_map(request):
    applications = (
        Application.objects
        .filter(job__recruiter=request.user)
        .select_related('user', 'user__profile', 'job')
        .order_by('user_id')
    )

    candidates = {}
    skipped = set()

    for application in applications:
        user = application.user
        if user.id in skipped:
            continue

        entry = candidates.get(user.id)

        if entry is None:
            profile = getattr(user, 'profile', None)

            if (
                not profile
                or not profile.location_visible
                or not profile.location.strip()
            ):
                skipped.add(user.id)
                continue

            if profile.latitude is None or profile.longitude is None:
                profile.save(update_fields=['latitude', 'longitude'])

            if profile.latitude is None or profile.longitude is None:
                skipped.add(user.id)
                continue

            full_name = (
                f"{profile.first_name} {profile.last_name}".strip()
                if profile.name_visible
                else "Applicant"
            )

            entry = {
                'id': user.id,
                'name': full_name or 'Applicant',
                'location': profile.location.strip(),
                'lat': profile.latitude,
                'lng': profile.longitude,
                'jobs': [],
            }
            candidates[user.id] = entry

        if application.job.title not in entry['jobs']:
            entry['jobs'].append(application.job.title)

    return render(request, 'jobs/candidate_map.html', {
        'candidates_data': list(candidates.values()),
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY,
    })
    
###########

@login_required
@require_POST
def report_job(request, id):
    job = get_object_or_404(Job, id=id)

    if job.recruiter == request.user:
        messages.error(request, "You cannot report your own job.")
        return redirect('jobs.show', id=id)

    reason = request.POST.get('reason', '').strip()
    description = request.POST.get('description', '').strip()

    if not reason or len(reason) > 255:
        messages.error(request, "Please provide a valid reason.")
        return redirect('jobs.show', id=id)

    Report.objects.create(
        reporter=request.user,
        reported_job=job,
        reason=reason,
        description=description
    )

    messages.success(request, "Report submitted successfully.")
    return redirect('jobs.show', id=id)
