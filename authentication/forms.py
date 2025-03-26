# forms.py
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.forms import AuthenticationForm
from authentication.models import Profile
from django.contrib.auth.forms import PasswordChangeForm

class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES, required=True, label="Role")
    display_name = forms.CharField(max_length=50, required=True, label="Display Name")  # Add this line

    class Meta:
        model = User
        fields = ['username', 'display_name', 'email', 'phone_number', 'password1', 'password2', 'role']  # Add display_name here

    def save(self, commit=True):
        user = super().save(commit=False)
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