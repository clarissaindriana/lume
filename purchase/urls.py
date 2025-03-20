from django.urls import path
from django.views.generic import RedirectView  
from purchase.views import show_purchase, show_shipment

app_name = 'purchase'

urlpatterns = [
    path('show-purchase/', show_purchase, name='show_purchase'),
    path('show-shipment/', show_shipment, name='show_shipment'),
]