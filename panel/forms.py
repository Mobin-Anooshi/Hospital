from django import forms

from appointments.models import PollQuestions
from hospital.models import Hospital, Address
from appointments.models import Clinic
from insurance.models import InsuranceType


class AddressForm(forms.ModelForm):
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
    class Meta:
        model = Clinic
        fields = ["title", "hospital"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "hospital": forms.Select(attrs={"class": "form-control"}),
        }


class InsuranceTypeForm(forms.ModelForm):
    class Meta:
        model = InsuranceType
        fields = ["title"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
        }


class PollQuestionForm(forms.ModelForm):
    class Meta:
        model = PollQuestions
        fields = ["hospital", "question"]
        widgets = {
            "hospital": forms.Select(attrs={"class": "form-control"}),
            "question": forms.TextInput(attrs={"class": "form-control"}),
        }


class CreateDoctorForm(forms.Form):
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
    email = forms.EmailField(
        label="ایمیل منشی",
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
    dr_specialist = forms.ModelChoiceField(
        label="پزشک",
        queryset=None,
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from appointments.models import DrSpecialist
        self.fields["dr_specialist"].queryset = DrSpecialist.objects.select_related(
            "doctor", "specialist_clinic__specialist"
        ).all()


class SpecialistForm(forms.ModelForm):
    class Meta:
        from appointments.models import Specialist
        model = Specialist
        fields = ["speciality"]
        widgets = {
            "speciality": forms.TextInput(attrs={"class": "form-control"}),
        }
