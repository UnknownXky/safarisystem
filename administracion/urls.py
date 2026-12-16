from django.urls import path
from . import views

urlpatterns = [
    path("panel/", views.admin_panel, name="admin_panel"),
    path("productos/", views.gestion_productos, name="gestion_productos"),
    path("productos/<int:producto_id>/toggle/", views.toggle_producto, name="toggle_producto"),
    path("usuarios/", views.gestion_usuarios, name="gestion_usuarios"),
    path("usuarios/<int:usuario_id>/editar/", views.editar_usuario, name="editar_usuario"),
    path("usuarios/<int:usuario_id>/eliminar/", views.eliminar_usuario, name="eliminar_usuario"),
    path("mesas/", views.gestion_mesas, name="gestion_mesas"),
    path("mesas/<int:mesa_id>/editar/", views.editar_mesa, name="editar_mesa"),
    path("mesas/<int:mesa_id>/eliminar/", views.eliminar_mesa, name="eliminar_mesa"),
]