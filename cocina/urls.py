from django.urls import path
from . import views

urlpatterns = [
    path("comandas/", views.cocina_comandas, name="cocina_panel"),
    path("comanda/<int:pedido_id>/estado/", views.cambiar_estado_comanda, name="cambiar_estado_comanda"),
]