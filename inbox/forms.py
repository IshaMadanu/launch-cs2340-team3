from django import forms
from .models import Message

class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3, "placeholder": "Reach out to launch your career..."}),
        }

    def clean_body(self):
        # clean body (remove trailing spaces, )
        body = self.cleaned_data["body"].strip()
        # if body is empty
        if not body:
            raise forms.ValidationError("Message can't be empty.")
        return body