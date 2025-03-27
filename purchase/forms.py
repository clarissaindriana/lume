from django import forms

class PurchaseForm(forms.Form):
    full_name = forms.CharField(
        max_length=100, 
        widget=forms.TextInput(attrs={
            'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm',
            'placeholder': 'Enter your full name'
        }),
        error_messages={
            'required': 'Full name is required'
        }
    )
    
    phone = forms.CharField(
        max_length=20, 
        widget=forms.TextInput(attrs={
            'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm',
            'placeholder': 'Enter your phone number',
            'type': 'tel'
        }),
        error_messages={
            'required': 'Phone number is required'
        }
    )
    
    address = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm',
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
            'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm',
            'placeholder': 'Additional notes (Optional)',
            'rows': 2
        })
    )

    def clean_phone(self):
        """
        Basic phone number validation
        """
        phone = self.cleaned_data['phone']
        # Remove any non-digit characters
        phone = ''.join(filter(str.isdigit, phone))
        
        # Check if phone number has valid length
        if len(phone) < 10 or len(phone) > 15:
            raise forms.ValidationError('Please enter a valid phone number')
        
        return phone