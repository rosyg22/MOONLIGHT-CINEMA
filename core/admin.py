
from django.contrib import admin

from .models import (
    Pelicula,
    Sala,
    Funcion,
    Asiento,
    Pago,
    Boleto,
    Producto,
    VentaDulceria,
)


admin.site.register(Pelicula)
admin.site.register(Sala)
admin.site.register(Funcion)
admin.site.register(Asiento)
admin.site.register(Pago)
admin.site.register(Boleto)
admin.site.register(Producto)
admin.site.register(VentaDulceria)

