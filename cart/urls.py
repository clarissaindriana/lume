from django.urls import path
from django.views.generic import RedirectView  
from cart.views import delete_product, show_cart, add_to_cart

app_name = 'cart'

urlpatterns = [
    path('show-cart/', show_cart, name='show_cart'),
    path('add/<uuid:product_id>/', add_to_cart, name='add_to_cart'),
    path('delete/<uuid:product_id>/', delete_product, name='delete_product'),
]