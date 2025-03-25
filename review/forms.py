from django import forms
from .models import ReviewEntry

class ReviewEntryForm(forms.ModelForm):
    class Meta:
        model = ReviewEntry
        fields = ['review_text']
