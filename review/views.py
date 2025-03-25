import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from review.models import ReviewEntry
from products.models import Product
from authentication.models import Profile  # Import Profile model
from review.forms import ReviewEntryForm
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.db.models import Q

def show_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    order = request.GET.get('order', 'newest')

    # Filter review berdasarkan produk yang ditemukan
    if order == 'oldest':
        reviews = ReviewEntry.objects.filter(product=product).select_related('user').order_by('time')
    else:
        reviews = ReviewEntry.objects.filter(product=product).select_related('user').order_by('-time')

    # Check if the current user is the author of each review
    for review in reviews:
        review.is_author = request.user.is_authenticated and review.user == request.user

    # Check user role for permissions
    can_add_review = False
    if request.user.is_authenticated:
        try:
            profile = Profile.objects.get(user=request.user)
            can_add_review = profile.role == 'user'
        except Profile.DoesNotExist:
            can_add_review = False

    context = {
        'reviews': reviews,
        'product': product,
        'order': order,
        'can_add_review': can_add_review
    }
    
    return render(request, 'page.html', context)





@csrf_exempt
@login_required
def add_review(request, product_id):
    # Check if user has 'user' role
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'user':
            return HttpResponse("Only users can add reviews", status=403)
    except Profile.DoesNotExist:
        return HttpResponse("User profile not found", status=403)
    
    product = get_object_or_404(Product, id=product_id)
    form = ReviewEntryForm(request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.product = product
            review.review_text = review.review_text.replace("\r", "\n")
            review.save()

            # Return JSON response
            return JsonResponse({
                'username': review.user.username,
                'time': review.time.strftime("%B %d, %Y, %I:%M %p"),
                'review_text': review.review_text,
            })
        else:
            return HttpResponse("Form tidak valid", status=400)

    # Render the template
    context = {
        'form': form,
        'product': product
    }
    return render(request, "add_review.html", context)



@login_required
def delete_review(request, pk):
    review = get_object_or_404(ReviewEntry, pk=pk)
    
    # Check if the user is the author of the review
    if review.user != request.user:
        return HttpResponseForbidden("You don't have permission to delete this review")
    
    if request.method == 'POST':
        product_id = review.product.id
        review.delete()
        return redirect('review:show_review', product_id=product_id)
    
    return redirect('review:show_review', product_id=review.product.id)


@csrf_exempt
def get_product_reviews_json(request, pk):
    try:
        product = get_object_or_404(Product, pk=pk)
        order = request.GET.get('order', 'newest')

        if order == 'oldest':
            reviews = ReviewEntry.objects.filter(product=product).order_by('time')
        else:
            reviews = ReviewEntry.objects.filter(product=product).order_by('-time')

        reviews_data = [{
            'id': review.id,
            'username': review.user.username,
            'review_text': review.review_text,
            'time': review.time.strftime("%Y-%m-%d %H:%M:%S"),
        } for review in reviews]

        return JsonResponse({
            'status': 'success',
            'product_id': pk,
            'reviews': reviews_data
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)

@csrf_exempt
def add_review_json(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'error', 'message': 'Authentication required'}, status=401)
    
    # Check if user has 'user' role
    try:
        profile = Profile.objects.get(user=request.user)
        if profile.role != 'user':
            return JsonResponse({'status': 'error', 'message': 'Only users can add reviews'}, status=403)
    except Profile.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'User profile not found'}, status=403)
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product = get_object_or_404(Product, pk=pk)

            review = ReviewEntry.objects.create(
                user=request.user,
                product=product,
                review_text=data.get('review_text', '').replace('\r', '\n'),
            )

            return JsonResponse({
                'status': 'success',
                'review': {
                    'id': review.id,
                    'username': review.user.username,
                    'review_text': review.review_text,
                    'time': review.time.strftime("%Y-%m-%d %H:%M:%S"),
                }
            })
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=400)

@csrf_exempt
def delete_review_json(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'error', 'message': 'Authentication required'}, status=401)
    
    try:
        if request.method == 'DELETE':
            review = get_object_or_404(ReviewEntry, pk=pk)
            
            # Check if the user is the author of the review
            if review.user != request.user:
                return JsonResponse({'status': 'error', 'message': 'You do not have permission to delete this review'}, status=403)
            
            review.delete()
            return JsonResponse({
                'status': 'success',
                'message': 'Review berhasil dihapus.'
            })
        else:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid request method.'
            }, status=405)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)
