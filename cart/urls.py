from django.urls import path
from django.views.generic import RedirectView  
from cart.views import show_cart

app_name = 'cart'

urlpatterns = [
    path('show-cart/', show_cart, name='show_cart'),
]