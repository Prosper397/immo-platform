from django import forms

from properties.models import Contact


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ["name", "email", "phone", "message"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Votre nom complet",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "vous@exemple.com",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "+228 90 00 00 00 (optionnel)",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Bonjour, je suis intéressé par ce bien...",
                }
            ),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "")
        if phone and len(phone) < 6:
            raise forms.ValidationError("Numéro de téléphone trop court.")
        return phone
