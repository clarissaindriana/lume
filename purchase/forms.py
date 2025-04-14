import re
from django import forms

class PurchaseForm(forms.Form):
    full_name = forms.CharField(
        max_length=100, 
        widget=forms.TextInput(attrs={
            'class': 'appearance-none block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm',
            'placeholder': 'Enter your full name'
        }),
        error_messages={
            'required': 'Full name is required'
        }
    )
    
    phone = forms.CharField(
        max_length=13, 
        widget=forms.TextInput(attrs={
            'class': 'appearance-none block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm',
            'placeholder': 'Enter your phone number',
            'type': 'tel'
        }),
        error_messages={
            'required': 'Phone number is required'
        }
    )
    
    address = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'appearance-none block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm resize-none',
            'placeholder': 'Enter your full shipping address',
            'rows': 3
        }),
        error_messages={
            'required': 'Shipping address is required'
        }
    )
    
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'appearance-none block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm resize-none',
            'placeholder': 'Additional notes (Optional)',
            'rows': 2
        })
    )

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        # Remove any non-digit characters
        phone = ''.join(filter(str.isdigit, phone))
        
        # Check if phone number has valid length
        if len(phone) < 10 or len(phone) > 15:
            raise forms.ValidationError('Please enter a valid phone number')
        
        return phone
    
    def clean_address(self):
        address = self.cleaned_data.get('address')
        if re.search(r'[<>]|<script.*?>.*?</script>', address, re.IGNORECASE):
            raise forms.ValidationError("Address contains forbidden characters.")
        return address

    def clean_notes(self):
        notes = self.cleaned_data.get('notes', '')
        if re.search(r'[<>]|<script.*?>.*?</script>', notes, re.IGNORECASE):
            raise forms.ValidationError("Notes contain forbidden characters.")
        return notes