from django import forms

from insurance.models import BaseInsurance


class InsuranceForm(forms.ModelForm):
    """Form for creating/editing a patient's insurance record."""

    class Meta:
        model = BaseInsurance
        fields = ["insurance_type", "insurance_number", "franchise", "start_date", "end_date"]
        widgets = {
            "insurance_type": forms.Select(attrs={"class": "form-control"}),
            "insurance_number": forms.TextInput(attrs={"class": "form-control"}),
            "franchise": forms.NumberInput(attrs={"class": "form-control"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }
