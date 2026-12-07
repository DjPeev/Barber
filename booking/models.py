from django.db import models
from django.db.models import F,Q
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