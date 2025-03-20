from django.shortcuts import render

def show_cart(request):
    context = {

    }

    return render(request, "cart.html", context)
