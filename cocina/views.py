from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cuentas.decorators import rol_requerido

from mesas.models import Pedido


@rol_requerido("CHEF")
def cocina_comandas(request):
    estado_filtro = request.GET.get("estado", "activos")

    base_qs = (
        Pedido.objects.select_related("mesa", "mesero")
        .prefetch_related("detalles__producto")
    )

    comandas_en_cocina = base_qs.filter(estado=Pedido.Estado.EN_COCINA).order_by("creado_en")
    comandas_listas = base_qs.filter(estado=Pedido.Estado.LISTO).order_by("creado_en")

    if estado_filtro == "cocina":
        comandas_visibles = comandas_en_cocina
    elif estado_filtro == "listas":
        comandas_visibles = comandas_listas
    else:
        comandas_visibles = base_qs.filter(
            estado__in=[Pedido.Estado.EN_COCINA, Pedido.Estado.LISTO]
        ).order_by("creado_en")

    contexto = {
        "pagina_activa": "comandas",
        "estado_filtro": estado_filtro,
        "comandas_visibles": comandas_visibles,
        "total_en_cocina": comandas_en_cocina.count(),
        "total_listas": comandas_listas.count(),
    }
    return render(request, "cocina/cocina_panel.html", contexto)


@rol_requerido("CHEF")
@require_POST
def cambiar_estado_comanda(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id)
    nuevo_estado = request.POST.get("estado")

    estados_permitidos = {
        Pedido.Estado.EN_COCINA: "En Preparación",
        Pedido.Estado.LISTO: "Listo para Entregar",
    }

    if nuevo_estado not in estados_permitidos:
        messages.error(request, "Estado de comanda no válido.")
        return redirect("cocina_panel")

    pedido.estado = nuevo_estado
    pedido.save()

    messages.success(
        request,
        f"Pedido #{pedido.id} (Mesa {pedido.mesa.codigo}) marcado como {estados_permitidos[nuevo_estado]}.",
    )
    return redirect("cocina_panel")