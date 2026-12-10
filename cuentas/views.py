from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render


def login_view(request):
    if request.user.is_authenticated:
        return redirect("redirect_por_rol")

    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        contrasena = request.POST.get("contraseña", "")

        usuario = authenticate(request, username=nombre, password=contrasena)
        if usuario is not None:
            login(request, usuario)
            return redirect("redirect_por_rol")

        return render(
            request,
            "cuentas/login.html",
            {"r": "Usuario o contraseña incorrectos.", "nombre_previo": nombre},
        )

    return render(request, "cuentas/login.html")


@login_required
def redirect_por_rol(request):
    rol = request.user.rol

    if rol in ("ADMINISTRADOR", "ADMIN") or request.user.is_superuser:
        return redirect("admin_panel")
    if rol == "CAJERO":
        return redirect("ventas_pos")
    if rol == "MESERO":
        return redirect("mesero_panel")
    if rol == "CHEF":
        return redirect("cocina_panel")

    return redirect("login")


def logout_view(request):
    logout(request)
    return redirect("login")