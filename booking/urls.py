from django.urls import path
from . import views 

app_name="booking"
urlpatterns=[
    path("",views.service_list,name="services"),
    path("<int:service_id>/", views.barber_list, name="barbers"),
    path("<int:service_id>/<int:barber_id>/",views.slot_list, name="slots"),

]