import time

from django.core.management.base import BaseCommand
from django.db.models import Q

from accounts.models import Profile
from jobs.models import Job
from launch.geocoding import geocode_address


class Command(BaseCommand):
    help = "Geocode jobs and profiles that are missing latitude/longitude."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-geocode everything, even rows that already have coords.",
        )

    def handle(self, *args, **opts):
        force = opts["force"]
        missing = Q(latitude__isnull=True) | Q(longitude__isnull=True)

        jobs = Job.objects.exclude(location="")
        profiles = Profile.objects.exclude(location="")
        if not force:
            jobs = jobs.filter(missing)
            profiles = profiles.filter(missing)

        for label, qs, model in (("job", jobs, Job), ("profile", profiles, Profile)):
            ok = bad = 0
            for obj in qs:
                coords = geocode_address(obj.location)
                if coords:
                    model.objects.filter(pk=obj.pk).update(
                        latitude=coords[0], longitude=coords[1]
                    )
                    ok += 1
                else:
                    bad += 1
                    self.stdout.write(self.style.WARNING(
                        f"  could not geocode {label} {obj.pk}: {obj.location!r}"
                    ))
                time.sleep(0.05)
            self.stdout.write(self.style.SUCCESS(f"{label}s: {ok} geocoded, {bad} failed"))