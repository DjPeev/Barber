from datetime import date, timedelta 
from django.shortcuts import get_object_or_404, redirect, render 
from django.utils import timezone
from .models import Service, Barber
from .services import get_available_slots
DAYS_AHEAD=14

def service_list(request):
    services=Service.objects.filter(is_active=True)
    return render(request, "booking/service_list.html", {"services": services})

def barber_list(request,service_id):
    service= get_object_or_404(Service, pk=service_id, is_active=True)
    barbers= Barber.objects.filter(is_active=True)

    if len(barbers) == 1:
        return redirect("booking:slots", service_id, barbers[0].id)

    return render(request, "booking/barber_list.html",{"service":service,"barbers":barbers})

def slot_list(request, service_id, barber_id):
    service=get_object_or_404(Service,pk=service_id,is_active=True)
    barber=get_object_or_404(Barber,pk=barber_id, is_active=True)
    today=timezone.localdate()
    days=[today + timedelta(days=i) for i in range(DAYS_AHEAD)]
    try:
        day=date.fromisoformat(request.GET.get("date",""))
    except ValueError:
        day=today
    if day not in days:
        day = today
    slots=get_available_slots(barber, service, day)
    context={"service":service,"barber":barber,"days":days,"day":day,"slots":slots}
    return render(request, "booking/slot_list.html",context)
