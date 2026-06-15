from datetime import date

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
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
    DrTimingForm,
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
    """Main admin panel dashboard with summary counts."""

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
    """List all hospitals."""

    model = Hospital
    template_name = "panel/hospitals.html"
    context_object_name = "hospitals"

    def get_queryset(self):
        return Hospital.objects.select_related("address").all()


class HospitalCreateView(PanelAccessMixin, View):
    """Create a new hospital along with its address."""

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
    """Edit an existing hospital and its address."""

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
    """Delete a hospital (POST only)."""

    def post(self, request, pk):
        hospital = get_object_or_404(Hospital, pk=pk)
        hospital.delete()
        messages.success(request, "بیمارستان حذف شد.")
        return redirect("panel:hospitals")


# ---------------------------------------------------------------------------
# Doctor list & detail
# ---------------------------------------------------------------------------

class DoctorListView(PanelAccessMixin, ListView):
    """List all doctor-specialist profiles."""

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
    """Show a single doctor's detail page."""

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
    """Create a new doctor user and their specialist profile."""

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
    """List all medical specialties."""

    model = Specialist
    template_name = "panel/specialists.html"
    context_object_name = "specialists"


class CreateSpecialistView(PanelAccessMixin, CreateView):
    """Create a new medical specialty."""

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
    """List all clinics."""

    model = Clinic
    template_name = "panel/clinics.html"
    context_object_name = "clinics"

    def get_queryset(self):
        return Clinic.objects.select_related("hospital").all()


class ClinicCreateView(PanelAccessMixin, CreateView):
    """Create a new clinic."""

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
    """Edit an existing clinic."""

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
    """List visit slots with optional date/status/doctor filters."""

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
    """List all insurance types."""

    model = InsuranceType
    template_name = "panel/insurance_types.html"
    context_object_name = "insurance_types"


class InsuranceTypeCreateView(PanelAccessMixin, CreateView):
    """Create a new insurance type."""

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
    """Edit an existing insurance type."""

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
    """List all poll questions."""

    model = PollQuestions
    template_name = "panel/polls.html"
    context_object_name = "polls"

    def get_queryset(self):
        return PollQuestions.objects.select_related("hospital").all()


class PollCreateView(PanelAccessMixin, CreateView):
    """Create a new poll question."""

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
    """Admin dashboard showing counts of synced HIS records."""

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
    """List all doctor-secretary assignments."""

    model = DrSecretary
    template_name = "panel/secretaries.html"
    context_object_name = "secretaries"

    def get_queryset(self):
        return DrSecretary.objects.select_related(
            "secretary", "dr_specialist__doctor",
            "dr_specialist__specialist_clinic__specialist",
        ).all()


class CreateSecretaryView(PanelAccessMixin, View):
    """Create a new secretary user and assign them to a doctor."""

    def get(self, request, *args, **kwargs):
        form = SecretaryForm()
        return render(request, "panel/secretary_form.html", {"form": form})

    def post(self, request, *args, **kwargs):
        form = SecretaryForm(request.POST)
        if form.is_valid():
            from accounts.models import User, Role
            cd = form.cleaned_data

            user, created = User.objects.get_or_create(
                email=cd["user_email"],
                defaults={
                    "first_name": cd["first_name"],
                    "last_name": cd["last_name"],
                    "phone_number": cd["phone_number"],
                    "is_active": True,
                },
            )
            if created:
                user.set_password(cd["password"])
                user.save()

            # Assign secretary role
            secretary_role, _ = Role.objects.get_or_create(name="secretary")
            user.roles.add(secretary_role)

            # Remove patient role if exists
            patient_role = Role.objects.filter(name="patient").first()
            if patient_role:
                user.roles.remove(patient_role)

            # Create DrSecretary
            dr_sec, sec_created = DrSecretary.objects.get_or_create(
                dr_specialist=cd["dr_specialist"],
                secretary=user,
                defaults={"is_active": True},
            )
            if not sec_created:
                dr_sec.is_active = True
                dr_sec.save()

            messages.success(
                request,
                f"منشی {user.get_full_name()} با موفقیت به دکتر "
                f"{cd['dr_specialist'].doctor.get_full_name()} اختصاص یافت.",
            )
            return redirect("panel:secretary_list")
        return render(request, "panel/secretary_form.html", {"form": form})


# ---------------------------------------------------------------------------
# Timing management (admin panel)
# ---------------------------------------------------------------------------

class TimingListView(PanelAccessMixin, View):
    """لیست برنامه‌های هفتگی همه پزشکان"""

    def get(self, request):
        from appointments.models import DrTiming

        timings = DrTiming.objects.filter(is_used=True).select_related(
            'dr_specialist__doctor',
            'dr_specialist__specialist_clinic__specialist'
        ).order_by('dr_specialist__doctor__first_name', 'week_day')

        form = DrTimingForm()

        return render(request, 'panel/timings.html', {
            'timings': timings,
            'form': form,
            'today': date.today(),
        })

    def post(self, request):
        from appointments.models import DrTiming
        from appointments.scheduling import generate_slots_for_timing

        if 'cancel_timing' in request.POST:
            timing_id = request.POST.get('timing_id')
            try:
                timing = DrTiming.objects.get(pk=timing_id)
                _cancel_timing_and_slots(timing)
                messages.success(request, "برنامه با موفقیت لغو شد.")
            except DrTiming.DoesNotExist:
                messages.error(request, "برنامه یافت نشد.")
            return redirect('panel:timings')

        form = DrTimingForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            timing, created = DrTiming.objects.update_or_create(
                dr_specialist=cd['dr_specialist'],
                week_day=cd['week_day'],
                defaults={
                    'start_hour': cd['start_hour'].strftime('%H:%M'),
                    'end_hour': cd['end_hour'].strftime('%H:%M'),
                    'visit_duration_minutes': cd['visit_duration_minutes'],
                    'weeks_ahead': cd['weeks_ahead'],
                    'is_used': True,
                    'last_generated_date': None,
                }
            )
            count = generate_slots_for_timing(timing)
            messages.success(
                request,
                f"برنامه برای دکتر {cd['dr_specialist'].doctor.get_full_name()} "
                f"ثبت شد. {count} نوبت جدید ایجاد شد."
            )
            return redirect('panel:timings')

        from appointments.models import DrTiming
        timings = DrTiming.objects.filter(is_used=True).select_related(
            'dr_specialist__doctor', 'dr_specialist__specialist_clinic__specialist'
        )
        return render(request, 'panel/timings.html', {'timings': timings, 'form': form})


def _cancel_timing_and_slots(timing):
    """Helper: cancel a timing and all its future slots"""
    from appointments.models import DrVisitTimeSlots, VisitStatus, NobatCancelHistory
    from datetime import date

    DrVisitTimeSlots.objects.filter(
        dr_specialist=timing.dr_specialist,
        date__gte=date.today(),
        status=VisitStatus.AVAILABLE,
        week_day=timing.week_day,
    ).delete()

    reserved = DrVisitTimeSlots.objects.filter(
        dr_specialist=timing.dr_specialist,
        date__gte=date.today(),
        status__in=[VisitStatus.RESERVED, VisitStatus.WAITING_FOR_VISIT, VisitStatus.RESERVED_BY_PAY],
        week_day=timing.week_day,
    )
    for slot in reserved:
        NobatCancelHistory.objects.create(
            dr_visit_time_slot=slot,
            cancel_time=timezone.now()
        )
        slot.status = VisitStatus.CANCEL_BY_DOCTOR
        slot.save()

    timing.is_used = False
    timing.timeslots_created = False
    timing.save()


class RunScheduleExtensionView(PanelAccessMixin, View):
    def post(self, request):
        from appointments.scheduling import extend_all_timings
        result = extend_all_timings()
        messages.success(
            request,
            f"تمدید انجام شد: {result['timings_extended']} برنامه، "
            f"{result['slots_created']} نوبت جدید ایجاد شد."
        )
        return redirect('panel:dashboard')
