from django.urls import path
from . import views

urlpatterns = [
    path("panel/", views.admin_panel, name="admin_panel"),
    path("productos/", views.gestion_productos, name="gestion_productos"),
    path("productos/<int:producto_id>/toggle/", views.toggle_producto, name="toggle_producto"),
]