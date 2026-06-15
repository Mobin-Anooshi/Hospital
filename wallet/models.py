from django.conf import settings
from django.db import models

from common.models import TimeStampedModel, UUIDModel


class Wallet(UUIDModel, TimeStampedModel):
    """Wallet transaction record (visit payment, charge, refund, etc.)."""

    class PaymentStatus(models.TextChoices):
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        WAITING = "WAITING", "Waiting"
        WAITING_BANK = "WAITING_BANK", "Waiting Bank"
        WAITING_FOR_ADMIN = "WAITING_FOR_ADMIN", "Waiting For Admin"
        ALL = "ALL", "All"

    class TransactionType(models.TextChoices):
        VISIT = "VISIT", "Visit"
        CREDIT = "CREDIT", "Credit"
        CHARGE_ONLINE = "CHARGE_ONLINE", "Charge Online"
        CHARGE_BANK_RECEIPT = "CHARGE_BANK_RECEIPT", "Charge Bank Receipt"
        REVERSE_BY_ADMIN = "REVERSE_BY_ADMIN", "Reverse By Admin"
        MONEY_REQUEST = "MONEY_REQUEST", "Money Request"

    class MoneyRefType(models.TextChoices):
        VISIT = "VISIT", "Visit"
        LABORATORY_TESTS = "LABORATORY_TESTS", "Laboratory Tests"
        SURGERY = "SURGERY", "Surgery"
        MEDICAL_IMAGING = "MEDICAL_IMAGING", "Medical Imaging"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallets",
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.WAITING,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    coefficient = models.IntegerField(default=1)
    date_of_payment = models.DateTimeField(null=True, blank=True)
    paid_money_pic_url = models.URLField(max_length=500, blank=True, default="")
    transaction_type = models.CharField(
        max_length=30,
        choices=TransactionType.choices,
        blank=True,
        default="",
    )
    extra_info = models.TextField(blank=True, default="")
    res_num = models.CharField(max_length=100, blank=True, default="")
    ref_num = models.CharField(max_length=100, blank=True, default="")
    trace_code = models.CharField(max_length=100, blank=True, default="")
    transaction_bank_response_id = models.BigIntegerField(null=True, blank=True)
    verifying_transaction_id = models.BigIntegerField(null=True, blank=True)
    ref_type = models.CharField(
        max_length=30,
        choices=MoneyRefType.choices,
        blank=True,
        default="",
    )
    ref_id = models.UUIDField(null=True, blank=True)
    hashed = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "wallets"
        verbose_name = "Wallet"
        verbose_name_plural = "Wallets"

    def __str__(self):
        return f"Wallet({self.owner}) - {self.amount}"
