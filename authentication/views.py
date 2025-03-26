import random
import io
import base64
from PIL import Image, ImageDraw, ImageFont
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
            if not expected_captcha or entered_captcha.upper() != expected_captcha:
                request.session['login_attempts'] = request.session.get('login_attempts', 0) + 1
                captcha_image = generate_captcha(request)
                error_message = "Incorrect captcha, please try again."
                
                # Create form with the entered username/password but don't validate
                form = CustomLoginForm(request=request)
                form.fields['username'].initial = username
                
                context = {
                    'form': form,
                    'show_captcha': True,
                    'captcha_image': captcha_image,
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
                captcha_image = generate_captcha(request)
    
    # For GET requests or failed POST requests
    form = CustomLoginForm(request=request)
    
    # Show captcha if needed
    show_captcha = request.session.get('login_attempts', 0) >= 5
    captcha_image = None
    if show_captcha:
        captcha_image = generate_captcha(request)
    
    context = {
        'form': form,
        'show_captcha': show_captcha,
        'captcha_image': captcha_image,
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
    """Generate a captcha image and return base64 encoded string"""
    # Generate random text
    captcha_text = get_random_string(length=5, allowed_chars='ABCDEFGHJKLMNPQRSTUVWXYZ23456789')
    request.session['captcha_text'] = captcha_text
    print(f"Generated captcha: {captcha_text}")
    
    # Create image
    width, height = 150, 50
    image = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(image)
    
    # Try to use a font, fall back to default if not available
    try:
        font = ImageFont.truetype('arial.ttf', 36)
    except IOError:
        font = ImageFont.load_default()
    
    # Draw text - using the newer method.
    # For newer versions of Pillow, use textbbox instead of textsize
    try:
        # Try the newer method first
        left, top, right, bottom = draw.textbbox((0, 0), captcha_text, font=font)
        text_width = right - left
        text_height = bottom - top
    except AttributeError:
        # Fall back to the older method
        text_width, text_height = draw.textsize(captcha_text, font=font)
    
    x = (width - text_width) // 2
    y = (height - text_height) // 2
    draw.text((x, y), captcha_text, font=font, fill=(0, 0, 0))
    
    # Add noise
    for _ in range(500):
        x = random.randint(0, width - 1)
        y = random.randint(0, height - 1)
        draw.point((x, y), fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
    
    # Add lines
    for _ in range(5):
        x1 = random.randint(0, width - 1)
        y1 = random.randint(0, height - 1)
        x2 = random.randint(0, width - 1)
        y2 = random.randint(0, height - 1)
        draw.line([(x1, y1), (x2, y2)], fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
    
    # Convert to base64
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"




