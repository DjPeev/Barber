from datetime import datetime, timedelta
from django.utils import timezone
from .models import Booking

SLOT_STEP = timedelta(minutes=60)

def get_available_slots(barber,service,day,now=None):
    """Return the free start times for this barber and service on the given day."""
    now= now or timezone.now()
    duration = timedelta(minutes=service.duration_minutes) 
    tz=timezone.get_current_timezone()

    taken = list(
        Booking.objects.filter(barber=barber, start__date=day)
        .exclude(status=Booking.Status.CANCELLED)
        .values_list("start","end")
    )

    slots=[]
    for hours in barber.working_hours.filter(weekday=day.weekday()):
        slot = datetime.combine(day, hours.start_time, tzinfo=tz)
        closing = datetime.combine(day, hours.end_time, tzinfo=tz)

        while slot + duration <= closing:
            slot_end = slot + duration
            is_free = all(slot_end <= start or slot >= end for start, end in taken)
            if slot > now and is_free:
                slots.append(slot)
            slot += SLOT_STEP
    
    return slots
 