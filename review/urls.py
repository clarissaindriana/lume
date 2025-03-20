from django.urls import path
from django.views.generic import RedirectView  
from review.views import show_review

app_name = 'review'

urlpatterns = [
    path('show-review/', show_review, name='show_review'),
]