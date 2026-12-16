from datetime import datetime, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from cuentas.decorators import rol_requerido
from cuentas.models import Usuario
from mesas.models import Mesa, Pedido, Producto
from ventas.models import Venta
from django.db.models.deletion import ProtectedError
from .forms import MesaForm, UsuarioCrearForm, UsuarioEditarForm


def _asignar_numero_mesa(mesa):
    digitos = "".join(ch for ch in (mesa.codigo or "") if ch.isdigit())
    if digitos:
        mesa.numero = int(digitos)
        return

    if not mesa.numero:
        ultimo = (
            Mesa.objects.filter(fila=mesa.fila)
            .exclude(pk=mesa.pk)
            .order_by("-numero")
            .values_list("numero", flat=True)
            .first()
        )
        mesa.numero = (ultimo or 0) + 1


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


@rol_requerido("ADMINISTRADOR")
def gestion_usuarios(request):
    usuarios = Usuario.objects.all().order_by("rol", "username")
    form_crear = UsuarioCrearForm()

    if request.method == "POST":
        form_crear = UsuarioCrearForm(request.POST)
        if form_crear.is_valid():
            usuario = form_crear.save()
            messages.success(request, f"Usuario '{usuario.username}' creado correctamente.")
            return redirect("gestion_usuarios")
        messages.error(request, "Revisa los datos del formulario para crear el usuario.")

    return render(
        request,
        "administracion/usuarios.html",
        {
            "usuarios": usuarios,
            "form_crear": form_crear,
            "pagina_activa": "usuarios",
        },
    )


@rol_requerido("ADMINISTRADOR")
def editar_usuario(request, usuario_id):
    usuario_objetivo = get_object_or_404(Usuario, id=usuario_id)
    es_propia_cuenta = usuario_objetivo.id == request.user.id

    if request.method == "POST":
        form = UsuarioEditarForm(
            request.POST,
            instance=usuario_objetivo,
            es_propia_cuenta=es_propia_cuenta,
        )
        if form.is_valid():
            nuevo_rol = form.cleaned_data["rol"]
            nuevo_activo = form.cleaned_data["is_active"]

            # 1. Evitar que el usuario actual se quite ADMINISTRADOR o se desactive a sí mismo
            if es_propia_cuenta:
                if nuevo_rol != Usuario.Rol.ADMINISTRADOR or not nuevo_activo:
                    messages.warning(
                        request,
                        "Por seguridad, no puedes cambiar tu propio rol ni desactivar tu cuenta activa.",
                    )
                    return render(
                        request,
                        "administracion/editar_usuario.html",
                        {
                            "usuario": usuario_objetivo,
                            "form": form,
                            "es_propia_cuenta": es_propia_cuenta,
                            "pagina_activa": "usuarios",
                        },
                    )

            # 2. Evitar dejar el sistema sin ningún ADMINISTRADOR activo
            era_admin_activo = (
                usuario_objetivo.is_active
                and (usuario_objetivo.rol == Usuario.Rol.ADMINISTRADOR or usuario_objetivo.is_superuser)
            )
            seguira_admin_activo = nuevo_activo and (
                nuevo_rol == Usuario.Rol.ADMINISTRADOR or usuario_objetivo.is_superuser
            )

            if era_admin_activo and not seguira_admin_activo:
                otros_admins_activos = (
                    Usuario.objects.filter(is_active=True)
                    .filter(Q(rol=Usuario.Rol.ADMINISTRADOR) | Q(is_superuser=True))
                    .exclude(id=usuario_objetivo.id)
                    .exists()
                )
                if not otros_admins_activos:
                    messages.error(
                        request,
                        "Debe existir al menos un Administrador activo en el sistema.",
                    )
                    return render(
                        request,
                        "administracion/editar_usuario.html",
                        {
                            "usuario": usuario_objetivo,
                            "form": form,
                            "es_propia_cuenta": es_propia_cuenta,
                            "pagina_activa": "usuarios",
                        },
                    )

            usuario_guardado = form.save()
            messages.success(
                request,
                f"Usuario '{usuario_guardado.username}' actualizado correctamente.",
            )
            return redirect("gestion_usuarios")

        messages.error(request, "Revisa los datos del formulario antes de guardar.")
    else:
        form = UsuarioEditarForm(
            instance=usuario_objetivo,
            es_propia_cuenta=es_propia_cuenta,
        )

    return render(
        request,
        "administracion/editar_usuario.html",
        {
            "usuario": usuario_objetivo,
            "form": form,
            "es_propia_cuenta": es_propia_cuenta,
            "pagina_activa": "usuarios",
        },
    )

@rol_requerido("ADMINISTRADOR")
@require_POST
def eliminar_usuario(request, usuario_id):
    usuario_objetivo = get_object_or_404(Usuario, id=usuario_id)

    if usuario_objetivo.id == request.user.id:
        messages.warning(request, "No puedes eliminar tu propia cuenta activa.")
        return redirect("gestion_usuarios")

    if usuario_objetivo.rol == Usuario.Rol.ADMINISTRADOR or usuario_objetivo.is_superuser:
        messages.warning(
            request,
            "No se puede eliminar a un usuario con rol Administrador. Desactívalo desde Editar si es necesario.",
        )
        return redirect("gestion_usuarios")

    nombre_usuario = usuario_objetivo.username
    try:
        usuario_objetivo.delete()
        messages.success(request, f"Usuario '{nombre_usuario}' eliminado correctamente.")
    except ProtectedError:
        messages.error(
            request,
            f"No se puede eliminar a '{nombre_usuario}' porque tiene registros asociados. Desactívalo en su lugar.",
        )

    return redirect("gestion_usuarios")



@rol_requerido("ADMINISTRADOR")
def gestion_mesas(request):
    if request.method == "POST":
        form_crear = MesaForm(request.POST)
        if form_crear.is_valid():
            mesa_creada = form_crear.save(commit=False)
            _asignar_numero_mesa(mesa_creada)
            mesa_creada.save()
            form_crear.save_m2m()
            messages.success(request, f"Mesa '{mesa_creada.codigo}' creada correctamente.")
            return redirect("gestion_mesas")
        messages.error(request, "Revisa los datos de la mesa antes de guardar.")
    else:
        form_crear = MesaForm()

    mesas = Mesa.objects.select_related("mesero").all()
    return render(
        request,
        "administracion/mesas.html",
        {
            "mesas": mesas,
            "form_crear": form_crear,
            "pagina_activa": "mesas",
        },
    )


@rol_requerido("ADMINISTRADOR")
def editar_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)

    if request.method == "POST":
        form = MesaForm(request.POST, instance=mesa)
        if form.is_valid():
            mesa_guardada = form.save(commit=False)
            _asignar_numero_mesa(mesa_guardada)
            mesa_guardada.save()
            form.save_m2m()
            messages.success(request, f"Mesa '{mesa_guardada.codigo}' actualizada correctamente.")
            return redirect("gestion_mesas")
        messages.error(request, "Revisa los cambios ingresados.")
    else:
        form = MesaForm(instance=mesa)

    return render(
        request,
        "administracion/editar_mesa.html",
        {
            "mesa": mesa,
            "form": form,
            "pagina_activa": "mesas",
        },
    )


@rol_requerido("ADMINISTRADOR")
@require_POST
def eliminar_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)
    codigo_mesa = mesa.codigo
    mesa.delete()
    messages.success(request, f"Mesa '{codigo_mesa}' eliminada correctamente.")
    return redirect("gestion_mesas")


@rol_requerido("ADMIN", permitir_admin=True)
@require_POST
def toggle_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    producto.disponible = not producto.disponible
    producto.save()
    estado_txt = "disponible" if producto.disponible else "no disponible"
    messages.info(request, f"'{producto.nombre}' marcado como {estado_txt}.")
    return redirect("gestion_productos")
