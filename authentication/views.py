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