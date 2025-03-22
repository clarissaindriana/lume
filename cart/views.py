from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required(login_url='authentication:login')
def show_cart(request):
    context = {

    }

    return render(request, "cart.html", context)
