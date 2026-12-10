from django.urls import path
from . import views

urlpatterns = [
    path("pos/", views.ventas_pos, name="ventas_pos"),
    path("cobrar/<int:pedido_id>/", views.cobrar_pedido, name="cobrar_pedido"),
    path("boleta/", views.simular_boleta, name="simular_boleta_demo"),
    path("boleta/<int:venta_id>/", views.simular_boleta, name="simular_boleta"),
]