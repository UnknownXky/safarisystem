from django.conf import settings
from django.db import models
from django.utils import timezone


class Mesa(models.Model):
    class Estado(models.TextChoices):
        DISPONIBLE = "DISPONIBLE", "Disponible"
        OCUPADA = "OCUPADA", "Ocupada"
        RESERVADA = "RESERVADA", "Reservada"
        EN_ATENCION = "EN_ATENCION", "En Atención"

    codigo = models.CharField(max_length=5, unique=True)
    fila = models.CharField(max_length=1)
    numero = models.PositiveSmallIntegerField()
    capacidad = models.PositiveSmallIntegerField(default=4)
    estado = models.CharField(
        max_length=15,
        choices=Estado.choices,
        default=Estado.DISPONIBLE,
    )
    mesero = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mesas_asignadas",
    )
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["fila", "numero"]
        verbose_name = "Mesa"
        verbose_name_plural = "Mesas"

    def __str__(self):
        return f"Mesa {self.codigo} ({self.get_estado_display()})"


class Producto(models.Model):
    class Categoria(models.TextChoices):
        PLATO = "PLATO", "Plato / Fondo"
        BEBIDA = "BEBIDA", "Bebida / Jugo"
        POSTRE = "POSTRE", "Postre"
        SNACK = "SNACK", "Snack / Entrada"

    nombre = models.CharField(max_length=120)
    categoria = models.CharField(
        max_length=15,
        choices=Categoria.choices,
        default=Categoria.PLATO,
    )
    precio = models.PositiveIntegerField()
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ["categoria", "nombre"]

    def __str__(self):
        return f"{self.nombre} (${self.precio})"


class Pedido(models.Model):
    class Estado(models.TextChoices):
        EN_COCINA = "EN_COCINA", "En Preparación"
        LISTO = "LISTO", "Listo para Entregar"
        ENTREGADO = "ENTREGADO", "Entregado"
        PAGADO = "PAGADO", "Pagado"

    mesa = models.ForeignKey(
        Mesa,
        on_delete=models.CASCADE,
        related_name="pedidos",
    )
    mesero = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="pedidos_tomados",
    )
    estado = models.CharField(
        max_length=15,
        choices=Estado.choices,
        default=Estado.EN_COCINA,
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    entregado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"Pedido #{self.id} - Mesa {self.mesa.codigo} ({self.get_estado_display()})"

    @property
    def total(self):
        return sum(item.subtotal for item in self.detalles.all())

    @property
    def minutos_transcurridos(self):
        fin = self.entregado_en or timezone.now()
        delta = fin - self.creado_en
        return max(0, int(delta.total_seconds() // 60))


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
    )
    cantidad = models.PositiveSmallIntegerField(default=1)
    observacion = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre}"

    @property
    def subtotal(self):
        return self.cantidad * self.producto.precio