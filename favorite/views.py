import ipaddress
from django.views.decorators.http import require_POST
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Favorite
from products.models import Product
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)


def is_internal_ip(url):
    try:
        hostname = urlparse(url).hostname
        if hostname is None:
            return False
        
        # Check for localhost and loopback addresses
        if hostname == 'localhost' or hostname == '127.0.0.1':
            return True
            
        # Check for file:// protocol
        if urlparse(url).scheme == 'file':
            return True
            
        # Check for private IP ranges
        try:
            ip = ipaddress.ip_address(hostname)
            return ip.is_private or ip.is_loopback
        except ValueError:
            # If hostname is not a valid IP address, check if it resolves to localhost
            return hostname.endswith('.local') or hostname.endswith('.localhost')
            
    except (ValueError, AttributeError):
        # If there's any error parsing the URL, consider it unsafe
        return True  # Safer to assume it's internal if we can't parse it

@login_required(login_url='authentication:login')
@require_POST
def add_favorite(request, product_id):
    try:
        product = get_object_or_404(Product, id=product_id)
        if product.user == request.user:
            return JsonResponse({"status": "error", "message": "Tidak bisa favorit produk sendiri"}, status=403)

        Favorite.objects.get_or_create(user=request.user, product=product)
        return JsonResponse({"status": "added", "product_id": str(product.id)})
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=400)

@require_POST
def remove_favorite(request, product_id):
    logger.info(f"Request to remove product: {product_id} by user {request.user}")
    try:
        product = get_object_or_404(Product, id=product_id)
        Favorite.objects.filter(user=request.user, product=product).delete()
        return JsonResponse({"status": "removed", "product_id": str(product.id)})
    except Exception as e:
        logger.error(f"Error removing favorite: {e}")
        return JsonResponse({"status": "error", "message": str(e)}, status=400)


@login_required(login_url='authentication:login')
def favorite_list(request):
    favorites = Favorite.objects.filter(user=request.user).select_related('product')
    
    # Create a safe list with sanitized image URLs
    safe_favorites = []
    for fav in favorites:
        # If URL is potentially unsafe, replace it with a placeholder
        if is_internal_ip(fav.product.product_image):
            # Create a copy of the product to avoid modifying the database
            product_copy = fav.product
            product_copy.product_image = "/static/images/placeholder.jpg"
            fav.product = product_copy
        safe_favorites.append(fav)
    
    return render(request, "favorite.html", {"favorites": safe_favorites})

