from django.urls import path
from . import views

app_name = 'SumTube_Project'

urlpatterns = [
    path('', views.index, name='index'),
    path('results/', views.get_results, name='results'),
]
