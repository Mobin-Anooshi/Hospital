from django.contrib import admin

from hospital.models import Address, Hospital


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    """Admin registration for Address."""

    list_display = ("street", "city", "state", "postal_code", "country")
    search_fields = ("street", "city", "state", "postal_code")
    list_filter = ("city", "state", "country")


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    """Admin registration for Hospital."""

    list_display = ("title", "phone_number", "website", "visit_reserve_fee", "created_at")
    search_fields = ("title", "phone_number")
    list_filter = ("created_at",)
