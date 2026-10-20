from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Application, Job


class ApplyViewTests(TestCase):
    def setUp(self):
        self.candidate = User.objects.create_user(
            username='candidate',
            password='test-password',
        )
        self.job = Job.objects.create(
            recruiter=User.objects.create_user(
                username='recruiter',
                password='test-password',
            ),
            title='Software Engineer',
            salary=100000,
            skills='Python',
            location='Atlanta',
            description='Build software.',
        )
        self.client.force_login(self.candidate)

    def test_submitting_application_creates_one_record_and_one_success_message(self):
        response = self.client.post(
            reverse('jobs.apply', args=[self.job.id]),
            {'note': 'I am interested in this role.'},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Application.objects.filter(
                user=self.candidate,
                job=self.job,
            ).count(),
            1,
        )
        self.assertEqual(
            [str(message) for message in response.context['messages']],
            ['Application submitted successfully!'],
        )
