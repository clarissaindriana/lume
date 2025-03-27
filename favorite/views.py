from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Favorite
from products.models import Product
from uuid import UUID

@login_required(login_url='authentication:login')
def toggle_favorite(request, product_id):
    try:
        # Directly use the product_id as it should already be a UUID
        product = get_object_or_404(Product, id=product_id)
        
        # Try to find an existing favorite
        existing_favorite = Favorite.objects.filter(user=request.user, product=product).first()
        
        if existing_favorite:
            # If favorite exists, remove it
            existing_favorite.delete()
            return JsonResponse({"status": "removed"})
        else:
            # Create a new favorite
            Favorite.objects.create(user=request.user, product=product)
            return JsonResponse({"status": "added"})
    
    except Exception as e:
        # Log the error for debugging
        print(f"Error in toggle_favorite: {e}")
        return JsonResponse({"status": "error", "message": str(e)}, status=400)

@login_required(login_url='authentication:login')
def favorite_list(request):
    favorites = Favorite.objects.filter(user=request.user).select_related('product')
    return render(request, "favorite.html", {"favorites": favorites})