
from django.urls import path

from . import views

app_name = 'converter'

urlpatterns = [
    path('', views.converter_home, name='home'),
    path('convert/', views.convert_document, name='convert'),
]