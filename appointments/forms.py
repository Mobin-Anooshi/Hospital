from django import forms

from appointments.models import DrAvailability, DrSpecialist, DrTiming, DrVisitTimeSlots, WeekDays


class BookSlotForm(forms.Form):
    """Form used by patients or secretaries to book an available slot."""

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


class DrTimingForm(forms.Form):
    """
    فرم ثبت برنامه هفتگی دکتر
    Doctor sets: which day + time range + max patients
    """
    week_day = forms.ChoiceField(
        choices=WeekDays.choices,
        label="روز هفته",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    start_hour = forms.TimeField(
        label="ساعت شروع",
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )
    end_hour = forms.TimeField(
        label="ساعت پایان",
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control'
        })
    )
    max_patients = forms.IntegerField(
        label="حداکثر تعداد بیمار",
        min_value=1,
        max_value=100,
        initial=20,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    weeks_ahead = forms.IntegerField(
        label="برای چند هفته آینده",
        min_value=1,
        max_value=8,
        initial=2,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )

    def clean(self):
        cd = super().clean()
        start = cd.get('start_hour')
        end = cd.get('end_hour')
        if start and end and end <= start:
            raise forms.ValidationError("ساعت پایان باید بعد از ساعت شروع باشد.")
        return cd


class DrAvailabilityForm(forms.ModelForm):
    """Form for creating/editing a doctor's date-specific availability window."""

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
    """Form for a doctor to add a secretary by email."""

    secretary_email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )


class PostponeSlotForm(forms.Form):
    """Form for postponing a booked slot to a new date/time."""

    new_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    new_start_hour = forms.TimeField(
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
    )
    new_end_hour = forms.TimeField(
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
    )
