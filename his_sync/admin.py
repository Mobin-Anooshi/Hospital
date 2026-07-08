from django.contrib import admin

from his_sync.models import (
    PatientBedridden,
    PatientDrug,
    PatientGivenService,
    PatientMarcoPacs,
    PatientReception,
    ServiceTypes,
)


@admin.register(PatientBedridden)
class PatientBedriddenAdmin(admin.ModelAdmin):
    """Admin registration for PatientBedridden (hospitalization records)."""

    list_display = ("his_id", "national_number", "code", "created_at")
    search_fields = ("his_id", "national_number", "code")


@admin.register(PatientDrug)
class PatientDrugAdmin(admin.ModelAdmin):
    """Admin registration for PatientDrug (prescribed drugs)."""

    list_display = ("document_id", "drug_complete_name", "referral_code", "created_at")
    search_fields = ("document_id", "drug_complete_name", "referral_code")


@admin.register(PatientGivenService)
class PatientGivenServiceAdmin(admin.ModelAdmin):
    """Admin registration for PatientGivenService (services delivered)."""

    list_display = ("service_name", "get_reception_id", "patient", "created_at")
    search_fields = ("service_name", "reception__reception_id")

    def get_reception_id(self, obj):
        return obj.reception.reception_id if obj.reception else "—"
    get_reception_id.short_description = "Reception ID"


@admin.register(PatientMarcoPacs)
class PatientMarcoPacsAdmin(admin.ModelAdmin):
    """Admin registration for PatientMarcoPacs (medical imaging)."""

    list_display = ("reception_code", "full_name", "national_no", "created_at")
    search_fields = ("reception_code", "full_name", "national_no")


@admin.register(PatientReception)
class PatientReceptionAdmin(admin.ModelAdmin):
    """Admin registration for PatientReception (check-in records)."""

    list_display = ("reception_id", "reception_code", "national_no", "created_at")
    search_fields = ("reception_id", "national_no")


@admin.register(ServiceTypes)
class ServiceTypesAdmin(admin.ModelAdmin):
    """Admin registration for ServiceTypes (service catalogue)."""

    list_display = ("service_id", "title", "service_code", "created_at")
    search_fields = ("title",)
