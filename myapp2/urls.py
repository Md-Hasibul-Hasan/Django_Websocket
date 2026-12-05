from django.urls import path
from . import views

urlpatterns = [
    path('<str:grp_name>/', views.index, name='index')
]
