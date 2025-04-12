from django.urls import path
from .views import add_favorite, remove_favorite, favorite_list

app_name = 'favorite'

urlpatterns = [
    path('add/<uuid:product_id>/', add_favorite, name='add_favorite'),
    path('remove/<uuid:product_id>/', remove_favorite, name='remove_favorite'),
    path('favorite-list/', favorite_list, name='favorite_list'),
]
