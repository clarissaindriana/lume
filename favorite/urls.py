from django.urls import path
from .views import toggle_favorite, favorite_list

app_name = 'favorite'

urlpatterns = [
    path('toggle/<uuid:product_id>/', toggle_favorite, name='toggle_favorite'),
    path('favorite-list/', favorite_list, name='favorite_list'),
]
