from django.shortcuts import render


def health_check(request):
    return render(request, "common/health_check.html")
