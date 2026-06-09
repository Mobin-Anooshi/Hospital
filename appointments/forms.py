from django import forms

from appointments.models import DrAvailability, DrSpecialist, DrTiming, DrVisitTimeSlots


class BookSlotForm(forms.Form):
    slot = forms.ModelChoiceField(
        queryset=DrVisitTimeSlots.objects.none(),
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    patient_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    patient_phone_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    patient_identity = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, available_slots=None, **kwargs):
        super().__init__(*args, **kwargs)
        if available_slots is not None:
            self.fields["slot"].queryset = available_slots


class DrTimingForm(forms.ModelForm):
    class Meta:
        model = DrTiming
        fields = ["dr_specialist", "week_day", "start_hour", "end_hour", "is_used"]
        widgets = {
            "dr_specialist": forms.Select(attrs={"class": "form-control"}),
            "week_day": forms.Select(attrs={"class": "form-control"}),
            "start_hour": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 09:00"}),
            "end_hour": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 17:00"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["dr_specialist"].queryset = DrSpecialist.objects.filter(
                doctor=user
            ).select_related("specialist_clinic__specialist")


class DrAvailabilityForm(forms.ModelForm):
    class Meta:
        model = DrAvailability
        fields = [
            "dr_specialist", "date", "week_day", "start_hour",
            "end_hour", "remained_capacity", "visit_type",
        ]
        widgets = {
            "dr_specialist": forms.Select(attrs={"class": "form-control"}),
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "week_day": forms.Select(attrs={"class": "form-control"}),
            "start_hour": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 09:00"}),
            "end_hour": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 17:00"}),
            "remained_capacity": forms.NumberInput(attrs={"class": "form-control"}),
            "visit_type": forms.Select(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["dr_specialist"].queryset = DrSpecialist.objects.filter(
                doctor=user
            ).select_related("specialist_clinic__specialist")


class AddSecretaryForm(forms.Form):
    secretary_email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )


class PostponeSlotForm(forms.Form):
    new_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    new_start_hour = forms.TimeField(
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
    )
    new_end_hour = forms.TimeField(
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
    )
