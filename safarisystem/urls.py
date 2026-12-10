from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("cuentas.urls")),
    path("administracion/", include("administracion.urls")),
    path("ventas/", include("ventas.urls")),
    path("mesas/", include("mesas.urls")),
    path("cocina/", include("cocina.urls")),
    path("ventas/", include("ventas.urls")),
]