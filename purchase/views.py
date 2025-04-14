import uuid
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.urls import reverse
from purchase.forms import PurchaseForm
from purchase.models import Order, OrderItem
from cart.models import CartItem
from products.models import Product
from authentication.models import Profile


@login_required(login_url='login')
def show_purchase(request):
    cart_items = CartItem.objects.filter(user=request.user).select_related('product')
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    
    purchase_form = PurchaseForm()
    
    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'purchase_form': purchase_form
    }
    return render(request, 'purchase.html', context)


@login_required(login_url='login')
@transaction.atomic
def process_purchase(request):
    if request.method == 'POST':
        cart_items = CartItem.objects.filter(user=request.user).select_related('product')
        
        # Check if cart is empty
        if not cart_items.exists():
            return JsonResponse({
                'status': 'error', 
                'message': 'Your cart is empty',
                'errors': {'general': ['Your shopping cart is empty. Please add items before checkout.']}
            }, status=400)
        
        # First check stock availability before form validation
        for cart_item in cart_items:
            if cart_item.quantity > cart_item.product.stock:
                return JsonResponse({
                    'status': 'error', 
                    'message': f'Insufficient stock for {cart_item.product.product_name}',
                    'errors': {'stock': [f'Insufficient stock for {cart_item.product.product_name}. Only {cart_item.product.stock} available.']}
                }, status=400)
        
        form = PurchaseForm(request.POST)
        if not form.is_valid():
            # Improve error messages for better user understanding
            error_messages = {}
            for field, errors in form.errors.items():
                field_name = field
                if field == 'full_name':
                    field_name = 'Full Name'
                elif field == 'phone':
                    field_name = 'Phone Number'
                elif field == 'address':
                    field_name = 'Address'
                elif field == 'notes':
                    field_name = 'Additional Notes'
                
                error_messages[field] = [str(error) for error in errors]
            
            return JsonResponse({
                'status': 'error', 
                'message': 'Please correct the errors in the form',
                'errors': error_messages
            }, status=400)
        
      
        total_price = sum(item.product.price * item.quantity for item in cart_items)
        
        cleaned_data = form.cleaned_data
        complete_shipping_address = (
            f"{cleaned_data['full_name']}\n"
            f"{cleaned_data['phone']}\n"
            f"{cleaned_data['address']}\n"
            f"\nNotes: {cleaned_data.get('notes', 'No additional notes')}"
        )
        
        order = Order.objects.create(
            user=request.user,
            total_price=total_price,
            shipping_address=complete_shipping_address,
            billing_address=complete_shipping_address,
            payment_status='paid'
        )
        
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price
            )
            
            product = cart_item.product
            product.stock -= cart_item.quantity
            product.save()
        
        cart_items.delete()
        
        return JsonResponse({
            'status': 'success', 
            'order_id': str(order.id),
            'shipment_url': reverse('purchase:show_shipment', args=[str(order.id)])
        })
    
    return JsonResponse({
        'status': 'error', 
        'message': 'Invalid request method',
        'errors': {'general': ['Invalid request method. Please use POST to submit your order.']}
    }, status=400)


@login_required(login_url='login')
def show_shipment(request, order_id):
    try:
        # Validate order_id format first
        try:
            uuid_obj = uuid.UUID(str(order_id))
            order_id_str = str(uuid_obj)
        except (ValueError, TypeError):
            # Handle invalid UUID format by redirecting
            return redirect('products:product_list')
            
        order = Order.objects.prefetch_related('items__product').get(id=order_id_str, user=request.user)
        return render(request, 'shipment.html', {'order': order})
    except Order.DoesNotExist:
        return redirect('products:product_list')


@login_required(login_url='login')
def show_order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product').order_by('-created_at')
    
    context = {
        'orders': orders
    }
    return render(request, 'order_history.html', context)


@login_required(login_url='login')
def seller_order_management(request):
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'seller':
            return redirect('products:product_list')
    except Profile.DoesNotExist:
        # Return to product list instead of login for consistency with tests
        return redirect('products:product_list')
    
    seller_products = Product.objects.filter(user=request.user)
    seller_order_items = OrderItem.objects.filter(product__in=seller_products).select_related('order', 'product')
    
    orders = {}
    for item in seller_order_items:
        if item.order.id not in orders:
            orders[item.order.id] = {
                'order': item.order,
                'items': [],
                'seller_total_price': 0
            }
        orders[item.order.id]['items'].append(item)
        orders[item.order.id]['seller_total_price'] += item.price * item.quantity
    
    sorted_orders = sorted(orders.values(), key=lambda x: x['order'].created_at, reverse=True)
    
    context = {
        'seller_orders': sorted_orders
    }
    return render(request, 'seller_order_management.html', context)


@login_required(login_url='login')
def update_order_status(request, order_id):
    try:
        # Validasi UUID
        order_id = uuid.UUID(order_id)
    except ValueError:
        return JsonResponse({'status': 'error', 'message': 'Invalid order ID'}, status=400)

    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'seller':
            return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)
    except Profile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        try:
            order = Order.objects.get(id=order_id)
            
            new_status = request.POST.get('shipping_status')
            
            valid_statuses = dict(Order.SHIPPING_STATUS_CHOICES)
            if new_status not in valid_statuses:
                return JsonResponse({
                    'status': 'error', 
                    'message': 'Invalid shipping status'
                }, status=400)
            
            order.shipping_status = new_status
            order.save()
            
            return JsonResponse({
                'status': 'success', 
                'message': 'Order status updated successfully',
                'new_status': new_status,
                'status_display': valid_statuses[new_status]
            })
        
        except Order.DoesNotExist:
            return JsonResponse({
                'status': 'error', 
                'message': 'Order not found'
            }, status=404)
    
    return JsonResponse({
        'status': 'error', 
        'message': 'Invalid request method'
    }, status=400)


@login_required(login_url='login')
def seller_shipment_details(request, order_id):
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'seller':
            return redirect('products:product_list')
    except Profile.DoesNotExist:
        # Return to product list instead of login for consistency with tests
        return redirect('products:product_list')
    
    try:
        seller_products = Product.objects.filter(user=request.user)

        order_id = uuid.UUID(order_id)
        
        order = Order.objects.filter(id=order_id, items__product__in=seller_products).distinct().first()

        
        if not order:
            return redirect('purchase:seller_order_management')
        
        seller_order_items = order.items.filter(product__in=seller_products)
        seller_total_price = 0
        seller_order_items_with_total = []
        
        for item in seller_order_items:
            item_total_price = item.price * item.quantity
            seller_total_price += item_total_price
            
            seller_order_items_with_total.append({
                'item': item,
                'item_total_price': item_total_price
            })
        
        context = {
            'order': order,
            'seller_order_items': seller_order_items_with_total,
            'seller_total_price': seller_total_price
        }
        return render(request, 'seller_shipment_details.html', context)
    
    except Exception as e:
        print(f"Error in seller_shipment_details: {e}")
        return redirect('purchase:seller_order_management')