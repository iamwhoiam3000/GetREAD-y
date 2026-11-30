
from django.urls import path
from django.contrib.auth import views as auth_views

from . import views


urlpatterns = [
    # Student registration
    path('register/', views.register, name='register'),

    # Student login
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='registration/login.html'
        ),
        name='login'
    ),

    # Student logout
    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),
]
