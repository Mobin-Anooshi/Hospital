from django import forms

from appointments.models import DrSpecialist, PollQuestions, WeekDays
from hospital.models import Hospital, Address
from appointments.models import Clinic
from insurance.models import InsuranceType


class AddressForm(forms.ModelForm):
    """Form for creating/editing an Address."""

    class Meta:
        model = Address
        fields = ["street", "city", "state", "postal_code", "country", "detail", "latitude", "longitude"]
        widgets = {
            "street": forms.TextInput(attrs={"class": "form-control"}),
            "city": forms.TextInput(attrs={"class": "form-control"}),
            "state": forms.TextInput(attrs={"class": "form-control"}),
            "postal_code": forms.TextInput(attrs={"class": "form-control"}),
            "country": forms.TextInput(attrs={"class": "form-control"}),
            "detail": forms.TextInput(attrs={"class": "form-control"}),
            "latitude": forms.NumberInput(attrs={"class": "form-control"}),
            "longitude": forms.NumberInput(attrs={"class": "form-control"}),
        }


class HospitalForm(forms.ModelForm):
    """Form for creating/editing a Hospital."""

    class Meta:
        model = Hospital
        fields = ["title", "phone_number", "website", "visit_reserve_fee", "logo_url", "domain_url"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "website": forms.URLInput(attrs={"class": "form-control"}),
            "visit_reserve_fee": forms.NumberInput(attrs={"class": "form-control"}),
            "logo_url": forms.URLInput(attrs={"class": "form-control"}),
            "domain_url": forms.URLInput(attrs={"class": "form-control"}),
        }


class ClinicForm(forms.ModelForm):
    """Form for creating/editing a Clinic."""

    class Meta:
        model = Clinic
        fields = ["title", "hospital"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "hospital": forms.Select(attrs={"class": "form-control"}),
        }


class InsuranceTypeForm(forms.ModelForm):
    """Form for creating/editing an InsuranceType."""

    class Meta:
        model = InsuranceType
        fields = ["title"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
        }


class PollQuestionForm(forms.ModelForm):
    """Form for creating/editing a PollQuestion."""

    class Meta:
        model = PollQuestions
        fields = ["hospital", "question"]
        widgets = {
            "hospital": forms.Select(attrs={"class": "form-control"}),
            "question": forms.TextInput(attrs={"class": "form-control"}),
        }


class CreateDoctorForm(forms.Form):
    """Form to register a new doctor user and their specialist profile."""

    email = forms.EmailField(
        label="ایمیل",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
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
    phone_number = forms.CharField(
        label="شماره تلفن",
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    password = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    specialist = forms.ModelChoiceField(
        label="تخصص",
        queryset=None,
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    clinic = forms.ModelChoiceField(
        label="کلینیک",
        queryset=None,
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    visit_length = forms.IntegerField(
        label="مدت ویزیت (دقیقه)",
        initial=15,
        min_value=5,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from appointments.models import Specialist, Clinic
        self.fields["specialist"].queryset = Specialist.objects.all()
        self.fields["clinic"].queryset = Clinic.objects.select_related("hospital").all()


class SecretaryForm(forms.Form):
    """Form for creating a new secretary and assigning them to a doctor."""

    user_email = forms.EmailField(
        label="ایمیل منشی",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    first_name = forms.CharField(
        label="نام",
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    last_name = forms.CharField(
        label="نام خانوادگی",
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    phone_number = forms.CharField(
        label="شماره موبایل",
        max_length=15,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    password = forms.CharField(
        label="رمز عبور موقت",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        min_length=6,
    )
    dr_specialist = forms.ModelChoiceField(
        queryset=DrSpecialist.objects.select_related(
            "doctor", "specialist_clinic__specialist"
        ).all(),
        label="پزشک مربوطه",
        empty_label="انتخاب پزشک...",
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    def label_from_instance(self, obj):
        return f"دکتر {obj.doctor.get_full_name()} — {obj.specialist_clinic.specialist.speciality}"


class SpecialistForm(forms.ModelForm):
    """Form for creating/editing a Specialist."""

    class Meta:
        from appointments.models import Specialist
        model = Specialist
        fields = ["speciality"]
        widgets = {
            "speciality": forms.TextInput(attrs={"class": "form-control"}),
        }


class DrTimingForm(forms.Form):
    """
    فرم تعریف برنامه هفتگی برای پزشک (توسط ادمین)
    """
    dr_specialist = forms.ModelChoiceField(
        queryset=DrSpecialist.objects.select_related(
            'doctor', 'specialist_clinic__specialist'
        ).all(),
        label="پزشک",
        empty_label="انتخاب پزشک...",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    week_day = forms.ChoiceField(
        choices=WeekDays.choices,
        label="روز هفته",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    start_hour = forms.TimeField(
        label="ساعت شروع",
        widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'})
    )
    end_hour = forms.TimeField(
        label="ساعت پایان",
        widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'})
    )
    visit_duration_minutes = forms.IntegerField(
        label="مدت هر ویزیت (دقیقه)",
        min_value=1,
        max_value=180,
        initial=15,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    weeks_ahead = forms.IntegerField(
        label="تولید نوبت برای چند هفته آینده",
        min_value=1,
        max_value=12,
        initial=2,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )

    def clean(self):
        cd = super().clean()
        if cd.get('start_hour') and cd.get('end_hour'):
            if cd['end_hour'] <= cd['start_hour']:
                raise forms.ValidationError("ساعت پایان باید بعد از ساعت شروع باشد.")
        return cd
