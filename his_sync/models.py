from django.conf import settings
from django.db import models

from common.models import TimeStampedModel, UUIDModel, normalize_digits


class PatientBedridden(UUIDModel, TimeStampedModel):
    """HIS sync: patient bedridden (hospitalization) records."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="his_bedridden",
        db_index=True,
    )
    national_number = models.CharField(max_length=50, blank=True, default="")

    def save(self, *args, **kwargs):
        self.national_number = normalize_digits(self.national_number)
        super().save(*args, **kwargs)
    his_id = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=100, blank=True, default="")
    document_code = models.CharField(max_length=100, blank=True, default="")
    bed_code = models.CharField(max_length=100, blank=True, default="")
    referral_date = models.CharField(max_length=50, blank=True, default="")
    referral_code = models.CharField(max_length=100, blank=True, default="")
    referral_time = models.CharField(max_length=50, blank=True, default="")
    disease_code = models.CharField(max_length=100, blank=True, default="")
    release_date = models.CharField(max_length=50, blank=True, default="")
    must_pay = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    insurance_share_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sum_free_patient_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    insurance_supplementary_share_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    patient_share_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "patient_bedridden"
        verbose_name = "Patient Bedridden"
        verbose_name_plural = "Patient Bedridden"


class PatientDrug(UUIDModel, TimeStampedModel):
    """HIS sync: drugs prescribed to patients during a referral."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="his_drugs",
        db_index=True,
    )
    document_id = models.CharField(max_length=100, blank=True, default="")
    referral_document_id = models.CharField(max_length=100, blank=True, default="")
    root_document_id = models.CharField(max_length=100, blank=True, default="")
    document_code = models.CharField(max_length=100, blank=True, default="")
    inventory_id = models.CharField(max_length=100, blank=True, default="")
    document_answer_date = models.CharField(max_length=50, blank=True, default="")
    document_answer_time = models.CharField(max_length=50, blank=True, default="")
    referral_code = models.CharField(max_length=100, blank=True, default="")
    inquiry_code = models.CharField(max_length=100, blank=True, default="")
    part_name = models.CharField(max_length=255, blank=True, default="")
    drug_definition_id = models.CharField(max_length=100, blank=True, default="")
    insurance_name = models.CharField(max_length=255, blank=True, default="")
    drug_complete_name = models.CharField(max_length=500, blank=True, default="")
    patient_share_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    standard_code = models.CharField(max_length=100, blank=True, default="")
    drug_answer_quantity = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    drug_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    drug_total_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    drug_patient_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sum_insurance_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sum_patient_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    inventory_name = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "patient_drugs"
        verbose_name = "Patient Drug"
        verbose_name_plural = "Patient Drugs"


class PatientReception(UUIDModel, TimeStampedModel):
    """HIS sync: patient reception (check-in) records."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="his_receptions",
        db_index=True,
    )
    reception_id = models.CharField(max_length=100, unique=True)
    reception_code = models.BigIntegerField(null=True, blank=True)
    reception_date = models.CharField(max_length=50, blank=True, default="")
    reception_time = models.CharField(max_length=50, blank=True, default="")
    national_no = models.CharField(max_length=50, blank=True, default="")

    def save(self, *args, **kwargs):
        self.national_no = normalize_digits(self.national_no)
        super().save(*args, **kwargs)

    class Meta:
        db_table = "patient_receptions"
        verbose_name = "Patient Reception"
        verbose_name_plural = "Patient Receptions"


class PatientGivenService(UUIDModel, TimeStampedModel):
    """HIS sync: services given to a patient during a reception."""
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="his_given_services",
    )
    reception = models.ForeignKey(
        PatientReception,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="given_services",
        db_index=True,
    )
    global_reception_id = models.BigIntegerField(null=True, blank=True)
    service_id = models.CharField(max_length=100, blank=True, default="")
    service_name = models.CharField(max_length=500, blank=True, default="")
    service_parent_id = models.CharField(max_length=100, blank=True, default="")
    section_id = models.CharField(max_length=100, blank=True, default="")
    answer = models.TextField(blank=True, default="")
    answer_date = models.CharField(max_length=50, blank=True, default="")
    range_id = models.CharField(max_length=100, blank=True, default="")
    normal_range = models.CharField(max_length=500, blank=True, default="")
    unit_name = models.CharField(max_length=100, blank=True, default="")
    calculated_free_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    calculated_insurance_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    calculated_service_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    insurance_name = models.CharField(max_length=255, blank=True, default="")
    insurance_supplementary_name = models.CharField(max_length=255, blank=True, default="")
    pacs_code = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        db_table = "patient_given_services"
        verbose_name = "Patient Given Service"
        verbose_name_plural = "Patient Given Services"


class PatientMarcoPacs(UUIDModel, TimeStampedModel):
    """HIS sync: PACS (medical imaging) data for patients."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="his_pacs",
        db_index=True,
    )
    pacs_code = models.CharField(max_length=100, blank=True, default="")
    reception_id = models.BigIntegerField(null=True, blank=True)
    reception_code = models.CharField(max_length=100, unique=True)
    national_no = models.CharField(max_length=50, blank=True, default="")

    def save(self, *args, **kwargs):
        self.national_no = normalize_digits(self.national_no)
        super().save(*args, **kwargs)
    first_name = models.CharField(max_length=150, blank=True, default="")
    last_name = models.CharField(max_length=150, blank=True, default="")
    full_name = models.CharField(max_length=300, blank=True, default="")
    sex = models.CharField(max_length=20, blank=True, default="")
    birth_date = models.CharField(max_length=50, blank=True, default="")
    mobile_number = models.CharField(max_length=20, blank=True, default="")
    reception_date = models.CharField(max_length=50, blank=True, default="")
    reception_time = models.CharField(max_length=50, blank=True, default="")
    patient_type = models.CharField(max_length=100, blank=True, default="")
    referral_code = models.CharField(max_length=100, blank=True, default="")
    pacs_url = models.URLField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "patient_marco_pacs"
        verbose_name = "Patient Marco Pacs"
        verbose_name_plural = "Patient Marco Pacs"


class HisSyncRequest(UUIDModel, TimeStampedModel):
    """Tracks a patient's request to sync their data from the HIS API."""

    class SyncStatus(models.TextChoices):
        PENDING = "PENDING", "در انتظار"
        PROCESSING = "PROCESSING", "در حال پردازش"
        COMPLETED = "COMPLETED", "تکمیل شده"
        FAILED = "FAILED", "خطا"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="his_sync_requests",
    )
    national_id = models.CharField(max_length=10)
    status = models.CharField(
        max_length=20,
        choices=SyncStatus.choices,
        default=SyncStatus.PENDING,
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "his_sync_requests"
        verbose_name = "درخواست سینک HIS"
        verbose_name_plural = "درخواست‌های سینک HIS"

    def __str__(self):
        return f"{self.user.email} - {self.national_id} - {self.status}"


class ServiceTypes(UUIDModel, TimeStampedModel):
    """HIS sync: service type catalogue."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="his_service_types",
        db_index=True,
    )
    service_id = models.BigIntegerField(unique=True)
    service_code = models.BigIntegerField(null=True, blank=True)
    title = models.CharField(max_length=500, blank=True, default="")
    service_parent = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        db_table = "service_types"
        verbose_name = "Service Type"
        verbose_name_plural = "Service Types"
