from django import forms
from .models import Job

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'salary', 'skills', 'location', 'description', 'image', 'latitude',
            'longitude', 'work_type', 'visa_sponsorship']
        widgets = {
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
            "description": forms.Textarea(attrs={"rows": 8}),
            "address": forms.TextInput(attrs={"placeholder": "266 Ferst Dr NW, Atlanta, GA"}),
        }