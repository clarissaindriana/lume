from django.urls import path
from django.views.generic import RedirectView
from review.views import delete_review, show_review, give_rating

app_name = 'review'

urlpatterns = [
    path('<uuid:product_id>/', show_review, name='show_review'),
    path('add/<uuid:product_id>/', give_rating, name='give_rating'),  
    path('delete/<uuid:pk>/', delete_review, name='delete_review'),
]
