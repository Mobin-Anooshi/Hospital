from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView, ListView

from hospital.models import Hospital


class HospitalListView(LoginRequiredMixin, ListView):
    model = Hospital
    template_name = "hospital/hospital_list.html"
    context_object_name = "hospitals"

    def get_queryset(self):
        return Hospital.objects.select_related("address").all()


class HospitalDetailView(LoginRequiredMixin, DetailView):
    model = Hospital
    template_name = "hospital/hospital_detail.html"
    context_object_name = "hospital"
    pk_url_kwarg = "pk"

    def get_queryset(self):
        return Hospital.objects.select_related("address").all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["clinics"] = self.object.clinics.select_related(
            "hospital"
        ).prefetch_related(
            "specialist_clinics__specialist",
            "specialist_clinics__doctor_specialists__doctor",
        ).all()
        return context
