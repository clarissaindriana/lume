from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpRequest
from django.urls import reverse
from .models import Product

@login_required(login_url='authentication:login')
def show_cart(request):
    cart = request.session.get('cart', {})
    
    # Ambil produk dari database untuk memastikan stok terbaru
    updated_cart = {}
    for product_id, item in cart.items():
        product = Product.objects.filter(id=product_id).first()
        if product:
            updated_cart[product_id] = {
                **item,
                'stock': product.stock  # Pastikan stok selalu terbaru dari database
            }
    
    total_price = sum(item['price'] * item['quantity'] for item in updated_cart.values())
    return render(request, 'cart.html', {'cart': updated_cart, 'total_price': total_price})

def add_to_cart(request, product_id):
    cart = request.session.get('cart', {})
    product = get_object_or_404(Product, id=product_id)
    
    quantity_to_add = int(request.POST.get('quantity', 1))
    existing_quantity = cart[str(product_id)]['quantity'] if str(product_id) in cart else 0
    total_quantity = existing_quantity + quantity_to_add
    
    if total_quantity > product.stock:
        return JsonResponse({'status': 'out_of_stock', 'message': 'Stok tidak cukup untuk produk ini'})
    
    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] = min(total_quantity, product.stock)
    else:
        cart[str(product_id)] = {
            'name': product.product_name,
            'price': float(product.price),
            'quantity': quantity_to_add,
            'image': product.product_image if product.product_image else None
        }
    
    request.session['cart'] = cart
    request.session.modified = True
    return JsonResponse({'status': 'success', 'message': 'Produk ditambahkan ke keranjang!', 'cart': cart})

def delete_product(request: HttpRequest, product_id):
    cart = request.session.get('cart', {})
    
    # Cek apakah produk ada dalam cart
    if str(product_id) in cart:
        if cart[str(product_id)]['quantity'] > 1:
            cart[str(product_id)]['quantity'] -= 1
        else:
            del cart[str(product_id)]
        
        request.session['cart'] = cart  # Simpan kembali cart ke session
        request.session.modified = True  # Pastikan session diperbarui
        return JsonResponse({'status': 'success', 'message': 'Item quantity reduced', 'cart': cart})
    
    return JsonResponse({'status': 'error', 'message': 'Item not found'}, status=404)