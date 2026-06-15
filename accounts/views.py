from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView, View

from accounts.forms import (
    ChangePasswordForm,
    CompleteRegistrationForm,
    LoginForm,
    OTPForm,
    PhoneForm,
    ProfileForm,
    RegisterForm,
)
from accounts.mixins import DoctorRequiredMixin, PatientRequiredMixin, SecretaryRequiredMixin
from his_sync.models import (
    HisSyncRequest,
    PatientBedridden,
    PatientDrug,
    PatientGivenService,
    PatientMarcoPacs,
    PatientReception,
)


class LandingView(TemplateView):
    template_name = "landing.html"


class AccountsHomeView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        user = request.user
        if not user.national_id:
            messages.warning(request, "برای ادامه لطفاً پروفایل خود را تکمیل کنید.")
            return redirect("accounts:profile")
        if user.is_staff or user.is_superuser:
            return redirect("panel:dashboard")
        if user.roles.filter(name="doctor").exists():
            return redirect("appointments:doctor_dashboard")
        if user.roles.filter(name="secretary").exists():
            return redirect("appointments:secretary_dashboard")
        return redirect("appointments:patient_dashboard")


class LoginView(CreateView):
    form_class = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        return self._handle_request(request, *args, **kwargs)

    def _handle_request(self, request, *args, **kwargs):
        from django.contrib.auth.views import LoginView as BaseLoginView
        return BaseLoginView.as_view(
            form_class=LoginForm,
            template_name="accounts/login.html",
            redirect_authenticated_user=True,
        )(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy("accounts:home")


class LogoutView(TemplateView):
    def get(self, request, *args, **kwargs):
        from django.contrib.auth import logout
        from django.shortcuts import redirect
        logout(request)
        return redirect("accounts:login")


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        from accounts.models import Role
        response = super().form_valid(form)
        role, _ = Role.objects.get_or_create(name="patient")
        self.object.roles.add(role)
        auth_login(self.request, self.object)
        return response


# ---------------------------------------------------------------------------
# Profile Page — personal info + change password
# ---------------------------------------------------------------------------

class ProfileView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        form = ProfileForm(instance=request.user)
        pw_form = ChangePasswordForm()
        return render(request, "accounts/profile.html", {"form": form, "pw_form": pw_form})

    def post(self, request, *args, **kwargs):
        form = ProfileForm(request.POST, instance=request.user)
        pw_form = ChangePasswordForm()
        if form.is_valid():
            form.save()
            messages.success(request, "اطلاعات شما با موفقیت ذخیره شد.")
            return redirect("accounts:profile")
        return render(request, "accounts/profile.html", {"form": form, "pw_form": pw_form})


class ChangePasswordView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        form = ChangePasswordForm(request.POST)
        profile_form = ProfileForm(instance=request.user)
        if form.is_valid():
            if not request.user.check_password(form.cleaned_data["current_password"]):
                messages.error(request, "رمز عبور فعلی اشتباه است.")
                return redirect("accounts:profile")
            request.user.set_password(form.cleaned_data["new_password1"])
            request.user.save()
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, request.user)
            messages.success(request, "رمز عبور با موفقیت تغییر کرد.")
        return redirect("accounts:profile")


# ---------------------------------------------------------------------------
# Phase A3 — Patient Medical History
# ---------------------------------------------------------------------------

class PatientHistoryView(PatientRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        national_id = request.user.national_id
        context = {
            "national_id": national_id,
            "has_national_id": bool(national_id),
            "receptions": [],
            "drugs": [],
            "services": [],
            "pacs": [],
            "bedridden": [],
            "sync_requests": [],
            "pending_request": False,
        }
        if national_id:
            context.update(self._get_history_context(national_id))
            context["sync_requests"] = request.user.his_sync_requests.order_by("-created_at")[:5]
            context["pending_request"] = request.user.his_sync_requests.filter(
                status=HisSyncRequest.SyncStatus.PENDING
            ).exists()
        return render(request, "accounts/patient_history.html", context)

    def post(self, request, *args, **kwargs):
        national_id = request.user.national_id
        if not national_id:
            messages.error(request, "ابتدا کد ملی خود را در پروفایل وارد کنید.")
            return redirect("accounts:profile")

        existing = HisSyncRequest.objects.filter(
            user=request.user, status__in=["PENDING", "PROCESSING"]
        ).exists()
        if existing:
            messages.warning(request, "یک درخواست در حال پردازش است. لطفاً صبر کنید.")
            return redirect("accounts:patient_history")

        from his_sync.his_client import HISApiClient

        sync_request = HisSyncRequest.objects.create(
            user=request.user,
            national_id=national_id,
            status=HisSyncRequest.SyncStatus.PROCESSING,
        )

        last_sync = HisSyncRequest.objects.filter(
            user=request.user,
            status=HisSyncRequest.SyncStatus.COMPLETED,
        ).order_by("-completed_at").first()
        last_sync_date = last_sync.completed_at if last_sync else None

        client = HISApiClient()
        results = client.sync_all_for_patient(national_id, last_sync_date=last_sync_date)

        if results["reception"] or results["marcopacs"]:
            sync_request.status = HisSyncRequest.SyncStatus.COMPLETED
            sync_request.completed_at = timezone.now()
            sync_request.save()
            messages.success(request, "سوابق پزشکی با موفقیت دریافت شد. اطلاعات در حال به‌روزرسانی است.")
        else:
            sync_request.status = HisSyncRequest.SyncStatus.FAILED
            sync_request.save()
            messages.error(request, "خطا در دریافت سوابق. لطفاً دوباره تلاش کنید.")

        return redirect("accounts:patient_history")

    def _get_history_context(self, national_id):
        return {
            "receptions": PatientReception.objects.filter(national_no=national_id).order_by("-created_at")[:20],
            "drugs": PatientDrug.objects.filter(
                referral_document_id__in=PatientReception.objects.filter(
                    national_no=national_id
                ).values_list("reception_id", flat=True)
            ).order_by("-created_at")[:20],
            "services": PatientGivenService.objects.filter(
                reception_id__in=PatientReception.objects.filter(
                    national_no=national_id
                ).values_list("reception_id", flat=True)
            ).order_by("-created_at")[:20],
            "pacs": PatientMarcoPacs.objects.filter(national_no=national_id).order_by("-created_at")[:20],
            "bedridden": PatientBedridden.objects.filter(national_number=national_id).order_by("-created_at")[:20],
        }


# ---------------------------------------------------------------------------
# Phase B — Phone-based OTP Registration (3 steps)
# ---------------------------------------------------------------------------

class RegisterPhoneView(View):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = PhoneForm()
        return render(request, "accounts/register_phone.html", {"form": form})

    def post(self, request, *args, **kwargs):
        form = PhoneForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data["phone_number"]

            # Check if user with this phone already exists
            from accounts.models import User
            existing = User.objects.filter(phone_number=phone, is_active=True).first()
            if existing:
                messages.info(request, "این شماره قبلاً ثبت شده است. لطفاً وارد شوید.")
                return redirect("accounts:login")

            # Create temporary inactive user
            from accounts.models import User, Verification
            user = User.objects.create(
                phone_number=phone,
                email=f"temp_{phone}@temp.com",
                is_active=False,
            )
            verification = Verification.objects.create(
                user=user,
                code="1111",
                expires_at=timezone.now() + timezone.timedelta(minutes=10),
                verification_type="PHONE",
            )
            request.session["reg_user_id"] = str(user.id)
            request.session["reg_phone"] = phone
            messages.success(request, "کد تایید ارسال شد.")
            return redirect("accounts:register_verify")
        return render(request, "accounts/register_phone.html", {"form": form})


class RegisterVerifyView(View):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        if "reg_user_id" not in request.session:
            return redirect("accounts:register")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = OTPForm()
        phone = request.session.get("reg_phone", "")
        return render(request, "accounts/register_verify.html", {"form": form, "phone": phone})

    def post(self, request, *args, **kwargs):
        form = OTPForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["code"]
            user_id = request.session.get("reg_user_id")

            from accounts.models import Verification
            from django.utils import timezone
            try:
                verification = Verification.objects.get(
                    user_id=user_id,
                    code=code,
                    verification_type=Verification.VerificationType.PHONE,
                    is_verified=False,
                    expires_at__gte=timezone.now(),
                )
                verification.is_verified = True
                verification.save()
                return redirect("accounts:register_complete")
            except Verification.DoesNotExist:
                form.add_error("code", "کد وارد شده اشتباه است یا منقضی شده است.")

        phone = request.session.get("reg_phone", "")
        return render(request, "accounts/register_verify.html", {"form": form, "phone": phone})


class RegisterCompleteView(View):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        if "reg_user_id" not in request.session:
            return redirect("accounts:register")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = CompleteRegistrationForm()
        return render(request, "accounts/register_complete.html", {"form": form})

    def post(self, request, *args, **kwargs):
        form = CompleteRegistrationForm(request.POST)
        if form.is_valid():
            from accounts.models import Role, User
            user_id = request.session.get("reg_user_id")
            try:
                user = User.objects.get(pk=user_id)
            except User.DoesNotExist:
                messages.error(request, "خطایی رخ داده. لطفاً دوباره ثبت‌نام کنید.")
                return redirect("accounts:register")

            username = form.cleaned_data["username"]
            user.email = f"{username}@qiyasi.local"
            user.first_name = form.cleaned_data["first_name"]
            user.last_name = form.cleaned_data["last_name"]
            user.phone_number = request.session.get("reg_phone", user.phone_number)
            user.set_password(form.cleaned_data["password1"])
            user.is_active = True
            user.save()

            role, _ = Role.objects.get_or_create(name="patient")
            user.roles.add(role)

            auth_login(request, user)

            # Clear session
            request.session.pop("reg_user_id", None)
            request.session.pop("reg_phone", None)

            messages.success(request, "ثبت‌نام با موفقیت انجام شد.")
            return redirect("appointments:patient_dashboard")

        return render(request, "accounts/register_complete.html", {"form": form})


