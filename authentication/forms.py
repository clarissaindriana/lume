# forms.py
import html
import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.forms import AuthenticationForm
from authentication.models import Profile
from django.contrib.auth.forms import PasswordChangeForm
from authentication.models import BankCard
from django.core.validators import RegexValidator, EmailValidator, ValidationError


def validate_password_strength(value):
    if not re.search(r'[A-Z]', value) or not re.search(r'[0-9]', value) or not re.search(r'[@$!%*?&]', value):
        raise ValidationError("Password must contain at least one uppercase letter, one number, and one special character")
    return value

class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True,validators=[EmailValidator])
    phone_number = forms.CharField(max_length=15, required=True)
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES, required=True, label="Role")
    display_name = forms.CharField(max_length=50, required=True, label="Display Name")  # Add this line
    password1 = forms.CharField(
        widget=forms.PasswordInput,
        validators=[validate_password_strength],
        label="Password"
    )
    class Meta:
        model = User
        fields = ['username', 'display_name', 'email', 'phone_number', 'password1', 'password2', 'role']  # Add display_name here

    def clean_email(self):
        email = self.cleaned_data.get('email')
        email = email.strip()
        email = html.escape(email)
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists")
        return email
    
    def clean_display_name(self):
        display_name = self.cleaned_data.get('display_name')
        display_name = display_name.strip() 
        display_name = html.escape(display_name)
        return display_name
    
    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        phone_number = phone_number.strip()  
        return phone_number
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not re.match(r'^[\w]+$', username):  # hanya alphanumeric dan underscores
            raise forms.ValidationError("Username contains invalid characters")
        username = html.escape(username)
        return username
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_active = False
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            # Create Profile and save all fields
            Profile.objects.create(
                user=user, 
                phone_number=self.cleaned_data['phone_number'],
                role=self.cleaned_data['role'],
                display_name=self.cleaned_data['display_name'] 
            )
        return user


class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))
    captcha = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Captcha'}))

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)  # Ambil request dari kwargs
        super().__init__(*args, **kwargs)

        # Jika login_attempts >= 5, captcha jadi wajib
        if self.request and self.request.session.get('login_attempts', 0) >= 5:
            self.fields['captcha'].required = True


class ProfileUpdateForm(forms.ModelForm):
    email = forms.EmailField(required=True)
    display_name = forms.CharField(max_length=50, required=True, label="Display Name")
    phone_number = forms.CharField(max_length=15, required=True)
    
    class Meta:
        model = Profile
        fields = ['display_name', 'phone_number']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super(ProfileUpdateForm, self).__init__(*args, **kwargs)
        if self.user:
            self.fields['email'].initial = self.user.email
            
    def save(self, commit=True):
        profile = super().save(commit=False)
        if commit:
            # Update user's email
            user = profile.user
            user.email = self.cleaned_data['email']
            user.save()
            profile.save()
        return profile
    
class BankCardForm(forms.ModelForm):
    card_number = forms.CharField(
        validators=[
            RegexValidator(
                regex=r'^\d{16}$', 
                message='Card number must be 16 digits'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'block w-full rounded-md border-0 px-4 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 placeholder:text-gray-400 focus:ring-2 focus:ring-inset focus:ring-indigo-600 sm:text-sm sm:leading-6',
            'placeholder': 'Enter 16-digit card number'
        })
    )
    
    cvv = forms.CharField(
        validators=[
            RegexValidator(
                regex=r'^\d{3,4}$', 
                message='CVV must be 3 or 4 digits'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'block w-full rounded-md border-0 px-4 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 placeholder:text-gray-400 focus:ring-2 focus:ring-inset focus:ring-indigo-600 sm:text-sm sm:leading-6',
            'type': 'password',
            'placeholder': 'CVV'
        }),
        required=False
    )

    expiry_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'block w-full rounded-md border-0 px-4 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 placeholder:text-gray-400 focus:ring-2 focus:ring-inset focus:ring-indigo-600 sm:text-sm sm:leading-6',
            'type': 'date'
        }),
        input_formats=['%Y-%m-%d']
    )

    class Meta:
        model = BankCard
        fields = ['card_holder_name', 'card_number', 'bank', 'expiry_date', 'cvv']
        widgets = {
            'card_holder_name': forms.TextInput(attrs={
                'class': 'block w-full rounded-md border-0 px-4 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 placeholder:text-gray-400 focus:ring-2 focus:ring-inset focus:ring-indigo-600 sm:text-sm sm:leading-6',
                'placeholder': 'Name as on card'
            }),
            'bank': forms.Select(attrs={
                'class': 'block w-full rounded-md border-0 px-4 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 placeholder:text-gray-400 focus:ring-2 focus:ring-inset focus:ring-indigo-600 sm:text-sm sm:leading-6'
            })
        }

    def clean_expiry_date(self):
        from django.utils import timezone
        expiry_date = self.cleaned_data['expiry_date']
        if expiry_date < timezone.now().date():
            raise forms.ValidationError("Card has expired")
        return expiry_date