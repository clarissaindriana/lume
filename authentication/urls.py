from django.urls import path
from django.views.generic import RedirectView  # Import RedirectView
from authentication.views import login_user, register, logout_user, show_account, update_profile, change_password

app_name = 'authentication'

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', login_user, name='login'),
    path('logout/', logout_user, name='logout'),
    path('account/', show_account, name='show_account'),
    path('account/update/', update_profile, name='update_profile'),
    path('account/password/', change_password, name='change_password'), 
]