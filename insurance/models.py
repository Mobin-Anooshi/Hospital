from django.conf import settings
from django.db import models

from common.models import TimeStampedModel, UUIDModel


class InsuranceType(UUIDModel, TimeStampedModel):
    """Lookup table of insurance types (e.g. Tamin Ejtemaei, Darmani)."""

    title = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "insurance_types"
        verbose_name = "Insurance Type"
        verbose_name_plural = "Insurance Types"

    def __str__(self):
        return self.title


class BaseInsurance(UUIDModel, TimeStampedModel):
    """A patient's insurance policy."""

    class InsuranceStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        DE_ACTIVE = "DE_ACTIVE", "De Active"

    insurance_type = models.ForeignKey(
        InsuranceType,
        on_delete=models.CASCADE,
        related_name="base_insurances",
    )
    status = models.CharField(
        max_length=20,
        choices=InsuranceStatus.choices,
        default=InsuranceStatus.ACTIVE,
    )
    insurance_number = models.CharField(max_length=100, blank=True, default="")
    franchise = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.00
    )
    his_code = models.CharField(max_length=100, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="insurances",
    )

    class Meta:
        db_table = "base_insurances"
        verbose_name = "Base Insurance"
        verbose_name_plural = "Base Insurances"

    def __str__(self):
        return f"{self.insurance_type.title} - {self.user}"
