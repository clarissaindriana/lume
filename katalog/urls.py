from django.urls import path
from django.views.generic import RedirectView  
from katalog.views import show_product

app_name = 'katalog'

urlpatterns = [
    path('show-product/', show_product, name='show_product'),
]