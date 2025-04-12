from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .models import Product
from authentication.models import Profile
from .forms import ProductForm

def product_list(request):
    user = request.user
    profile = None
    if user.is_authenticated:
        try:
            profile = Profile.objects.get(user=user)
        except Profile.DoesNotExist:
            # Create a default profile or handle the case appropriately
            pass
    
    # Add the missing query variable initialization
    query = request.GET.get('q', '')  
    
    # It seems products is not defined before the query filter is applied
    products = Product.objects.all()
    
    if query:
        products = products.filter(
            Q(product_name__icontains=query) | Q(description__icontains=query)
        )
    
    # Get favorited products for the current user
    favorited_products = []
    if user.is_authenticated:
        # Import inside the function to avoid circular import
        from favorite.models import Favorite
        favorited_products = Favorite.objects.filter(user=user).values_list('product_id', flat=True)

    return render(request, 'product_list.html', {
        'products': products,
        'favorited_products': favorited_products
    })

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'product_detail.html', {'product': product})

@login_required(login_url='authentication:login')
def add_product(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.user = request.user  
            product.save()
            return JsonResponse({'success': True, 'redirect_url': '/products/'})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    
    form = ProductForm()
    return render(request, "add_product.html", {'form': form})

@login_required(login_url='authentication:login')
def update_product(request, id):
    product = get_object_or_404(Product, pk=id)

    # Hanya pemilik produk yang bisa mengedit
    if product.user != request.user:
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True, 'redirect_url': '/products/'})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    
    form = ProductForm(instance=product)
    return render(request, "update_product.html", {'form': form, 'product': product})

@require_POST
@login_required(login_url='authentication:login')
def delete_product(request, id):
    product = get_object_or_404(Product, pk=id)

    # Hanya pemilik produk yang boleh menghapus
    if product.user != request.user:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)

    product.delete()
    return JsonResponse({"status": "success"})
