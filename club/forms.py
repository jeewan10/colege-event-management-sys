from django import forms
from .models import Club

class ClubUpdateForm(forms.ModelForm):
    class Meta:
        model = Club
        fields = ['name', 'description', 'logo']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter club name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Describe your club\'s vision...'}),
            'logo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }