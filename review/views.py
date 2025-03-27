from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required

from products.models import Product
from review.forms import ReviewForm
from review.models import Rating
from authentication.models import Profile

def show_review(request, product_id):
    product = get_object_or_404(Product.objects.prefetch_related('ratings'), id=product_id)
    user_rating = None
    
    if request.user.is_authenticated:
        user_rating = Rating.objects.filter(
            product=product, 
            user=request.user
        ).first()
    
    context = {
        'product': product,
        'user_rating': user_rating,
    }
    return render(request, "review.html", context)

@login_required
def give_rating(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    rating, created = Rating.objects.get_or_create(
        user=request.user,
        product=product,
        defaults={'score': 0, 'review': ''}
    )
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=rating)
        if form.is_valid():
            form.save()
            return redirect('review:show_review', product_id=product.id)
    else:
        form = ReviewForm(instance=rating)
    
    return render(request, 'give_rating.html', {
        'form': form,
        'product': product,
        'is_update': not created
    })

def delete_review(request, pk):
    rating = get_object_or_404(Rating, pk=pk)
    
    if rating.user != request.user:
        return HttpResponseForbidden("You don't have permission to delete this review")
    
    if request.method == 'POST':
        product_id = rating.product.id
        rating.delete()
        return redirect('review:show_review', product_id=product_id)
    
    return redirect('review:show_review', product_id=rating.product.id)