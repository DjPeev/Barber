from datetime import time
from django.core.management.base import BaseCommand
from django.db import transaction

from booking.models import Barber, Service, WorkingHours

SERVICES = [
    ("Подстригване", 60, "25.00"),
    ("Подстригване + брада", 60,"35.00"),
]

class Command(BaseCommand):
    help = "Create the starting barber, services and working hours. Safe to run again."

    @transaction.atomic
    def handle(self, *args, **options):
        barber,_=Barber.objects.get_or_create(name="Иван")

        for name, minutes, price in SERVICES:
            Service.objects.get_or_create(
                name=name,
                defaults={"duration_minutes":minutes,"price":price},

            )

        for weekday in range(WorkingHours.Weekday.MONDAY,WorkingHours.Weekday.FRIDAY + 1):
            WorkingHours.objects.get_or_create(
                barber=barber,
                weekday=weekday,
                defaults={"start_time":time(9,0),"end_time":time(21,0),}
            )
        self.stdout.write(self.style.SUCCESS("Starting data is ready"))