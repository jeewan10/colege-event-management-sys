from django import forms

from .models import Event
from hall.models import Hall


class EventEditForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "venue", "fee", "start_time", "end_time"]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-field",
                    "placeholder": "Event title…",
                }
            ),
            "fee": forms.NumberInput(
                attrs={
                    "class": "form-field",
                    "placeholder": "0.00",
                    "step": "0.01",
                    "min": "0",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-field",
                    "rows": 5,
                    "placeholder": "Describe the event…",
                }
            ),
            "venue": forms.Select(
                attrs={
                    "class": "form-field",
                }
            ),
            "start_time": forms.DateTimeInput(
                attrs={
                    "class": "form-field",
                    "type": "datetime-local",
                },
                format="%Y-%m-%dT%H:%M",
            ),
            "end_time": forms.DateTimeInput(
                attrs={
                    "class": "form-field",
                    "type": "datetime-local",
                },
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["venue"].queryset = Hall.objects.all()
        self.fields["venue"].empty_label = "— No venue assigned —"
        # Pre-format datetime values for datetime-local input
        if self.instance and self.instance.pk:
            if self.instance.start_time:
                self.initial["start_time"] = self.instance.start_time.strftime(
                    "%Y-%m-%dT%H:%M"
                )
            if self.instance.end_time:
                self.initial["end_time"] = self.instance.end_time.strftime(
                    "%Y-%m-%dT%H:%M"
                )

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_time")
        end = cleaned.get("end_time")
        if start and end and end <= start:
            raise forms.ValidationError("End time must be after start time.")
        return cleaned
