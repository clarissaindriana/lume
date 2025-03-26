from django.urls import path
from . import views
from products.views import *

app_name = 'products'

urlpatterns = [
    path('', product_list, name='product_list'),
    path('product/<uuid:id>/', product_detail, name='product_detail'),
    path('add/', add_product, name='add_product'),
    path('update/<uuid:id>/', update_product, name='update_product'),
    path('delete/<uuid:id>/', delete_product, name='delete_product'),
]