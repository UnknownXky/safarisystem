from datetime import datetime, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from cuentas.decorators import rol_requerido

from mesas.models import Mesa, Pedido, Producto
from ventas.models import Venta


@rol_requerido("ADMIN", permitir_admin=True)
def admin_panel(request):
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

    mesas = Mesa.objects.all()
    mesas_ocupadas = mesas.exclude(estado=Mesa.Estado.DISPONIBLE).count()
    pedidos_activos = Pedido.objects.filter(
        estado__in=[Pedido.Estado.EN_COCINA, Pedido.Estado.LISTO, Pedido.Estado.ENTREGADO]
    ).count()
    productos_activos = Producto.objects.filter(disponible=True).count()

    contexto = {
        "pagina_activa": "admin_dashboard",
        "total_dia": total_dia,
        "cantidad_ventas_dia": ventas_hoy.count(),
        "total_efectivo": total_efectivo,
        "total_tarjeta": total_tarjeta,
        "total_transferencia": total_transferencia,
        "total_mesas": mesas.count(),
        "mesas_ocupadas": mesas_ocupadas,
        "pedidos_activos": pedidos_activos,
        "productos_activos": productos_activos,
        "ventas_recientes": ventas_hoy[:10],
    }
    return render(request, "administracion/admin_panel.html", contexto)


@rol_requerido("ADMIN", permitir_admin=True)
def gestion_productos(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        categoria = request.POST.get("categoria", Producto.Categoria.PLATO)
        precio_raw = request.POST.get("precio", "").strip()
        disponible = request.POST.get("disponible") == "on"

        if not nombre:
            messages.error(request, "Debes ingresar un nombre para el producto.")
            return redirect("gestion_productos")

        try:
            precio = int(precio_raw)
            if precio <= 0:
                raise ValueError
        except ValueError:
            messages.error(request, "Ingresa un precio válido mayor a 0.")
            return redirect("gestion_productos")

        if categoria not in dict(Producto.Categoria.choices):
            categoria = Producto.Categoria.PLATO

        Producto.objects.create(
            nombre=nombre,
            categoria=categoria,
            precio=precio,
            disponible=disponible,
        )
        messages.success(request, f"Producto '{nombre}' agregado a la carta.")
        return redirect("gestion_productos")

    productos = Producto.objects.all()
    contexto = {
        "pagina_activa": "productos",
        "productos": productos,
        "categorias": Producto.Categoria.choices,
    }
    return render(request, "administracion/gestion_productos.html", contexto)


@rol_requerido("ADMIN", permitir_admin=True)
@require_POST
def toggle_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    producto.disponible = not producto.disponible
    producto.save()
    estado_txt = "disponible" if producto.disponible else "no disponible"
    messages.info(request, f"'{producto.nombre}' marcado como {estado_txt}.")
    return redirect("gestion_productos")