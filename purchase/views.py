from django.shortcuts import render

def show_purchase(request):
    context = {

    }

    return render(request, "purchase.html", context)

def show_shipment(request):
    context = {

    }

    return render(request, "shipment.html", context)