from django.shortcuts import render

def show_mainpage(request):
    context = {

    }

    return render(request, "mainpage.html", context)
