from django.shortcuts import render

# Create your views here.

def index(request, grp_name):
    return render(request, 'myapp2/index.html', {'grp_name': grp_name})
