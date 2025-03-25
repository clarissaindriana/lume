from django.urls import path
from .views import show_review, add_review, delete_review, get_product_reviews_json, add_review_json, delete_review_json

app_name = 'review'

urlpatterns = [
    path('<uuid:product_id>/', show_review, name='show_review'),
    path('add/<uuid:product_id>/', add_review, name='add_review'),  # Change to match product_id
    path('delete/<uuid:pk>/', delete_review, name='delete_review'),
    path('api/<int:pk>/reviews/', get_product_reviews_json, name='get_product_reviews_json'),
    path('api/<int:pk>/add/', add_review_json, name='add_review_json'),
    path('api/<uuid:pk>/delete/', delete_review_json, name='delete_review_json'),
]
