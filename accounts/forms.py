import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm

from accounts.models import User


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="نام کاربری",
        widget=forms.TextInput(attrs={"autofocus": True, "class": "form-control"}),
    )
    password = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )


class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = User
        fields = ["email", "phone_number", "first_name", "last_name"]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords do not match.")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


# --- OTP Registration Forms ---

class PhoneForm(forms.Form):
    phone_number = forms.CharField(
        label="شماره موبایل",
        max_length=11,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "09XXXXXXXXX",
            "dir": "ltr",
        }),
    )

    def clean_phone_number(self):
        phone = self.cleaned_data["phone_number"]
        if not re.match(r'^09\d{9}$', phone):
            raise forms.ValidationError("شماره موبایل معتبر نیست. فرمت: 09XXXXXXXXX")
        return phone


class OTPForm(forms.Form):
    code = forms.CharField(
        label="کد تایید",
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "کد ۴ رقمی",
            "dir": "ltr",
        }),
    )


class CompleteRegistrationForm(forms.Form):
    first_name = forms.CharField(
        label="نام",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    last_name = forms.CharField(
        label="نام خانوادگی",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    username = forms.CharField(
        label="نام کاربری",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "myusername", "dir": "ltr"}),
    )
    password1 = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"]
        email = f"{username}@qiyasi.local"
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("این نام کاربری قبلاً ثبت شده است.")
        return username

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("رمزها مطابقت ندارند.")
        return p2


# --- Profile Form ---

class ProfileForm(forms.ModelForm):
    national_id = forms.CharField(
        label="کد ملی",
        max_length=10,
        widget=forms.TextInput(attrs={"class": "form-control", "dir": "ltr", "placeholder": "۱۰ رقم"}),
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "national_id", "gender", "user_type"]
        labels = {
            "first_name": "نام",
            "last_name": "نام خانوادگی",
            "national_id": "کد ملی",
            "gender": "جنسیت",
            "user_type": "نوع کاربر",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "gender": forms.Select(attrs={"class": "form-control"}),
            "user_type": forms.Select(attrs={"class": "form-control"}),
        }

    def clean_national_id(self):
        nid = self.cleaned_data.get("national_id", "")
        if nid and not nid.isdigit():
            raise forms.ValidationError("کد ملی باید فقط شامل اعداد باشد.")
        if nid and len(nid) != 10:
            raise forms.ValidationError("کد ملی باید ۱۰ رقم باشد.")
        return nid


class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(
        label="رمز عبور فعلی",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    new_password1 = forms.CharField(
        label="رمز عبور جدید",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    new_password2 = forms.CharField(
        label="تکرار رمز عبور جدید",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    def clean(self):
        cd = super().clean()
        if cd.get("new_password1") and cd.get("new_password2"):
            if cd["new_password1"] != cd["new_password2"]:
                raise forms.ValidationError("رمزهای عبور با هم مطابقت ندارند.")
        return cd


# --- Doctor Patient History Form ---

class PatientHistorySearchForm(forms.Form):
    national_id = forms.CharField(
        label="کد ملی بیمار",
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "dir": "ltr",
            "placeholder": "کد ملی ۱۰ رقمی بیمار",
        }),
    )

    def clean_national_id(self):
        nid = self.cleaned_data["national_id"]
        if not re.match(r'^\d{10}$', nid):
            raise forms.ValidationError("کد ملی باید ۱۰ رقم باشد.")
        return nid

