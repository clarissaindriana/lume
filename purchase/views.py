from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required(login_url='authentication:login')
def show_purchase(request):
    context = {

    }

    return render(request, "purchase.html", context)

@login_required(login_url='authentication:login')
def show_shipment(request):
    context = {

    }

    return render(request, "shipment.html", context)