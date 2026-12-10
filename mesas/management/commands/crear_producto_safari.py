from django.core.management.base import BaseCommand
from mesas.models import Producto


class Command(BaseCommand):
    help = "Crea productos iniciales para pruebas de pedidos en Parque Safari"

    def handle(self, *args, **options):
        items = [
            ("Completo Italiano", Producto.Categoria.SNACK, 3200),
            ("Chorrillana Safari", Producto.Categoria.PLATO, 11900),
            ("Lomo a lo Pobre", Producto.Categoria.PLATO, 12500),
            ("Jugo Natural Piña", Producto.Categoria.BEBIDA, 2800),
            ("Bebida Lata 350cc", Producto.Categoria.BEBIDA, 1800),
            ("Helado Artesanal", Producto.Categoria.POSTRE, 3500),
        ]
        creados = 0
        for nombre, categoria, precio in items:
            _, created = Producto.objects.get_or_create(
                nombre=nombre,
                defaults={"categoria": categoria, "precio": precio, "disponible": True},
            )
            if created:
                creados += 1
        self.stdout.write(
            self.style.SUCCESS(f"Productos creados: {creados} (Total: {Producto.objects.count()})")
        )