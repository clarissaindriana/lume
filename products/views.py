from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .models import Product
from authentication.models import Profile
from .forms import ProductForm
from django.db.models import Avg

def product_list(request):
    user = request.user
    profile = None
    if user.is_authenticated:
        try:
            profile = Profile.objects.get(user=user)
        except Profile.DoesNotExist:
            pass
    
    query = request.GET.get('q', '')
    filter_option = request.GET.get('filter', '')
    
    products = Product.objects.all()
    
    if profile and profile.role == 'seller':
        products = products.filter(user=user)

    if query:
        products = products.filter(
            Q(product_name__icontains=query) | Q(description__icontains=query))

    if filter_option == 'price_high_low':
        products = products.order_by('-price')
    elif filter_option == 'price_low_high':
        products = products.order_by('price')
    elif filter_option == 'rating_high':
        products = products.annotate(avg_rating=Avg('ratings__score')).order_by('-avg_rating')
    
    favorited_products = []
    if user.is_authenticated:
        from favorite.models import Favorite
        favorited_products = Favorite.objects.filter(user=user).values_list('product_id', flat=True)

    return render(request, 'product_list.html', {
        'products': products,
        'favorited_products': favorited_products,
        'current_filter': filter_option,
    })

@login_required(login_url='authentication:login')
def add_product(request):
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'seller':
        return JsonResponse({"success": False, "error": "Unauthorized"}, status=403)
    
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

    if product.user != request.user:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)

    product.delete()
    return JsonResponse({"status": "success"})