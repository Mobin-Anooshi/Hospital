from django.contrib import admin

from insurance.models import BaseInsurance, InsuranceType


@admin.register(InsuranceType)
class InsuranceTypeAdmin(admin.ModelAdmin):
    """Admin registration for InsuranceType."""

    list_display = ("title", "created_at")
    search_fields = ("title",)


@admin.register(BaseInsurance)
class BaseInsuranceAdmin(admin.ModelAdmin):
    """Admin registration for BaseInsurance."""

    list_display = ("user", "insurance_type", "insurance_number", "franchise", "status", "start_date", "end_date")
    search_fields = ("user__email", "insurance_number", "insurance_type__title")
    list_filter = ("status", "insurance_type")
