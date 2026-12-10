from django.core.management.base import BaseCommand
from mesas.models import Mesa


class Command(BaseCommand):
    help = "Crea las mesas del sector A1 a H7 para Parque Safari"

    def handle(self, *args, **options):
        filas = ["A", "B", "C", "D", "E", "F", "G", "H"]
        creadas = 0

        for fila in filas:
            for numero in range(1, 8):
                codigo = f"{fila}{numero}"
                capacidad = 6 if fila in ("G", "H") else 4
                _, created = Mesa.objects.get_or_create(
                    codigo=codigo,
                    defaults={
                        "fila": fila,
                        "numero": numero,
                        "capacidad": capacidad,
                        "estado": Mesa.Estado.DISPONIBLE,
                    },
                )
                if created:
                    creadas += 1

        self.stdout.write(
            self.style.SUCCESS(f"Listo. Mesas creadas: {creadas} (Total: {Mesa.objects.count()})")
        )