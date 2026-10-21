from django.db import models
from django.contrib.auth.models import User
from launch.geocoding import geocode_address


# Create your models here.
class Job(models.Model):
    recruiter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="jobs"
    )

    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255)
    salary = models.IntegerField()
    skills = models.TextField()
    location = models.TextField()
    description = models.TextField()
    image = models.ImageField(upload_to='job_images/')

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    WORK_TYPE_CHOICES = [
        ('remote', 'Remote'),
        ('onsite', 'On-site'),
        ('hybrid', 'Hybrid'),
    ]

    work_type = models.CharField(
        max_length=10,
        choices=WORK_TYPE_CHOICES,
        default='onsite'
    )

    visa_sponsorship = models.BooleanField(default=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._location_snapshot = self.__dict__.get("location")

    def save(self, *args, **kwargs):
        location = (self.location or "").strip()
        changed = location != (self._location_snapshot or "").strip()
        missing = self.latitude is None or self.longitude is None

        if location and (missing or changed):
            coords = geocode_address(location)
            if coords:
                self.latitude, self.longitude = coords
                uf = kwargs.get("update_fields")
                if uf is not None:
                    kwargs["update_fields"] = set(uf) | {"latitude", "longitude"}

        super().save(*args, **kwargs)
        self._location_snapshot = self.location

    def __str__(self):
        return str(self.id) + ' - ' + self.title

class CartItem(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='cart_items'
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='cart_items'
    )

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'job')

    def __str__(self):
        return self.user.username + ' - ' + self.job.title

class Application(models.Model):

    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('review', 'Review'),
        ('interview', 'Interview'),
        ('offer', 'Offer'),
        ('closed', 'Closed'),
    ]

    id = models.AutoField(primary_key=True)
    note = models.TextField(max_length=500)
    date = models.DateTimeField(auto_now_add=True)

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='applied'
    )

    def __str__(self):
        return str(self.id) + ' - ' + self.job.title
    
class Report(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewed', 'Reviewed'),
        ('dismissed', 'Dismissed'),
    ]

    reporter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='submitted_reports'
    )

    reported_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reports_received',
        null=True,
        blank=True
    )

    reported_job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='reports_received',
        null=True,
        blank=True
    )

    reason = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.reason

class SavedSearch(models.Model):
    recruiter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_searches")
    query = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("recruiter", "query")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recruiter.username}: {self.query}"

class Notification(models.Model):
    recruiter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    saved_search = models.ForeignKey(SavedSearch, on_delete=models.CASCADE, related_name="notifications")
    profile = models.ForeignKey("accounts.Profile", on_delete=models.CASCADE, related_name="match_notifications")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("saved_search", "profile")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recruiter.username} <- {self.profile} ({self.saved_search.query})"