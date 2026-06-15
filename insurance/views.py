from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from accounts.mixins import PatientRequiredMixin
from insurance.forms import InsuranceForm
from insurance.models import BaseInsurance


class InsuranceListView(PatientRequiredMixin, ListView):
    """List the current patient's insurance policies."""

    model = BaseInsurance
    template_name = "insurance/insurance_list.html"
    context_object_name = "insurances"

    def get_queryset(self):
        return BaseInsurance.objects.filter(
            user=self.request.user
        ).select_related("insurance_type")


class AddInsuranceView(PatientRequiredMixin, CreateView):
    """Add a new insurance policy for the current patient."""

    model = BaseInsurance
    form_class = InsuranceForm
    template_name = "insurance/insurance_form.html"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("insurance:list")
