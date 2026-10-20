from django import forms


class EmailForm(forms.Form):
    subject = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Write the subject to your email"}),
    )
    body = forms.CharField(
        max_length=5000,
        widget=forms.Textarea(attrs={"rows": 10, "placeholder": "Write out an email to a candidate!"}),
    )

    def clean_subject(self):
        subject = self.cleaned_data["subject"].strip()
        # subject has to be one line so we have to make sure it has no \n or \r characters
        if "\n" in subject or "\r" in subject:
            raise forms.ValidationError("Subject must be a single line.")
        # subject has to be non-empty
        if not subject:
            raise forms.ValidationError("Subject can't be empty.")
        return subject

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        # email also has to be non-empty
        if not body:
            raise forms.ValidationError("Email can't be empty.")
        return body