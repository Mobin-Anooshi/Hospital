from django.shortcuts import render


def health_check(request):
    """Simple health-check page."""
    return render(request, "common/health_check.html")
