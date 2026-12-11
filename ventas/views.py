from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from datetime import datetime, time
from cuentas.decorators import rol_requerido

from mesas.models import Mesa, Pedido
from .models import Venta


@rol_requerido("CAJERO")
def simular_boleta(request, venta_id=None):
    venta = None
    pedido = None
    detalles = []

    if venta_id is not None:
        venta = get_object_or_404(
            Venta.objects.select_related("pedido__mesa", "cajero").prefetch_related(
                "pedido__detalles__producto"
            ),
            id=venta_id,
        )
        pedido = venta.pedido
        detalles = pedido.detalles.all() if pedido else []

    contexto = {
        "pagina_activa": "ventas_pos",
        "venta": venta,
        "pedido": pedido,
        "detalles": detalles,
    }
    return render(request, "ventas/boleta_80mm.html", contexto)

@rol_requerido("CAJERO")
def ventas_pos(request):
    pedidos_por_cobrar = (
        Pedido.objects.select_related("mesa", "mesero")
        .prefetch_related("detalles__producto")
        .filter(estado__in=[Pedido.Estado.ENTREGADO, Pedido.Estado.LISTO, Pedido.Estado.EN_COCINA])
        .order_by("creado_en")
    )

    hoy = timezone.localdate()
    inicio_dia = timezone.make_aware(datetime.combine(hoy, time.min))
    fin_dia = timezone.make_aware(datetime.combine(hoy, time.max))

    ventas_hoy = Venta.objects.select_related("pedido__mesa", "cajero").filter(
        pagada_en__range=(inicio_dia, fin_dia)
    )

    total_dia = ventas_hoy.aggregate(total=Sum("monto_total"))["total"] or 0
    total_efectivo = (
        ventas_hoy.filter(metodo_pago=Venta.MetodoPago.EFECTIVO).aggregate(total=Sum("monto_total"))["total"]
        or 0
    )
    total_tarjeta = (
        ventas_hoy.filter(metodo_pago=Venta.MetodoPago.TARJETA).aggregate(total=Sum("monto_total"))["total"]
        or 0
    )
    total_transferencia = (
        ventas_hoy.filter(metodo_pago=Venta.MetodoPago.TRANSFERENCIA).aggregate(total=Sum("monto_total"))["total"]
        or 0
    )

    contexto = {
        "pagina_activa": "pos",
        "pedidos_por_cobrar": pedidos_por_cobrar,
        "ventas_recientes": ventas_hoy[:20],
        "metodos_pago": Venta.MetodoPago.choices,
        "total_dia": total_dia,
        "cantidad_ventas_dia": ventas_hoy.count(),
        "total_efectivo": total_efectivo,
        "total_tarjeta": total_tarjeta,
        "total_transferencia": total_transferencia,
        "total_dia": total_dia,
    }
    return render(request, "ventas/ventas_panel.html", contexto)


@rol_requerido("CAJERO")
@require_POST
@transaction.atomic
def cobrar_pedido(request, pedido_id):
    pedido = get_object_or_404(
        Pedido.objects.select_related("mesa").prefetch_related("detalles__producto"),
        id=pedido_id,
    )

    if pedido.estado == Pedido.Estado.PAGADO or hasattr(pedido, "venta"):
        messages.warning(request, f"El Pedido #{pedido.id} ya fue pagado anteriormente.")
        return redirect("ventas_pos")

    metodo_pago = request.POST.get("metodo_pago", Venta.MetodoPago.EFECTIVO)
    if metodo_pago not in dict(Venta.MetodoPago.choices):
        messages.error(request, "Método de pago no válido.")
        return redirect("ventas_pos")

    monto_total = pedido.total
    monto_recibido_raw = request.POST.get("monto_recibido", "").strip()
    liberar_mesa = request.POST.get("liberar_mesa") == "on"

    monto_recibido = None
    vuelto = 0

    if metodo_pago == Venta.MetodoPago.EFECTIVO and monto_recibido_raw:
        try:
            monto_recibido = int(monto_recibido_raw)
        except ValueError:
            messages.error(request, "El monto recibido debe ser un número válido.")
            return redirect("ventas_pos")

        if monto_recibido < monto_total:
            messages.error(
                request,
                f"El efectivo recibido (${monto_recibido}) es menor al total (${monto_total}).",
            )
            return redirect("ventas_pos")

        vuelto = monto_recibido - monto_total
    else:
        monto_recibido = monto_total
        vuelto = 0

    subtotal = int(pedido.total)
    neto = round(subtotal / 1.19)
    iva = subtotal - neto

    incluir_propina = request.POST.get("incluir_propina") == "1"
    propina_custom = request.POST.get("propina_monto", "").strip()
    
    if propina_custom.isdigit():
        propina = int(propina_custom)
    elif incluir_propina:
        propina = round(subtotal * 0.10)
    else:
        propina = 0
    
    monto_total = subtotal + propina

    if metodo_pago == "EFECTIVO":
        raw_recibido = request.POST.get("monto_recibido", "").strip()
        monto_recibido = int(raw_recibido) if raw_recibido.isdigit() else monto_total
        vuelto = max(0, monto_recibido - monto_total)
    else:
        monto_recibido = monto_total
        vuelto = 0

    Venta.objects.create(
        pedido=pedido,
        cajero=request.user,
        metodo_pago=metodo_pago,
        subtotal=subtotal,
        neto=neto,
        iva=iva,
        propina=propina,
        monto_total=monto_total,
        monto_recibido=monto_recibido,
        vuelto=vuelto,
    )

    pedido.estado = Pedido.Estado.PAGADO
    if not pedido.entregado_en:
        pedido.entregado_en = timezone.now()
    pedido.save()

    if liberar_mesa and pedido.mesa:
        pedido.mesa.estado = Mesa.Estado.DISPONIBLE
        pedido.mesa.mesero = None
        pedido.mesa.save()

    msg_vuelto = f" · Vuelto: ${vuelto}" if vuelto > 0 else ""
    messages.success(
        request,
        f"Cobrado Pedido #{pedido.id} (Mesa {pedido.mesa.codigo}) por ${monto_total}{msg_vuelto}.",
    )
    return redirect("ventas_pos")