from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from cuentas.decorators import rol_requerido

from .models import DetallePedido, Mesa, Pedido, Producto


@rol_requerido("MESERO")
def mesero_panel(request):
    mesas = Mesa.objects.select_related("mesero").all()
    filas = ["A", "B", "C", "D", "E", "F", "G", "H"]

    mesas_por_fila = [
        {"letra": fila, "mesas": [m for m in mesas if m.fila == fila]}
        for fila in filas
    ]

    contexto = {
        "pagina_activa": "mapa",
        "mesas_por_fila": mesas_por_fila,
        "total_disponibles": mesas.filter(estado=Mesa.Estado.DISPONIBLE).count(),
        "total_ocupadas": mesas.filter(estado=Mesa.Estado.OCUPADA).count(),
        "total_reservadas": mesas.filter(estado=Mesa.Estado.RESERVADA).count(),
        "total_atencion": mesas.filter(estado=Mesa.Estado.EN_ATENCION).count(),
        "estados_disponibles": Mesa.Estado.choices,
    }
    return render(request, "mesas/mesero_panel.html", contexto)


@rol_requerido("MESERO")
@require_POST
def cambiar_estado_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)
    nuevo_estado = request.POST.get("estado")

    estados_validos = dict(Mesa.Estado.choices)
    if nuevo_estado not in estados_validos:
        messages.error(request, "Estado de mesa no válido.")
        return redirect("mesero_panel")

    mesa.estado = nuevo_estado
    mesa.mesero = None if nuevo_estado == Mesa.Estado.DISPONIBLE else request.user
    mesa.save()

    messages.success(request, f"Mesa {mesa.codigo} actualizada a {estados_validos[nuevo_estado]}.")
    return redirect("mesero_panel")


@rol_requerido("MESERO")
def tomar_pedido(request):
    mesas = Mesa.objects.all()
    productos = Producto.objects.filter(disponible=True)
    mesa_preseleccionada = request.GET.get("mesa", "")

    if request.method == "POST":
        mesa_id = request.POST.get("mesa_id")
        producto_id = request.POST.get("producto_id")
        cantidad = int(request.POST.get("cantidad", 1) or 1)
        observacion = request.POST.get("observacion", "").strip()

        mesa = get_object_or_404(Mesa, id=mesa_id)
        producto = get_object_or_404(Producto, id=producto_id)

        if cantidad < 1:
            messages.error(request, "La cantidad debe ser al menos 1.")
            return redirect("tomar_pedido")

        # Reutiliza un pedido activo de la mesa si existe, o crea uno nuevo
        pedido = (
            Pedido.objects.filter(
                mesa=mesa,
                estado__in=[Pedido.Estado.EN_COCINA, Pedido.Estado.LISTO],
            )
            .order_by("-creado_en")
            .first()
        )
        if not pedido:
            pedido = Pedido.objects.create(
                mesa=mesa,
                mesero=request.user,
                estado=Pedido.Estado.EN_COCINA,
            )
        else:
            pedido.estado = Pedido.Estado.EN_COCINA
            pedido.save()

        DetallePedido.objects.create(
            pedido=pedido,
            producto=producto,
            cantidad=cantidad,
            observacion=observacion,
        )

        # Conecta con el mapa de mesas: si estaba disponible, pasa a ocupada
        if mesa.estado == Mesa.Estado.DISPONIBLE:
            mesa.estado = Mesa.Estado.OCUPADA
        mesa.mesero = request.user
        mesa.save()

        messages.success(
            request,
            f"Agregado {cantidad}x {producto.nombre} a Mesa {mesa.codigo} (Pedido #{pedido.id}).",
        )
        return redirect(f"/mesas/tomar-pedido/?mesa={mesa.id}")

    pedidos_activos = (
        Pedido.objects.select_related("mesa", "mesero")
        .prefetch_related("detalles__producto")
        .filter(estado__in=[Pedido.Estado.EN_COCINA, Pedido.Estado.LISTO])
    )

    contexto = {
        "pagina_activa": "tomar_pedido",
        "mesas": mesas,
        "productos": productos,
        "mesa_preseleccionada": str(mesa_preseleccionada),
        "pedidos_activos": pedidos_activos,
    }
    return render(request, "mesas/tomar_pedido.html", contexto)


@rol_requerido("MESERO")
def entregas_tiempos(request):
    pedidos_pendientes = (
        Pedido.objects.select_related("mesa", "mesero")
        .prefetch_related("detalles__producto")
        .filter(estado__in=[Pedido.Estado.EN_COCINA, Pedido.Estado.LISTO])
        .order_by("creado_en")
    )
    pedidos_entregados = (
        Pedido.objects.select_related("mesa", "mesero")
        .prefetch_related("detalles__producto")
        .filter(estado=Pedido.Estado.ENTREGADO)
        .order_by("-entregado_en")[:15]
    )

    contexto = {
        "pagina_activa": "entregas",
        "pedidos_pendientes": pedidos_pendientes,
        "pedidos_entregados": pedidos_entregados,
    }
    return render(request, "mesas/entregas_tiempos.html", contexto)


@rol_requerido("MESERO")
@require_POST
def marcar_entregado(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id)
    liberar_mesa = request.POST.get("liberar_mesa") == "on"

    pedido.estado = Pedido.Estado.ENTREGADO
    pedido.entregado_en = timezone.now()
    pedido.save()

    if liberar_mesa and pedido.mesa:
        pedido.mesa.estado = Mesa.Estado.DISPONIBLE
        pedido.mesa.mesero = None
        pedido.mesa.save()

    messages.success(request, f"Pedido #{pedido.id} de Mesa {pedido.mesa.codigo} marcado como Entregado.")
    return redirect("entregas_tiempos")