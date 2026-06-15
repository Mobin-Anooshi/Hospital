from decimal import Decimal

from django.db import models

from common.models import TimeStampedModel, UUIDModel


class Address(UUIDModel, TimeStampedModel):
    """Physical address (street, city, state, postal code, country)."""

    street = models.CharField(max_length=100)
    city = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=50)
    detail = models.CharField(max_length=50)
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )

    class Meta:
        db_table = "addresses"
        verbose_name = "Address"
        verbose_name_plural = "Addresses"

    def __str__(self):
        return f"{self.street}, {self.city}, {self.state}"


class Hospital(UUIDModel, TimeStampedModel):
    """Hospital entity with contact info and an optional address."""

    title = models.CharField(max_length=255, blank=True, default="")
    visit_reserve_fee = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    logo_url = models.URLField(max_length=500, blank=True, default="")
    domain_url = models.URLField(max_length=500, blank=True, default="")
    address = models.ForeignKey(
        Address,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="hospitals",
    )
    website = models.URLField(max_length=500, blank=True, default="")
    phone_number = models.CharField(max_length=20, blank=True, default="")

    class Meta:
        db_table = "hospitals"
        verbose_name = "Hospital"
        verbose_name_plural = "Hospitals"

    def __str__(self):
        return self.title
