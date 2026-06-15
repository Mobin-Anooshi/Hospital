from django.contrib import admin

from wallet.models import Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    """Admin registration for Wallet transactions."""

    list_display = ("owner", "amount", "payment_status", "transaction_type", "date_of_payment", "created_at")
    search_fields = ("owner__email", "res_num", "ref_num", "trace_code")
    list_filter = ("payment_status", "transaction_type", "created_at")
    ordering = ("-created_at",)
