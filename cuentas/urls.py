from django.urls import path
from . import views

urlpatterns = [
    path("", views.login_view, name="login"),
    path("login/", views.login_view, name="login"),
    path("redirect/", views.redirect_por_rol, name="redirect_por_rol"),
    path("logout/", views.logout_view, name="logout"),
]