from django.urls import path
from django.views.generic import RedirectView  
from main.views import show_mainpage

app_name = 'main'

urlpatterns = [
    path('', show_mainpage, name='show_mainpage'),
]