from django.contrib import admin

from .models import Booking, ServiceItem


@admin.register(ServiceItem)
class ServiceItemAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "duration_minutes", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "service", "scheduled_at", "status"]
    list_filter = ["status"]
    list_select_related = ["customer", "service"]  # 列表頁也要避免 N+1
