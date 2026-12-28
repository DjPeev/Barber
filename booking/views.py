from django.shortcuts import render
from django.shortcuts import get_object_or_404, redirect, render 
from .models import Service, Barber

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
    return render(request, "booking/slot_list.html",{"service":service,"barber":barber})
