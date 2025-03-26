from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout, login
from authentication.forms import RegistrationForm, CustomLoginForm
from django.contrib.auth.decorators import login_required
from authentication.forms import ProfileUpdateForm
from authentication.models import Profile
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from cart.models import CartItem  
from products.models import Product
from django.utils.crypto import get_random_string
from django.contrib.auth import authenticate


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save() #register
            login(request, user)
            return redirect('authentication:login')  
    else:
        form = RegistrationForm()
    return render(request, 'register.html', {'form': form})


def login_user(request):
    # Print debug info
    print(f"Session login_attempts: {request.session.get('login_attempts', 0)}")
    print(f"Session captcha_text: {request.session.get('captcha_text', 'None')}")
    
    # Initialize error message
    error_message = None
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        entered_captcha = request.POST.get('captcha')
        
        # Check if captcha is required and valid
        captcha_required = request.session.get('login_attempts', 0) >= 5
        
        if captcha_required:
            expected_captcha = request.session.get('captcha_text', '')
            print(f"Entered captcha: '{entered_captcha}', Expected captcha: '{expected_captcha}'")
            
            # If captcha is required but invalid, don't even try to authenticate
            if not expected_captcha or entered_captcha != expected_captcha:
                request.session['login_attempts'] = request.session.get('login_attempts', 0) + 1
                generate_captcha(request)
                error_message = "Incorrect captcha, please try again."
                
                # Create form with the entered username/password but don't validate
                form = CustomLoginForm(request=request)
                form.fields['username'].initial = username
                
                context = {
                    'form': form,
                    'show_captcha': True,
                    'captcha_text': request.session.get('captcha_text', ''),
                    'error_message': error_message
                }
                return render(request, 'login.html', context)
        
        # If we get here, either captcha is not required or it's valid
        # Now try to authenticate
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            request.session['login_attempts'] = 0  # Reset hitungan gagal login
            request.session.pop('captcha_text', None)  # Hapus captcha setelah login sukses
            return redirect('main:show_mainpage')
        else:
            # Login failed, increment attempts
            request.session['login_attempts'] = request.session.get('login_attempts', 0) + 1
            error_message = "Invalid username or password."
            
            # Generate captcha if needed
            if request.session.get('login_attempts', 0) >= 5:
                generate_captcha(request)
    
    # For GET requests or failed POST requests
    form = CustomLoginForm(request=request)
    
    # Show captcha if needed
    show_captcha = request.session.get('login_attempts', 0) >= 5
    if show_captcha and not request.session.get('captcha_text'):
        generate_captcha(request)
    
    context = {
        'form': form,
        'show_captcha': show_captcha,
        'captcha_text': request.session.get('captcha_text', ''),
        'error_message': error_message
    }
    return render(request, 'login.html', context)




@login_required(login_url='authentication:login')
def logout_user(request):
    logout(request)
    return redirect('main:show_mainpage')

@login_required(login_url='authentication:login')
def show_account(request):
    context = {

    }

    return render(request, "account.html", context)

@login_required(login_url='authentication:login')
def update_profile(request):
    profile = get_object_or_404(Profile, user=request.user)
    
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('authentication:show_account')
    else:
        form = ProfileUpdateForm(instance=profile, user=request.user)
    
    context = {
        'form': form,
        'is_update': True  # Flag to indicate this is an update form
    }
    return render(request, 'update_profile.html', context)


@login_required(login_url='authentication:login')
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Important: update_session_auth_hash keeps the user logged in after password change
            update_session_auth_hash(request, user)
            return redirect('authentication:show_account')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'change_password.html', {
        'form': form
    })

def generate_captcha(request):
    """Function untuk generate captcha baru"""
    captcha_text = get_random_string(length=5, allowed_chars='ABCDEFGHJKLMNPQRSTUVWXYZ23456789')
    request.session['captcha_text'] = captcha_text
    print(f"Generated captcha: {captcha_text}")
    return captcha_text



