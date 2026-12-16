from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def rol_requerido(*roles_permitidos, permitir_admin=True):
    """
    Restringe el acceso a una vista según el rol del usuario.
    Por defecto, el rol ADMIN (o superuser) tiene acceso transversal,
    pero puedes poner permitir_admin=False si quieres bloqueo estricto.
    """
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            rol_usuario = getattr(user, "rol", None)

            if user.is_superuser:
                return view_func(request, *args, **kwargs)

            if permitir_admin and rol_usuario == "ADMINISTRADOR":
                return view_func(request, *args, **kwargs)


            if rol_usuario in roles_permitidos:
                return view_func(request, *args, **kwargs)

            messages.error(
                request,
                f"Acceso denegado: tu rol ({user.get_rol_display()}) no tiene permiso para entrar a esa sección.",
            )
            return redirect("redirect_por_rol")

        return _wrapped_view
    return decorator