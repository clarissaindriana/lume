import random
import io
import base64
from PIL import Image, ImageDraw, ImageFont
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout, login
from authentication.forms import RegistrationForm, CustomLoginForm
from django.contrib.auth.decorators import login_required
from authentication.forms import ProfileUpdateForm
from authentication.models import Profile, OTP
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
<<<<<<< HEAD
from cart.models import CartItem  
from products.models import Product

=======
from django.utils.crypto import get_random_string
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.contrib.auth.models import User
from authentication.forms import BankCardForm
from authentication.models import BankCard
>>>>>>> e64f25868bfcfbce1f20696c45c498692b59ccac

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            request.session['registration_data'] = {
                'username': form.cleaned_data['username'],
                'email': form.cleaned_data['email'],
                'password': form.cleaned_data['password1'],
                'phone_number': form.cleaned_data['phone_number'],
                'role': form.cleaned_data['role'],
                'display_name': form.cleaned_data['display_name']
            }
            
            # Generate OTP
            otp_code = str(random.randint(100000, 999999))
            request.session['otp_code'] = otp_code
            request.session['otp_attempts'] = 0
            
            # Kirim email OTP
            subject = 'Verify your email'
            message = f'Your OTP code is: {otp_code}\nThis code is valid for 5 minutes.'
            from_email = 'lume.marketplacepkpl@gmail.com'
            recipient_list = [form.cleaned_data['email']]
            
            send_mail(subject, message, from_email, recipient_list, fail_silently=False)
            
            return redirect('authentication:verify_otp')
            
    else:
        form = RegistrationForm()
    return render(request, 'register.html', {'form': form})

def login_user(request):
<<<<<<< HEAD
    if request.method == 'POST':
        form = CustomLoginForm(data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            # Migrate session cart to database
            session_cart = request.session.get('cart', {})
            for product_id, item in session_cart.items():
                try:
                    product = Product.objects.get(id=product_id)
                    cart_item, created = CartItem.objects.get_or_create(
                        user=user, product=product,
                        defaults={'quantity': item['quantity']}
                    )
                    if not created:
                        cart_item.quantity += item['quantity']
                        cart_item.save()
                except Product.DoesNotExist:
                    continue

            # Bersihkan session cart setelah migrasi
            request.session['cart'] = {}
            request.session.modified = True

            # Redirect sesuai role user
            if user.profile.role == "user":
                return redirect('main:show_mainpage')
            elif user.profile.role == "seller":
                return redirect('products:product_list')

    else:
        form = CustomLoginForm()

    context = {'form': form}
=======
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
>>>>>>> e64f25868bfcfbce1f20696c45c498692b59ccac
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

def verify_otp(request):
    if 'registration_data' not in request.session:
        return redirect('authentication:register')
    
    if request.method == 'POST':
        otp_code = request.POST.get('otp_code')
        stored_otp = request.session.get('otp_code')
        
        if otp_code == stored_otp:
            # OTP valid, buat user baru
            reg_data = request.session['registration_data']
            
            # Buat user
            user = User.objects.create_user(
                username=reg_data['username'],
                email=reg_data['email'],
                password=reg_data['password'],
                is_active=True
            )
            
            # Buat profile
            Profile.objects.create(
                user=user,
                phone_number=reg_data['phone_number'],
                role=reg_data['role'],
                display_name=reg_data['display_name']
            )
            
            # Bersihkan session
            del request.session['registration_data']
            del request.session['otp_code']
            del request.session['otp_attempts']
            
            # Login user
            login(request, user)
            
            messages.success(request, 'Registration successful!')
            return redirect('authentication:login')
        else:
            # OTP tidak valid
            otp_attempts = request.session.get('otp_attempts', 0) + 1
            request.session['otp_attempts'] = otp_attempts
            
            if otp_attempts >= 3:
                # Bersihkan session setelah 3x gagal
                del request.session['registration_data']
                del request.session['otp_code']
                del request.session['otp_attempts']
                messages.error(request, 'Maximum OTP attempts reached. Please register again.')
                return redirect('authentication:register')
            
            messages.error(request, f'Invalid OTP code. {3 - otp_attempts} attempts remaining.')
    
    return render(request, 'verify_otp.html')

def resend_otp(request):
    if 'registration_data' not in request.session:
        return redirect('authentication:register')
    
    # Generate OTP baru
    otp_code = str(random.randint(100000, 999999))
    request.session['otp_code'] = otp_code
    request.session['otp_attempts'] = 0
    
    # Kirim email OTP
    subject = 'Verify your Email - New OTP'
    message = f'Your OTP code is: {otp_code}\nThis code is valid for 5 minutes.'
    from_email = 'lume.marketplacepkpl@gmail.com'
    recipient_list = [request.session['registration_data']['email']]
    
    send_mail(subject, message, from_email, recipient_list, fail_silently=False)
    
    messages.success(request, 'New OTP code has been sent to your email')
    return redirect('authentication:verify_otp')


@login_required(login_url='authentication:login')
def manage_bank_card(request):
    try:
        bank_card = request.user.bank_card
        return render(request, 'bank_card_details.html', {
            'bank_card': bank_card,
            'masked_card_number': bank_card.mask_card_number()
        })
    except BankCard.DoesNotExist:
        return render(request, 'no_bank_card.html')

@login_required(login_url='authentication:login')
def add_bank_card(request):
    if request.method == 'POST':
        form = BankCardForm(request.POST)
        if form.is_valid():
            bank_card = form.save(commit=False)
            bank_card.user = request.user
            bank_card.save()
            
            messages.success(request, 'Bank card details saved successfully!')
            return redirect('authentication:manage_bank_card')
    else:
        form = BankCardForm()

    return render(request, 'add_bank_card.html', {'form': form})

@login_required(login_url='authentication:login')
def update_bank_card(request):
    try:
        bank_card = request.user.bank_card
    except BankCard.DoesNotExist:
        messages.error(request, 'No bank card found to update.')
        return redirect('authentication:add_bank_card')

    if request.method == 'POST':
        form = BankCardForm(request.POST, instance=bank_card)
        if form.is_valid():
            form.save()
            messages.success(request, 'Bank card details updated successfully!')
            return redirect('authentication:manage_bank_card')
    else:
        form = BankCardForm(instance=bank_card)

    return render(request, 'update_bank_card.html', {
        'form': form,
        'masked_card_number': bank_card.mask_card_number()
    })

@login_required(login_url='authentication:login')
def remove_bank_card(request):
    try:
        bank_card = request.user.bank_card
        bank_card.delete()
        messages.success(request, 'Bank card removed successfully!')
    except BankCard.DoesNotExist:
        messages.error(request, 'No bank card found to remove.')
    
    return redirect('authentication:add_bank_card')

@login_required(login_url='authentication:login')
def check_bank_card(request):
    try:
        bank_card = request.user.bank_card
        return JsonResponse({
            'has_bank_card': True,
            'bank_card': {
                'card_holder_name': bank_card.card_holder_name,
                'card_number': bank_card.card_number,
                'bank': bank_card.get_bank_display(),
                'expiry_date': bank_card.expiry_date.strftime('%m/%Y')
            }
        })
    except BankCard.DoesNotExist:
        return JsonResponse({'has_bank_card': False})