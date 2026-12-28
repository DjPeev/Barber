from datetime import datetime, date, time
from zoneinfo import ZoneInfo
from io import StringIO
from django.urls import reverse 
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from datetime import datetime, date, time, timedelta
from django.utils import timezone

from .models import Barber, Booking, Service,WorkingHours
from .services import get_available_slots 

SOFIA = ZoneInfo("Europe/Sofia")


class BookingOverlapTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.barber = Barber.objects.create(name="Ivan")
        cls.other_barber = Barber.objects.create(name="Georgi")
        cls.haircut = Service.objects.create(
            name="Haircut", duration_minutes=60, price="20.00"
        )

    def book(self, hour, minute=0, barber=None):
        return Booking.objects.create(
            barber=barber or self.barber,
            service=self.haircut,
            first_name="Test",
            last_name="Client",
            email="client@example.com",
            phone="0888123456",
            start=datetime(2027, 1, 11, hour, minute, tzinfo=SOFIA),
        )

    def test_end_is_calculated_from_service_duration(self):
        booking = self.book(10)
        self.assertEqual(booking.end, datetime(2027, 1, 11, 11, 0, tzinfo=SOFIA))

    def test_overlapping_booking_for_same_barber_is_rejected(self):
        self.book(10)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.book(10, 30)

    def test_back_to_back_bookings_are_allowed(self):
        self.book(10)
        self.book(11)  # starts exactly when the first one ends
        self.assertEqual(Booking.objects.count(), 2)

    def test_same_time_with_another_barber_is_allowed(self):
        self.book(10)
        self.book(10, barber=self.other_barber)
        self.assertEqual(Booking.objects.count(), 2)

    def test_cancelled_booking_frees_the_slot(self):
        first = self.book(10)
        first.status = Booking.Status.CANCELLED
        first.save()
        self.book(10)
        self.assertEqual(Booking.objects.count(), 2)

    def test_clean_reports_overlap_with_a_friendly_error(self):
        self.book(10)
        second = Booking(
            barber=self.barber,
            service=self.haircut,
            first_name="Other",
            last_name="Client",
            email="other@example.com",
            phone="0888000000",
            start=datetime(2027, 1, 11, 10, 30, tzinfo=SOFIA),
        )
        with self.assertRaises(ValidationError):
            second.full_clean()


class AvailableSlotsTest(TestCase):
    MONDAY=date(2027, 1 ,11)
    BEFORE_MONDAY=datetime(2027, 1, 10, 12, 0, tzinfo=SOFIA)

    @classmethod
    def setUpTestData(cls):
        cls.barber =Barber.objects.create(name="Ivan")
        cls.other_barber = Barber.objects.create(name="Georgi")
        cls.haircut = Service.objects.create(
            name="Haircut", duration_minutes=60, price="20.00"
        )
        WorkingHours.objects.create(
            barber=cls.barber,
            weekday=WorkingHours.Weekday.MONDAY,
            start_time=time(9,0),
            end_time=time(21, 0),
        )

    def at(self, hour, minute=0):
        return datetime(2027,1,11,hour,minute,tzinfo=SOFIA)

    def book(self, hour, barber=None, status=Booking.Status.CONFIRMED):
        Booking.objects.create(
            barber=barber or self.barber,
            service=self.haircut,
            first_name="Test",
            last_name="Client",
            email="client@example.com",
            phone="0888123456",
            start=self.at(hour),
            status=status,
        )

    def slots(self, day=None, now=None):
        return get_available_slots(
            self.barber, self.haircut, day or self.MONDAY, now or self.BEFORE_MONDAY
        )

    def test_free_day_offers_every_half_hour_until_last_full_service(self):
        slots = self.slots()
        self.assertEqual(slots[0], self.at(9))
        self.assertEqual(slots[-1], self.at(20))
        self.assertEqual(len(slots), 12)

    def test_booked_time_is_not_offered(self):
        self.book(10)
        slots = self.slots()
        self.assertNotIn(self.at(10), slots)
        self.assertIn(self.at(9), slots)
        self.assertIn(self.at(11), slots)

    def test_cancelled_booking_does_not_block(self):
        self.book(10, status=Booking.Status.CANCELLED)
        self.assertIn(self.at(10), self.slots())

    def test_other_barbers_booking_does_not_block(self):
        self.book(10, barber=self.other_barber)
        self.assertIn(self.at(10), self.slots())

    def test_past_times_are_not_offered(self):
        slots = self.slots(now=self.at(14, 10))
        self.assertEqual(slots[0], self.at(15))

    def test_day_without_working_hours_is_empty(self):
        saturday = date(2027, 1, 16)
        self.assertEqual(self.slots(day=saturday), [])


class SeedCommandTests(TestCase):
    def test_seed_creates_starting_data(self):
        call_command("seed", stdout=StringIO())
        self.assertEqual(Barber.objects.count(), 1)
        self.assertEqual(Service.objects.count(), 2)
        self.assertEqual(WorkingHours.objects.count(), 5)

    def test_seed_can_run_twice_without_duplicates(self):
        call_command("seed", stdout=StringIO())
        call_command("seed", stdout=StringIO())
        self.assertEqual(Barber.objects.count(), 1)
        self.assertEqual(Service.objects.count(), 2)
        self.assertEqual(WorkingHours.objects.count(), 5)

class ServiceListTest(TestCase):
    def test_shows_only_active_services(self):
        Service.objects.create(name="Fade", price=20)
        Service.objects.create(name="Old cut", price=10, is_active=False)

        response=self.client.get(reverse("booking:services"))
        self.assertContains(response,"Fade")
        self.assertNotContains(response,"Old cut")

class BarberStepTest(TestCase):
    def setUp(self):
        self.service = Service.objects.create(name="Fade", price=20)
        self.ivan = Barber.objects.create(name="Ivan")
        self.url = reverse("booking:barbers", args=[self.service.id])

    def test_single_barber_is_skipped(self):
        response = self.client.get(self.url)
        self.assertRedirects(response,reverse("booking:slots", args=[self.service.id,self.ivan.id]))

    def test_two_barbers_are_listed(self):
        Barber.objects.create(name="Petar")
        response = self.client.get(self.url)
        self.assertContains(response, "Ivan")
        self.assertContains(response, "Petar")

        
class SlotStepTest(TestCase):
    def setUp(self):
        service=Service.objects.create(name="Fade",price=20)
        barber=Barber.objects.create(name="Ivan")
        self.tomorrow=timezone.localdate()+timedelta(days=1)
        WorkingHours.objects.create(
            barber=barber, weekday=self.tomorrow.weekday(),
            start_time=time(10,0), end_time=time(12,0),
        )
        self.url=reverse("booking:slots",args=[service.id,barber.id])

    def test_shows_free_time(self):
        response = self.client.get(self.url, {"date": self.tomorrow.isoformat()})
        self.assertContains(response,"10:00")
        self.assertContains(response,"11:00")
        self.assertNotContains(response,"12:00")

    def test_bad_date_falls_back_to_today(self):
        response=self.client.get(self.url,{"date":"abc"})
        self.assertEqual(response.context["day"],timezone.localdate())