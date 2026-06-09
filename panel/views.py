from datetime import date

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import CreateView, DeleteView, ListView, UpdateView, View

from appointments.models import (
    Clinic,
    DrSecretary,
    DrSpecialist,
    DrVisitTimeSlots,
    PollQuestions,
    Specialist,
    SpecialistClinic,
    VisitStatus,
)
from his_sync.models import (
    PatientBedridden,
    PatientDrug,
    PatientGivenService,
    PatientMarcoPacs,
    PatientReception,
    ServiceTypes,
)
from hospital.models import Address, Hospital
from insurance.models import InsuranceType
from panel.forms import (
    AddressForm,
    ClinicForm,
    CreateDoctorForm,
    HospitalForm,
    InsuranceTypeForm,
    PollQuestionForm,
    SecretaryForm,
    SpecialistForm,
)
from panel.mixins import PanelAccessMixin


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardView(PanelAccessMixin, View):
    def get(self, request, *args, **kwargs):
        today = date.today()
        hospitals_count = Hospital.objects.count()
        doctors_count = DrSpecialist.objects.count()
        from accounts.models import User
        patients_count = User.objects.filter(
            roles__name="patient"
        ).distinct().count()
        appointments_today_count = DrVisitTimeSlots.objects.filter(
            date=today
        ).exclude(status=VisitStatus.AVAILABLE).count()
        available_slots_count = DrVisitTimeSlots.objects.filter(
            status=VisitStatus.AVAILABLE,
            date__gte=today,
        ).count()
        cancelled_slots_count = DrVisitTimeSlots.objects.filter(
            status__in=[
                VisitStatus.CANCEL,
                VisitStatus.CANCEL_BY_DOCTOR,
            ],
            date__gte=today,
        ).count()
        return render(request, "panel/dashboard.html", {
            "hospitals_count": hospitals_count,
            "doctors_count": doctors_count,
            "patients_count": patients_count,
            "appointments_today_count": appointments_today_count,
            "available_slots_count": available_slots_count,
            "cancelled_slots_count": cancelled_slots_count,
        })


# ---------------------------------------------------------------------------
# Hospital CRUD
# ---------------------------------------------------------------------------

class HospitalListView(PanelAccessMixin, ListView):
    model = Hospital
    template_name = "panel/hospitals.html"
    context_object_name = "hospitals"

    def get_queryset(self):
        return Hospital.objects.select_related("address").all()


class HospitalCreateView(PanelAccessMixin, View):
    def get(self, request, *args, **kwargs):
        address_form = AddressForm()
        hospital_form = HospitalForm()
        return render(request, "panel/hospital_form.html", {
            "address_form": address_form,
            "hospital_form": hospital_form,
            "action": "افزودن",
        })

    def post(self, request, *args, **kwargs):
        address_form = AddressForm(request.POST)
        hospital_form = HospitalForm(request.POST)
        if address_form.is_valid() and hospital_form.is_valid():
            address = address_form.save()
            hospital = hospital_form.save(commit=False)
            hospital.address = address
            hospital.save()
            messages.success(request, "بیمارستان با موفقیت افزوده شد.")
            return redirect("panel:hospitals")
        return render(request, "panel/hospital_form.html", {
            "address_form": address_form,
            "hospital_form": hospital_form,
            "action": "افزودن",
        })


class HospitalUpdateView(PanelAccessMixin, View):
    def get(self, request, pk):
        hospital = get_object_or_404(Hospital, pk=pk)
        address_form = AddressForm(instance=hospital.address) if hospital.address else AddressForm()
        hospital_form = HospitalForm(instance=hospital)
        return render(request, "panel/hospital_form.html", {
            "address_form": address_form,
            "hospital_form": hospital_form,
            "action": "ویرایش",
        })

    def post(self, request, pk):
        hospital = get_object_or_404(Hospital, pk=pk)
        address_form = AddressForm(request.POST, instance=hospital.address) if hospital.address else AddressForm(request.POST)
        hospital_form = HospitalForm(request.POST, instance=hospital)
        if address_form.is_valid() and hospital_form.is_valid():
            address = address_form.save()
            hospital = hospital_form.save(commit=False)
            hospital.address = address
            hospital.save()
            messages.success(request, "بیمارستان با موفقیت ویرایش شد.")
            return redirect("panel:hospitals")
        return render(request, "panel/hospital_form.html", {
            "address_form": address_form,
            "hospital_form": hospital_form,
            "action": "ویرایش",
        })


class HospitalDeleteView(PanelAccessMixin, View):
    def post(self, request, pk):
        hospital = get_object_or_404(Hospital, pk=pk)
        hospital.delete()
        messages.success(request, "بیمارستان حذف شد.")
        return redirect("panel:hospitals")


# ---------------------------------------------------------------------------
# Doctor list & detail
# ---------------------------------------------------------------------------

class DoctorListView(PanelAccessMixin, ListView):
    model = DrSpecialist
    template_name = "panel/doctors.html"
    context_object_name = "doctors"

    def get_queryset(self):
        return DrSpecialist.objects.select_related(
            "doctor",
            "specialist_clinic__specialist",
            "specialist_clinic__clinic__hospital",
        ).all()


class DoctorDetailView(PanelAccessMixin, View):
    def get(self, request, pk):
        dr_specialist = get_object_or_404(
            DrSpecialist.objects.select_related(
                "doctor",
                "specialist_clinic__specialist",
                "specialist_clinic__clinic__hospital",
            ),
            pk=pk,
        )
        return render(request, "panel/doctor_detail.html", {
            "dr": dr_specialist,
        })


class CreateDoctorView(PanelAccessMixin, View):
    def get(self, request, *args, **kwargs):
        form = CreateDoctorForm()
        return render(request, "panel/doctor_form.html", {"form": form})

    def post(self, request, *args, **kwargs):
        form = CreateDoctorForm(request.POST)
        if form.is_valid():
            from accounts.models import User, Role
            email = form.cleaned_data["email"]
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            phone_number = form.cleaned_data["phone_number"]
            password = form.cleaned_data["password"]
            specialist = form.cleaned_data["specialist"]
            clinic = form.cleaned_data["clinic"]
            visit_length = form.cleaned_data["visit_length"]

            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "phone_number": phone_number,
                },
            )
            if created:
                user.set_password(password)
                user.save()

            role, _ = Role.objects.get_or_create(name="doctor")
            user.roles.add(role)

            specialist_clinic, _ = SpecialistClinic.objects.get_or_create(
                specialist=specialist,
                clinic=clinic,
            )

            DrSpecialist.objects.get_or_create(
                doctor=user,
                specialist_clinic=specialist_clinic,
                defaults={"visit_length": visit_length},
            )

            messages.success(request, f"دکتر {first_name} {last_name} با موفقیت افزوده شد.")
            return redirect("panel:doctors")
        return render(request, "panel/doctor_form.html", {"form": form})


# ---------------------------------------------------------------------------
# Specialist management
# ---------------------------------------------------------------------------

class SpecialistListView(PanelAccessMixin, ListView):
    model = Specialist
    template_name = "panel/specialists.html"
    context_object_name = "specialists"


class CreateSpecialistView(PanelAccessMixin, CreateView):
    model = Specialist
    form_class = SpecialistForm
    template_name = "panel/specialist_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["action"] = "افزودن"
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "تخصص با موفقیت افزوده شد.")
        return super().form_valid(form)

    def get_success_url(self):
        return "/panel/specialists/"


# ---------------------------------------------------------------------------
# Clinic management
# ---------------------------------------------------------------------------

class ClinicListView(PanelAccessMixin, ListView):
    model = Clinic
    template_name = "panel/clinics.html"
    context_object_name = "clinics"

    def get_queryset(self):
        return Clinic.objects.select_related("hospital").all()


class ClinicCreateView(PanelAccessMixin, CreateView):
    model = Clinic
    form_class = ClinicForm
    template_name = "panel/clinic_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["action"] = "افزودن"
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "کلینیک با موفقیت افزوده شد.")
        return super().form_valid(form)

    def get_success_url(self):
        return "/panel/clinics/"


class ClinicUpdateView(PanelAccessMixin, UpdateView):
    model = Clinic
    form_class = ClinicForm
    template_name = "panel/clinic_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["action"] = "ویرایش"
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "کلینیک با موفقیت ویرایش شد.")
        return super().form_valid(form)

    def get_success_url(self):
        return "/panel/clinics/"


# ---------------------------------------------------------------------------
# Slots
# ---------------------------------------------------------------------------

class SlotListView(PanelAccessMixin, ListView):
    model = DrVisitTimeSlots
    template_name = "panel/slots.html"
    context_object_name = "slots"

    def get_queryset(self):
        qs = DrVisitTimeSlots.objects.select_related(
            "dr_specialist__doctor",
        ).order_by("-date", "start_hour")
        date_filter = self.request.GET.get("date")
        status_filter = self.request.GET.get("status")
        doctor_filter = self.request.GET.get("doctor")
        if date_filter:
            qs = qs.filter(date=date_filter)
        if status_filter:
            qs = qs.filter(status=status_filter)
        if doctor_filter:
            qs = qs.filter(dr_specialist_id=doctor_filter)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["doctors"] = DrSpecialist.objects.select_related("doctor").all()
        return ctx


# ---------------------------------------------------------------------------
# Insurance types
# ---------------------------------------------------------------------------

class InsuranceTypeListView(PanelAccessMixin, ListView):
    model = InsuranceType
    template_name = "panel/insurance_types.html"
    context_object_name = "insurance_types"


class InsuranceTypeCreateView(PanelAccessMixin, CreateView):
    model = InsuranceType
    form_class = InsuranceTypeForm
    template_name = "panel/insurance_type_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["action"] = "افزودن"
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "نوع بیمه با موفقیت افزوده شد.")
        return super().form_valid(form)

    def get_success_url(self):
        return "/panel/insurance/"


class InsuranceTypeUpdateView(PanelAccessMixin, UpdateView):
    model = InsuranceType
    form_class = InsuranceTypeForm
    template_name = "panel/insurance_type_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["action"] = "ویرایش"
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "نوع بیمه با موفقیت ویرایش شد.")
        return super().form_valid(form)

    def get_success_url(self):
        return "/panel/insurance/"


# ---------------------------------------------------------------------------
# Poll questions
# ---------------------------------------------------------------------------

class PollListView(PanelAccessMixin, ListView):
    model = PollQuestions
    template_name = "panel/polls.html"
    context_object_name = "polls"

    def get_queryset(self):
        return PollQuestions.objects.select_related("hospital").all()


class PollCreateView(PanelAccessMixin, CreateView):
    model = PollQuestions
    form_class = PollQuestionForm
    template_name = "panel/poll_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["action"] = "افزودن"
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "سؤال نظرسنجی با موفقیت افزوده شد.")
        return super().form_valid(form)

    def get_success_url(self):
        return "/panel/polls/"


# ---------------------------------------------------------------------------
# HIS Sync dashboard
# ---------------------------------------------------------------------------

class HisDashboardView(PanelAccessMixin, View):
    def get(self, request, *args, **kwargs):
        return render(request, "panel/his_dashboard.html", {
            "reception_count": PatientReception.objects.count(),
            "drug_count": PatientDrug.objects.count(),
            "service_count": PatientGivenService.objects.count(),
            "pacs_count": PatientMarcoPacs.objects.count(),
            "bedridden_count": PatientBedridden.objects.count(),
            "service_type_count": ServiceTypes.objects.count(),
        })


# ---------------------------------------------------------------------------
# Secretary management (admin panel)
# ---------------------------------------------------------------------------

class SecretaryListView(PanelAccessMixin, ListView):
    model = DrSecretary
    template_name = "panel/secretaries.html"
    context_object_name = "secretaries"

    def get_queryset(self):
        return DrSecretary.objects.select_related(
            "secretary", "dr_specialist__doctor",
            "dr_specialist__specialist_clinic__specialist",
        ).all()


class CreateSecretaryView(PanelAccessMixin, View):
    def get(self, request, *args, **kwargs):
        form = SecretaryForm()
        return render(request, "panel/secretary_form.html", {"form": form})

    def post(self, request, *args, **kwargs):
        form = SecretaryForm(request.POST)
        if form.is_valid():
            from accounts.models import User, Role
            email = form.cleaned_data["email"]
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            phone_number = form.cleaned_data["phone_number"]
            password = form.cleaned_data["password"]
            dr_specialist = form.cleaned_data["dr_specialist"]

            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "phone_number": phone_number,
                },
            )
            if created:
                user.set_password(password)
                user.save()

            DrSecretary.objects.get_or_create(
                dr_specialist=dr_specialist,
                secretary=user,
                defaults={"is_active": True},
            )
            role, _ = Role.objects.get_or_create(name="secretary")
            user.roles.add(role)
            messages.success(request, f"منشی {first_name} {last_name} برای دکتر {dr_specialist.doctor.get_full_name()} اضافه شد.")
            return redirect("panel:secretary_list")
        return render(request, "panel/secretary_form.html", {"form": form})
