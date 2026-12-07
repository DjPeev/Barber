from django.contrib import admin

from .models import Barber, Booking, Service, WorkingHours


class WorkingHoursInline(admin.TabularInline):
    model = WorkingHours
    extra = 0


@admin.register(Barber)
class BarberAdmin(admin.ModelAdmin):
    list_display = ["name", "is_active"]
    list_filter = ["is_active"]
    inlines = [WorkingHoursInline]


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "duration_minutes", "price", "is_active"]
    list_editable = ["price", "is_active"]

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["start", "barber", "service", "first_name", "last_name", "phone", "status"]
    list_filter = ["status", "barber", "start"]
    search_fields = ["first_name", "last_name", "phone", "email"]
    date_hierarchy = "start"
    readonly_fields = ["end", "created_at"]
    list_select_related = ["barber", "service"]