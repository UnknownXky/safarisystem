from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    # Definición de Roles del Parque Safari
    class Rol(models.TextChoices):
        ADMINISTRADOR = "ADMINISTRADOR", "Administrador"
        CAJERO = "CAJERO", "Cajero"
        MESERO = "MESERO", "Mesero"
        CHEF = "CHEF", "Chef / Cocinero"

    rut = models.CharField(max_length=12, unique=True, verbose_name="RUT")
    rol = models.CharField(
        max_length=20,
        choices=Rol.choices,
        default=Rol.MESERO,
        verbose_name="Rol en el Sistema",
    )

    def __str__(self):
        return f"{self.username} - {self.get_rol_display()} ({self.rut})"
