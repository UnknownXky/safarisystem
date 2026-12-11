from django.conf import settings
from django.db import models
from django.utils import timezone

from mesas.models import Pedido


class Venta(models.Model):

    subtotal = models.PositiveIntegerField(default=0)
    neto = models.PositiveIntegerField(default=0)
    iva = models.PositiveIntegerField(default=0)
    propina = models.PositiveIntegerField(default=0)
    monto_total = models.PositiveIntegerField(default=0)
    monto_recibido = models.PositiveIntegerField(default=0)
    vuelto = models.PositiveIntegerField(default=0)

    class MetodoPago(models.TextChoices):
        EFECTIVO = "EFECTIVO", "Efectivo"
        TARJETA = "TARJETA", "Tarjeta (Débito / Crédito)"
        TRANSFERENCIA = "TRANSFERENCIA", "Transferencia"

    pedido = models.OneToOneField(
        Pedido,
        on_delete=models.PROTECT,
        related_name="venta",
    )
    cajero = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="ventas_registradas",
    )
    metodo_pago = models.CharField(
        max_length=20,
        choices=MetodoPago.choices,
        default=MetodoPago.EFECTIVO,
    )
    monto_total = models.PositiveIntegerField()
    monto_recibido = models.PositiveIntegerField(null=True, blank=True)
    vuelto = models.PositiveIntegerField(default=0)
    pagada_en = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-pagada_en"]
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"

    def __str__(self):
        return f"Venta #{self.id} - Pedido #{self.pedido.id} (${self.monto_total})"