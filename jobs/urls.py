from django.urls import path
from . import views
urlpatterns = [
    path('', views.index, name='jobs.index'),
    path('map/', views.job_map, name='jobs.map'),
    path('candidate-map/', views.candidate_map, name='jobs.candidate_map'),
    path('geocode/', views.geocode_lookup, name='jobs.geocode'),
    path('recruiter/', views.recruiter_jobs, name='jobs.recruiter'),
    path('create/', views.create_job, name='jobs.create'),
    path('<int:id>/edit/', views.edit_job, name='jobs.edit'),
    path('<int:id>/delete/', views.delete_job, name='jobs.delete'),
    path('<int:id>/', views.show, name='jobs.show'),
    path('my-applications/', views.my_applications, name='jobs.my_applications'),
    path('report/job/<int:id>/', views.report_job, name='jobs.report_job'),
    
    # Shopping cart
    path('cart/', views.cart, name='jobs.cart'),
    path('cart/add/<int:id>/', views.addCart, name='jobs.addCart'),
    path('cart/remove/<int:id>/', views.remove_from_cart, name='jobs.remove_from_cart'),
    path("candidates/search/", views.candidate_search, name="jobs.candidate_search"),

    # Application
    path(
        '<int:id>/pipeline/',
        views.application_pipeline,
        name='jobs.pipeline'
    ),
    path(
        'applications/<int:application_id>/status/',
        views.update_application_status,
        name='jobs.update_status'
    ),
    path(
        '<int:id>/applicants/',
        views.job_applicants,
        name='jobs.applicants'
    ),
    path(
        '<int:id>/applicants/<int:application_id>/',
        views.applicant_detail,
        name='jobs.applicant_detail'
    ),
    # Report users
    path(
        'report/user/<str:username>/',
        views.report_user,
        name='jobs.report_user'
    ),
    path('<int:id>/apply/', views.apply, name='jobs.apply'),

    path('dashboard/', views.recruiter_dashboard, name='jobs.dashboard'),
    path('notifications/', views.notifications, name='jobs.notifications'),
    path('searches/save/', views.save_search, name='jobs.save_search'),
    path('searches/<int:id>/delete/', views.delete_search, name='jobs.delete_search'),
]

