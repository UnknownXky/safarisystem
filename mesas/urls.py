from django.urls import path
from . import views

urlpatterns = [
    path("mapa/", views.mesero_panel, name="mesero_panel"),
    path("mesa/<int:mesa_id>/estado/", views.cambiar_estado_mesa, name="cambiar_estado_mesa"),
    path("tomar-pedido/", views.tomar_pedido, name="tomar_pedido"),
    path("entregas/", views.entregas_tiempos, name="entregas_tiempos"),
    path("pedido/<int:pedido_id>/entregar/", views.marcar_entregado, name="marcar_entregado"),
]