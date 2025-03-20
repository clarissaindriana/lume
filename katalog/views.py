from django.shortcuts import render

def show_product(request):
    context = {

    }

    return render(request, "product.html", context)
