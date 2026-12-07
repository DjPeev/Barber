from datetime import datetime
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Barber, Booking, Service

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