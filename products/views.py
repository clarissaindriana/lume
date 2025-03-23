from django.shortcuts import render, get_object_or_404, redirect
from .models import Product
from authentication.models import Profile
from .forms import ProductForm
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

def product_list(request):
    user = request.user
    query = request.GET.get('q')

    if user.is_authenticated:
        profile = Profile.objects.get(user=user)

        if profile.role == 'seller':
            products = Product.objects.filter(user=request.user)
        else:
            products = Product.objects.all()
    else:
        products = Product.objects.all()

    if query:
        products = products.filter(
            Q(product_name__icontains=query) | Q(description__icontains=query)
        )
    return render(request, 'product_list.html', {'products': products})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'product_detail.html', {'product': product})

@csrf_exempt
@login_required(login_url='authentication:login')
def add_product(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.user = request.user
            product.save()
            return redirect('products:product_list')
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = ProductForm()
    context = {'form': form}
    return render(request, "add_product.html", context)

@csrf_exempt
@login_required(login_url='authentication:login')
def update_product(request, id):
    product = get_object_or_404(Product, pk=id)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            return redirect('products:product_list')
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = ProductForm(instance=product)

    context = {'form': form, 'product': product}
    return render(request, "update_product.html", context)

@csrf_exempt
@login_required(login_url='authentication:login')
def delete_product(request, id):
    if request.method == 'POST':
        product = get_object_or_404(Product, pk=id)
        product.delete()
        return JsonResponse({"status": "success"})
    else:
        return JsonResponse({"status": "error", "message": "Invalid request method"}, status=400)