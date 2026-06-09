from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.generic import DetailView, ListView, View

from accounts.forms import PatientHistorySearchForm
from accounts.mixins import DoctorRequiredMixin, PatientRequiredMixin, SecretaryRequiredMixin
from appointments.forms import (
    AddSecretaryForm,
    BookSlotForm,
    DrAvailabilityForm,
    DrTimingForm,
    PostponeSlotForm,
)
from appointments.models import (
    Clinic,
    DrAvailability,
    DrSecretary,
    DrSpecialist,
    DrTiming,
    DrVisitTimeSlots,
    NobatCancelHistory,
    Specialist,
    VisitStatus,
)
from hospital.models import Hospital
from his_sync.models import (
    PatientBedridden,
    PatientDrug,
    PatientGivenService,
    PatientMarcoPacs,
    PatientReception,
)


HOSPITAL_TITLE = "بیمارستان قیاسی"


# ---------------------------------------------------------------------------
# Patient-facing: doctor list & detail (filtered to Qiyasi only)
# ---------------------------------------------------------------------------

class DoctorListView(LoginRequiredMixin, ListView):
    model = DrSpecialist
    template_name = "appointments/doctor_list.html"
    context_object_name = "doctors"

    def get_queryset(self):
        return DrSpecialist.objects.filter(
            specialist_clinic__clinic__hospital__title=HOSPITAL_TITLE,
        ).select_related(
            "doctor",
            "specialist_clinic__specialist",
            "specialist_clinic__clinic__hospital",
        ).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["specialists"] = Specialist.objects.all()
        context["hospitals"] = Hospital.objects.all()
        context["clinics"] = Clinic.objects.select_related("hospital").all()
        return context


class DoctorDetailView(LoginRequiredMixin, DetailView):
    model = DrSpecialist
    template_name = "appointments/doctor_detail.html"
    context_object_name = "dr_specialist"
    pk_url_kwarg = "pk"

    def get_queryset(self):
        return DrSpecialist.objects.filter(
            specialist_clinic__clinic__hospital__title=HOSPITAL_TITLE,
        ).select_related(
            "doctor",
            "specialist_clinic__specialist",
            "specialist_clinic__clinic__hospital",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = date.today()
        context["availabilities"] = self.object.availabilities.filter(
            date__gte=today
        ).order_by("date", "start_hour")[:20]
        context["comments"] = self.object.doctor.patient_comments.order_by(
            "-created_at"
        )[:10]
        return context


# ---------------------------------------------------------------------------
# Booking
# ---------------------------------------------------------------------------

class BookSlotView(PatientRequiredMixin, View):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            roles = set(request.user.roles.values_list('name', flat=True))
            if roles == {'doctor'}:
                messages.warning(request, "پزشکان نمی‌توانند نوبت رزرو کنند.")
                return redirect('appointments:doctor_dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, dr_specialist_pk):
        dr_specialist = get_object_or_404(
            DrSpecialist,
            pk=dr_specialist_pk,
            specialist_clinic__clinic__hospital__title=HOSPITAL_TITLE,
        )
        available_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist=dr_specialist,
            status=VisitStatus.AVAILABLE,
            date__gte=date.today(),
        ).order_by("date", "start_hour")
        form = BookSlotForm(available_slots=available_slots)
        return render(request, "appointments/book_slot.html", {
            "form": form,
            "dr_specialist": dr_specialist,
            "available_slots": available_slots,
        })

    def post(self, request, dr_specialist_pk):
        dr_specialist = get_object_or_404(
            DrSpecialist,
            pk=dr_specialist_pk,
            specialist_clinic__clinic__hospital__title=HOSPITAL_TITLE,
        )
        available_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist=dr_specialist,
            status=VisitStatus.AVAILABLE,
            date__gte=date.today(),
        )
        form = BookSlotForm(request.POST, available_slots=available_slots)
        if form.is_valid():
            slot = form.cleaned_data["slot"]
            slot.status = VisitStatus.RESERVED
            slot.patient_name = form.cleaned_data["patient_name"]
            slot.patient_phone_number = form.cleaned_data["patient_phone_number"]
            slot.patient_identity = form.cleaned_data["patient_identity"]
            slot.creator = request.user
            slot.save()
            messages.success(request, "نوبت با موفقیت رزرو شد.")
            return redirect("appointments:patient_dashboard")
        return render(request, "appointments/book_slot.html", {
            "form": form,
            "dr_specialist": dr_specialist,
            "available_slots": available_slots,
        })


# ---------------------------------------------------------------------------
# Patient dashboard — cards + upcoming appointments
# ---------------------------------------------------------------------------

class PatientDashboardView(PatientRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        user_slots = DrVisitTimeSlots.objects.filter(creator=request.user)
        upcoming = user_slots.filter(
            date__gte=date.today(),
        ).select_related(
            "dr_specialist__doctor",
            "dr_specialist__specialist_clinic__specialist",
        ).order_by("date", "start_hour")[:10]
        upcoming_count = user_slots.filter(
            date__gte=date.today(),
            status__in=[VisitStatus.RESERVED, VisitStatus.RESERVED_BY_PAY, VisitStatus.WAITING_FOR_VISIT],
        ).count()
        visited_count = user_slots.filter(
            status=VisitStatus.VISITED,
        ).count()
        cancelled_count = user_slots.filter(
            status__in=[VisitStatus.CANCEL, VisitStatus.CANCEL_BY_DOCTOR],
        ).count()
        return render(request, "appointments/patient_dashboard.html", {
            "appointments": upcoming,
            "upcoming_count": upcoming_count,
            "visited_count": visited_count,
            "cancelled_count": cancelled_count,
        })


class PatientCancelSlotView(PatientRequiredMixin, View):
    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk, creator=request.user)
        if slot.status not in [VisitStatus.RESERVED, VisitStatus.RESERVED_BY_PAY]:
            messages.error(request, "این نوبت قابل لغو نیست.")
            return redirect("appointments:patient_dashboard")
        slot.status = VisitStatus.CANCEL
        slot.save()
        messages.success(request, "نوبت با موفقیت لغو شد.")
        return redirect("appointments:patient_dashboard")


# ---------------------------------------------------------------------------
# Doctor dashboard — today + all slots
# ---------------------------------------------------------------------------

class DoctorDashboardView(DoctorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        dr_specialists = DrSpecialist.objects.filter(
            doctor=request.user
        ).select_related(
            "specialist_clinic__clinic__hospital",
            "specialist_clinic__specialist",
        )
        today = date.today()
        today_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist__doctor=request.user,
            date=today,
        ).exclude(
            status=VisitStatus.AVAILABLE,
        ).select_related("dr_specialist").order_by("start_hour")

        all_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist__doctor=request.user,
        ).exclude(
            status=VisitStatus.AVAILABLE,
        ).select_related("dr_specialist").order_by("-date", "start_hour")
        date_filter = self.request.GET.get("date")
        status_filter = self.request.GET.get("status")
        if date_filter:
            all_slots = all_slots.filter(date=date_filter)
        if status_filter:
            all_slots = all_slots.filter(status=status_filter)

        return render(request, "appointments/doctor_dashboard.html", {
            "dr_specialists": dr_specialists,
            "today": today,
            "today_slots": today_slots,
            "all_slots": all_slots[:50],
        })


# ---------------------------------------------------------------------------
# Doctor reports — monthly stats
# ---------------------------------------------------------------------------

class DoctorReportsView(DoctorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        today = date.today()
        month_start = today.replace(day=1)
        if month_start.month == 12:
            next_month = month_start.replace(year=month_start.year + 1, month=1)
        else:
            next_month = month_start.replace(month=month_start.month + 1)

        base_qs = DrVisitTimeSlots.objects.filter(
            dr_specialist__doctor=request.user,
            date__gte=month_start,
            date__lt=next_month,
        )
        total = base_qs.count()
        cancelled = base_qs.filter(
            status__in=[
                VisitStatus.CANCEL,
                VisitStatus.CANCEL_BY_DOCTOR,
            ]
        ).count()
        visited = base_qs.filter(
            status=VisitStatus.VISITED
        ).count()

        weeks = []
        week_start = month_start
        while week_start < next_month:
            week_end = week_start + timedelta(days=7)
            if week_end > next_month:
                week_end = next_month
            wq = base_qs.filter(date__gte=week_start, date__lt=week_end)
            weeks.append({
                "label": f"{week_start.day} - {min(week_end.day - 1, today.day)} {today.strftime('%B')}",
                "total": wq.count(),
                "cancelled": wq.filter(
                    status__in=[
                        VisitStatus.CANCEL,
                        VisitStatus.CANCEL_BY_DOCTOR,
                    ]
                ).count(),
                "visited": wq.filter(
                    status=VisitStatus.VISITED
                ).count(),
            })
            week_start = week_end

        visited_count = DrVisitTimeSlots.objects.filter(
            dr_specialist__doctor=request.user,
            status=VisitStatus.VISITED,
            date__month=today.month,
            date__year=today.year,
        ).count()

        return render(request, "appointments/doctor_reports.html", {
            "total": total,
            "cancelled": cancelled,
            "visited": visited,
            "visited_count": visited_count,
            "weeks": weeks,
            "month_label": today.strftime("%B %Y"),
        })


# ---------------------------------------------------------------------------
# Doctor — Patient History (A5)
# ---------------------------------------------------------------------------

class DoctorPatientHistoryView(DoctorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        form = PatientHistorySearchForm(request.GET)
        context = {
            "form": form,
            "searched": False,
            "receptions": [],
            "drugs": [],
            "services": [],
            "pacs": [],
            "bedridden": [],
        }
        if form.is_valid():
            national_id = form.cleaned_data["national_id"]
            context["searched"] = True
            context["national_id"] = national_id
            context["receptions"] = PatientReception.objects.filter(
                national_no=national_id
            ).order_by("-created_at")[:20]
            context["drugs"] = PatientDrug.objects.filter(
                referral_document_id__in=PatientReception.objects.filter(
                    national_no=national_id
                ).values_list("reception_id", flat=True)
            ).order_by("-created_at")[:20]
            context["services"] = PatientGivenService.objects.filter(
                reception_id__in=PatientReception.objects.filter(
                    national_no=national_id
                ).values_list("reception_id", flat=True)
            ).order_by("-created_at")[:20]
            context["pacs"] = PatientMarcoPacs.objects.filter(
                national_no=national_id
            ).order_by("-created_at")[:20]
            context["bedridden"] = PatientBedridden.objects.filter(
                national_number=national_id
            ).order_by("-created_at")[:20]
        return render(request, "appointments/doctor_patient_history.html", context)


# ---------------------------------------------------------------------------
# Doctor timings & availability (unchanged)
# ---------------------------------------------------------------------------

class DoctorTimingsView(DoctorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        timings = DrTiming.objects.filter(
            dr_specialist__doctor=request.user
        ).select_related("dr_specialist").order_by("dr_specialist_id", "week_day")
        form = DrTimingForm(user=request.user)
        return render(request, "appointments/doctor_timings.html", {
            "timings": timings,
            "form": form,
        })

    def post(self, request, *args, **kwargs):
        form = DrTimingForm(request.POST, user=request.user)
        if form.is_valid():
            timing = form.save(commit=False)
            if timing.dr_specialist.doctor != request.user:
                messages.error(request, "شما فقط می‌توانید زمان‌بندی خود را مدیریت کنید.")
                return redirect("appointments:doctor_timings")
            timing.save()
            generate_slots_from_timing(timing, weeks=2)
            messages.success(request, "زمان‌بندی ذخیره شد و نوبت‌های خودکار ایجاد شدند.")
            return redirect("appointments:doctor_timings")
        timings = DrTiming.objects.filter(
            dr_specialist__doctor=request.user
        ).select_related("dr_specialist")
        return render(request, "appointments/doctor_timings.html", {
            "timings": timings,
            "form": form,
        })


class DoctorAvailabilityView(DoctorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        availabilities = DrAvailability.objects.filter(
            dr_specialist__doctor=request.user,
            date__gte=date.today(),
        ).select_related("dr_specialist").order_by("date", "start_hour")
        form = DrAvailabilityForm(user=request.user)
        return render(request, "appointments/doctor_availability.html", {
            "availabilities": availabilities,
            "form": form,
        })

    def post(self, request, *args, **kwargs):
        form = DrAvailabilityForm(request.POST, user=request.user)
        if form.is_valid():
            availability = form.save(commit=False)
            if availability.dr_specialist.doctor != request.user:
                messages.error(request, "شما فقط می‌توانید ظرفیت خود را مدیریت کنید.")
                return redirect("appointments:doctor_availability")
            availability.save()
            messages.success(request, "ظرفیت ذخیره شد.")
            return redirect("appointments:doctor_availability")
        availabilities = DrAvailability.objects.filter(
            dr_specialist__doctor=request.user,
            date__gte=date.today(),
        ).select_related("dr_specialist").order_by("date")
        return render(request, "appointments/doctor_availability.html", {
            "availabilities": availabilities,
            "form": form,
        })


class DoctorSecretariesView(DoctorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        secretaries = DrSecretary.objects.filter(
            dr_specialist__doctor=request.user
        ).select_related("secretary", "dr_specialist")
        form = AddSecretaryForm()
        return render(request, "appointments/doctor_secretaries.html", {
            "secretaries": secretaries,
            "form": form,
        })

    def post(self, request, *args, **kwargs):
        form = AddSecretaryForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["secretary_email"]
            from accounts.models import User
            try:
                secretary_user = User.objects.get(email=email)
            except User.DoesNotExist:
                messages.error(request, f"No user found with email {email}.")
                return redirect("appointments:doctor_secretaries")
            dr_specialist_id = request.POST.get("dr_specialist")
            if not dr_specialist_id:
                messages.error(request, "Please select a doctor specialist entry.")
                return redirect("appointments:doctor_secretaries")
            dr_specialist = get_object_or_404(
                DrSpecialist, pk=dr_specialist_id, doctor=request.user
            )
            DrSecretary.objects.get_or_create(
                dr_specialist=dr_specialist,
                secretary=secretary_user,
                defaults={"is_active": True},
            )
            messages.success(request, f"Secretary {email} added.")
            return redirect("appointments:doctor_secretaries")
        secretaries = DrSecretary.objects.filter(
            dr_specialist__doctor=request.user
        ).select_related("secretary", "dr_specialist")
        return render(request, "appointments/doctor_secretaries.html", {
            "secretaries": secretaries,
            "form": form,
        })


class DeleteDrTimingView(DoctorRequiredMixin, View):
    def post(self, request, pk):
        timing = get_object_or_404(DrTiming, pk=pk, dr_specialist__doctor=request.user)
        timing.delete()
        messages.success(request, "تایمینگ حذف شد.")
        return redirect("appointments:doctor_timings")


def generate_slots_from_timing(timing, weeks=2):
    """Auto-generate DrVisitTimeSlots from a DrTiming for the next N weeks."""
    WEEKDAY_MAP = {
        'SATURDAY': 5, 'SUNDAY': 6, 'MONDAY': 0,
        'TUESDAY': 1, 'WEDNESDAY': 2, 'THURSDAY': 3, 'FRIDAY': 4,
    }
    target_weekday = WEEKDAY_MAP.get(timing.week_day)
    if target_weekday is None:
        return 0

    today = date.today()
    days_ahead = (target_weekday - today.weekday()) % 7
    slot_date = today + timedelta(days=days_ahead if days_ahead > 0 else 7)

    visit_length = timing.dr_specialist.visit_length or 15

    try:
        from datetime import datetime as dt
        start = dt.strptime(timing.start_hour, '%H:%M').time()
        end = dt.strptime(timing.end_hour, '%H:%M').time()
    except (ValueError, TypeError):
        return 0

    created_count = 0
    for week in range(weeks):
        current_date = slot_date + timedelta(weeks=week)
        current = dt.combine(current_date, start)
        end_dt = dt.combine(current_date, end)
        while current < end_dt:
            slot_end = current + timedelta(minutes=visit_length)
            if slot_end > end_dt:
                break
            _, created = DrVisitTimeSlots.objects.get_or_create(
                dr_specialist=timing.dr_specialist,
                date=current_date,
                start_hour=current.time(),
                defaults={
                    'end_hour': slot_end.time(),
                    'week_day': timing.week_day,
                    'status': VisitStatus.AVAILABLE,
                    'patient_name': '',
                    'patient_phone_number': '',
                    'patient_identity': '',
                }
            )
            if created:
                created_count += 1
            current = slot_end
    return created_count


# ---------------------------------------------------------------------------
# Cancel / Postpone (doctor)
# ---------------------------------------------------------------------------

class CancelSlotView(DoctorRequiredMixin, View):
    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        if slot.dr_specialist.doctor != request.user:
            messages.error(request, "You can only cancel your own slots.")
            return redirect("appointments:doctor_dashboard")
        slot.status = VisitStatus.CANCEL_BY_DOCTOR
        slot.save()
        NobatCancelHistory.objects.create(
            dr_visit_time_slot=slot,
            cancel_time=timezone.now(),
        )
        messages.success(request, "نوبت لغو شد.")
        return redirect("appointments:doctor_dashboard")


class PostponeSlotView(DoctorRequiredMixin, View):
    def get(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        if slot.dr_specialist.doctor != request.user:
            messages.error(request, "شما فقط نوبت‌های خود را می‌توانیج تعویق بیندازید.")
            return redirect("appointments:doctor_dashboard")
        form = PostponeSlotForm(initial={
            "new_date": slot.date,
            "new_start_hour": slot.start_hour,
            "new_end_hour": slot.end_hour,
        })
        return render(request, "appointments/postpone_slot.html", {
            "form": form,
            "slot": slot,
        })

    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        if slot.dr_specialist.doctor != request.user:
            messages.error(request, "شما فقط نوبت‌های خود را می‌توانیج تعویق بیندازید.")
            return redirect("appointments:doctor_dashboard")
        form = PostponeSlotForm(request.POST)
        if form.is_valid():
            slot.date = form.cleaned_data["new_date"]
            slot.start_hour = form.cleaned_data["new_start_hour"]
            slot.end_hour = form.cleaned_data["new_end_hour"]
            slot.save()
            messages.success(request, "نوبت به روز شد.")
            return redirect("appointments:doctor_dashboard")
        return render(request, "appointments/postpone_slot.html", {
            "form": form,
            "slot": slot,
        })


# ---------------------------------------------------------------------------
# Secretary dashboard + cancel/postpone
# ---------------------------------------------------------------------------

class SecretaryDashboardView(SecretaryRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        assignments = DrSecretary.objects.filter(
            secretary=request.user,
            is_active=True,
        ).select_related(
            "dr_specialist__doctor",
            "dr_specialist__specialist_clinic__clinic__hospital",
            "dr_specialist__specialist_clinic__specialist",
        )
        today = date.today()
        today_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist__secretaries__secretary=request.user,
            dr_specialist__secretaries__is_active=True,
            date=today,
        ).select_related("dr_specialist").order_by("start_hour")

        all_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist__secretaries__secretary=request.user,
            dr_specialist__secretaries__is_active=True,
        ).select_related("dr_specialist").order_by("-date", "-start_hour")
        date_filter = self.request.GET.get("date")
        status_filter = self.request.GET.get("status")
        if date_filter:
            all_slots = all_slots.filter(date=date_filter)
        if status_filter:
            all_slots = all_slots.filter(status=status_filter)

        return render(request, "appointments/secretary_dashboard.html", {
            "assignments": assignments,
            "today_slots": today_slots,
            "all_slots": all_slots[:50],
        })


class SecretaryCancelSlotView(SecretaryRequiredMixin, View):
    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        if not DrSecretary.objects.filter(
            secretary=request.user,
            dr_specialist=slot.dr_specialist,
            is_active=True,
        ).exists():
            messages.error(request, "شما به این پزشک اختصاص ندارید.")
            return redirect("appointments:secretary_dashboard")
        slot.status = VisitStatus.CANCEL_BY_DOCTOR
        slot.save()
        NobatCancelHistory.objects.create(
            dr_visit_time_slot=slot,
            cancel_time=timezone.now(),
        )
        messages.success(request, "نوبت لغو شد.")
        return redirect("appointments:secretary_dashboard")


class SecretaryPostponeSlotView(SecretaryRequiredMixin, View):
    def get(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        if not DrSecretary.objects.filter(
            secretary=request.user,
            dr_specialist=slot.dr_specialist,
            is_active=True,
        ).exists():
            messages.error(request, "شما به این پزشک اختصاص ندارید.")
            return redirect("appointments:secretary_dashboard")
        form = PostponeSlotForm(initial={
            "new_date": slot.date,
            "new_start_hour": slot.start_hour,
            "new_end_hour": slot.end_hour,
        })
        return render(request, "appointments/postpone_slot.html", {
            "form": form,
            "slot": slot,
        })

    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        if not DrSecretary.objects.filter(
            secretary=request.user,
            dr_specialist=slot.dr_specialist,
            is_active=True,
        ).exists():
            messages.error(request, "شما به این پزشک اختصاص ندارید.")
            return redirect("appointments:secretary_dashboard")
        form = PostponeSlotForm(request.POST)
        if form.is_valid():
            slot.date = form.cleaned_data["new_date"]
            slot.start_hour = form.cleaned_data["new_start_hour"]
            slot.end_hour = form.cleaned_data["new_end_hour"]
            slot.save()
            messages.success(request, "نوبت به روز شد.")
            return redirect("appointments:secretary_dashboard")
        return render(request, "appointments/postpone_slot.html", {
            "form": form,
            "slot": slot,
        })


class MarkVisitedView(DoctorRequiredMixin, View):
    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        dr_specialist = slot.dr_specialist
        if dr_specialist.doctor != request.user and not request.user.is_staff:
            messages.error(request, "شما مجاز به انجام این عملیات نیستید.")
            return redirect("appointments:doctor_dashboard")
        if slot.status not in [
            VisitStatus.RESERVED,
            VisitStatus.WAITING_FOR_VISIT,
            VisitStatus.RESERVED_BY_PAY,
        ]:
            messages.error(request, "این نوبت قابل تکمیل نیست.")
            return redirect("appointments:doctor_dashboard")
        slot.status = VisitStatus.VISITED
        slot.save()
        messages.success(request, f"ویزیت بیمار {slot.patient_name} با موفقیت تکمیل شد.")
        return redirect("appointments:doctor_dashboard")


class SecretaryMarkVisitedView(SecretaryRequiredMixin, View):
    def post(self, request, pk):
        slot = get_object_or_404(DrVisitTimeSlots, pk=pk)
        active_assignment = DrSecretary.objects.filter(
            secretary=request.user,
            dr_specialist=slot.dr_specialist,
            is_active=True,
        ).exists()
        if not active_assignment and not request.user.is_staff:
            messages.error(request, "شما مجاز به انجام این عملیات نیستید.")
            return redirect("appointments:secretary_dashboard")
        if slot.status not in [
            VisitStatus.RESERVED,
            VisitStatus.WAITING_FOR_VISIT,
            VisitStatus.RESERVED_BY_PAY,
        ]:
            messages.error(request, "این نوبت قابل تکمیل نیست.")
            return redirect("appointments:secretary_dashboard")
        slot.status = VisitStatus.VISITED
        slot.save()
        messages.success(request, f"ویزیت بیمار {slot.patient_name} با موفقیت تکمیل شد.")
        return redirect("appointments:secretary_dashboard")


class SecretaryBookSlotView(SecretaryRequiredMixin, View):
    def get(self, request, dr_specialist_pk):
        dr_specialist = get_object_or_404(DrSpecialist, pk=dr_specialist_pk)
        if not DrSecretary.objects.filter(
            secretary=request.user,
            dr_specialist=dr_specialist,
            is_active=True,
        ).exists():
            messages.error(request, "You are not assigned to this doctor.")
            return redirect("appointments:secretary_dashboard")
        available_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist=dr_specialist,
            status=VisitStatus.AVAILABLE,
            date__gte=date.today(),
        ).order_by("date", "start_hour")
        form = BookSlotForm(available_slots=available_slots)
        return render(request, "appointments/secretary_book_slot.html", {
            "form": form,
            "dr_specialist": dr_specialist,
            "available_slots": available_slots,
        })

    def post(self, request, dr_specialist_pk):
        dr_specialist = get_object_or_404(DrSpecialist, pk=dr_specialist_pk)
        if not DrSecretary.objects.filter(
            secretary=request.user,
            dr_specialist=dr_specialist,
            is_active=True,
        ).exists():
            messages.error(request, "You are not assigned to this doctor.")
            return redirect("appointments:secretary_dashboard")
        available_slots = DrVisitTimeSlots.objects.filter(
            dr_specialist=dr_specialist,
            status=VisitStatus.AVAILABLE,
            date__gte=date.today(),
        )
        form = BookSlotForm(request.POST, available_slots=available_slots)
        if form.is_valid():
            slot = form.cleaned_data["slot"]
            slot.status = VisitStatus.RESERVED
            slot.patient_name = form.cleaned_data["patient_name"]
            slot.patient_phone_number = form.cleaned_data["patient_phone_number"]
            slot.patient_identity = form.cleaned_data["patient_identity"]
            slot.creator = request.user
            slot.save()
            messages.success(request, "نوبت با موفقیت رزرو شد.")
            return redirect("appointments:secretary_dashboard")
        return render(request, "appointments/secretary_book_slot.html", {
            "form": form,
            "dr_specialist": dr_specialist,
            "available_slots": available_slots,
        })
