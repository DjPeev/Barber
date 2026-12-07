from datetime import timedelta

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Func, Q
from django.utils.translation import gettext_lazy as _

class Barber(models.Model):
    name=models.CharField(_("name"), max_length=100)
    bio = models.TextField(_("bio"), blank=True)
    is_active=models.BooleanField(_("active"),default=True)

    class Meta:
        ordering=["name"]
        verbose_name=_("barber")
        verbose_name_plural=_("barbers")

    def __str__(self):
        return self.name
class Service(models.Model):
    name=models.CharField(_("name"),max_length=100)
    duration_minutes=models.PositiveSmallIntegerField(_("duration (minutes)"), default=60)
    price=models.DecimalField(_("price"), max_digits=7,decimal_places=2)
    is_active= models.BooleanField(_("active"), default=True)

    class Meta:
        ordering=["name"]
        verbose_name=_("service")
        verbose_name_plural=_("services")
        constraints=[models.CheckConstraint(condition=Q(duration_minutes__gt=0), name="service_duration_positive",),]

    def __str__(self):
        return f"{self.name} ({self.duration_minutes}min)"

class WorkingHours(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, _("Monday")
        TUESDAY = 1, _("Tuesday")
        WEDNESDAY = 2, _("Wednesday")
        THURSDAY = 3, _("Thursday")
        FRIDAY = 4, _("Friday")
        SATURDAY = 5, _("Saturday")
        SUNDAY = 6, _("Sunday")

    barber = models.ForeignKey(
        Barber,
        on_delete=models.CASCADE,
        related_name="working_hours",
        verbose_name=_("barber"),
    )
    weekday = models.PositiveSmallIntegerField(_("weekday"), choices=Weekday.choices)
    start_time = models.TimeField(_("start time"))
    end_time = models.TimeField(_("end time"))

    class Meta:
        ordering = ["barber", "weekday", "start_time"]
        verbose_name = _("working hours")
        verbose_name_plural = _("working hours")
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="working_hours_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.barber}: {self.get_weekday_display()} {self.start_time:%H:%M}-{self.end_time:%H:%M}"

class TsTzRange(Func):
    """Builds a PostgreSQL timestamp range from two datetime columns."""

    function = "TSTZRANGE"
    output_field = DateTimeRangeField()


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", _("Confirmed")
        CANCELLED = "cancelled", _("Cancelled")

    barber = models.ForeignKey(
        Barber,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name=_("barber"),
    )
    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name=_("service"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
        verbose_name=_("user"),
    )
    first_name = models.CharField(_("first name"), max_length=50)
    last_name = models.CharField(_("last name"), max_length=50)
    email = models.EmailField(_("email"))
    phone = models.CharField(_("phone"), max_length=20)
    start = models.DateTimeField(_("start"))
    end = models.DateTimeField(_("end"))
    status = models.CharField(
        _("status"),
        max_length=10,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        ordering = ["start"]
        verbose_name = _("booking")
        verbose_name_plural = _("bookings")
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=F("start")),
                name="booking_end_after_start",
            ),
            # The database itself refuses two active bookings
            # for the same barber whose times overlap.
            ExclusionConstraint(
                name="booking_no_overlap",
                expressions=[
                    (TsTzRange("start", "end"), RangeOperators.OVERLAPS),
                    ("barber", RangeOperators.EQUAL),
                ],
                condition=~Q(status="cancelled"),
            ),
        ]

    def calculate_end(self):
        # The end time always follows from the service duration.
        if self.start and self.service_id:
            self.end = self.start + timedelta(minutes=self.service.duration_minutes)

    def clean(self):
        # Friendly check for forms. The ExclusionConstraint above is
        # the real guarantee, even if two clients click at the same moment.
        self.calculate_end()
        if not (self.end and self.barber_id) or self.status == self.Status.CANCELLED:
            return
        overlapping = (
            Booking.objects.filter(
                barber_id=self.barber_id,
                start__lt=self.end,
                end__gt=self.start,
            )
            .exclude(status=self.Status.CANCELLED)
            .exclude(pk=self.pk)
        )
        if overlapping.exists():
            raise ValidationError(_("This barber already has a booking at this time."))

    def save(self, *args, **kwargs):
        self.calculate_end()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.start:%d.%m.%Y %H:%M}"