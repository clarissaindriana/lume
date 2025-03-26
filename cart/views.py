from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpRequest
from django.urls import reverse
from .models import Product, CartItem

@login_required(login_url='authentication:login')
def show_cart(request):
    cart_items = CartItem.objects.filter(user=request.user).select_related('product')
    
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    
    cart_data = {
        str(item.product.id): {
            'name': item.product.product_name,
            'price': float(item.product.price),
            'quantity': item.quantity,
            'image': item.product.product_image if item.product.product_image else None,
            'stock': item.product.stock
        } for item in cart_items
    }
    
    return render(request, 'cart.html', {'cart': cart_data, 'total_price': total_price})


@login_required(login_url='authentication:login')
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    quantity_to_add = int(request.POST.get('quantity', 1))

    # Cek apakah item sudah ada di cart user
    cart_item, created = CartItem.objects.get_or_create(
        user=request.user, 
        product=product,
        defaults={'quantity': quantity_to_add}  # Jika belum ada, buat dengan quantity baru
    )

    if not created:  # Jika item sudah ada, update jumlahnya
        total_quantity = cart_item.quantity + quantity_to_add

        if total_quantity > product.stock:
            return JsonResponse({'status': 'out_of_stock', 'message': 'Stok tidak cukup untuk produk ini'})

        cart_item.quantity = total_quantity
        cart_item.save()

    return JsonResponse({'status': 'success', 'message': 'Produk ditambahkan ke keranjang!'})

@login_required(login_url='authentication:login')
def delete_product(request, product_id):
    try:
        cart_item = CartItem.objects.get(user=request.user, product_id=product_id)
        
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()
        
        return JsonResponse({'status': 'success', 'message': 'Item quantity reduced'})
    
    except CartItem.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Item not found'}, status=404)
