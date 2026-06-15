from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.shortcuts import render
from django.views.generic import View

from accounts.mixins import PatientRequiredMixin
from wallet.models import Wallet


class WalletDetailView(PatientRequiredMixin, View):
    """Show the patient's wallet balance and accepted transactions."""

    def get(self, request, *args, **kwargs):
        wallets = Wallet.objects.filter(
            owner=request.user,
            payment_status=Wallet.PaymentStatus.ACCEPTED,
        ).order_by("-created_at")
        balance = wallets.aggregate(total=Sum("amount"))["total"] or 0
        return render(request, "wallet/wallet_detail.html", {
            "balance": balance,
            "transactions": wallets,
        })
