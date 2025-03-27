from django.urls import path
from django.views.generic import RedirectView  # Import RedirectView
from authentication.views import login_user, register, logout_user, show_account, update_profile, change_password
from authentication.views import manage_bank_card, remove_bank_card, add_bank_card, update_bank_card, check_bank_card
from authentication.views import verify_otp, resend_otp

app_name = 'authentication'

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', login_user, name='login'),
    path('logout/', logout_user, name='logout'),
    path('account/', show_account, name='show_account'),
    path('account/update/', update_profile, name='update_profile'),
    path('account/password/', change_password, name='change_password'), 
    path('bank-card/', manage_bank_card, name='manage_bank_card'),
    path('bank-card/add/', add_bank_card, name='add_bank_card'),
    path('bank-card/update/', update_bank_card, name='update_bank_card'),
    path('bank-card/remove/', remove_bank_card, name='remove_bank_card'),
    path('check-bank-card/', check_bank_card, name='check_bank_card'),
    path('verify-otp/', verify_otp, name='verify_otp'),
    path('resend-otp/', resend_otp, name='resend_otp'),

]