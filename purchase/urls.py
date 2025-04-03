from django.urls import path
from .views import show_purchase, process_purchase, show_shipment, show_order_history, seller_order_management, update_order_status, seller_shipment_details

app_name = 'purchase'

urlpatterns = [
    path('show-purchase/', show_purchase, name='show_purchase'),
    path('process/', process_purchase, name='process_purchase'),
    path('shipment/<str:order_id>/', show_shipment, name='show_shipment'), 
    path('order-history/', show_order_history, name='order_history'),
    path('seller-orders/', seller_order_management, name='seller_order_management'),
    path('update-order-status/<str:order_id>/', update_order_status, name='update_order_status'),
    path('seller-shipment/<str:order_id>/', seller_shipment_details, name='seller_shipment_details'),
]