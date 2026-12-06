from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver



class Pelicula(models.Model):
    titulo = models.CharField(max_length=150)
    genero = models.CharField(max_length=80)
    duracion = models.PositiveIntegerField()
    clasificacion = models.CharField(max_length=20)

    imagen = models.ImageField(
        upload_to='peliculas/',
        blank=True,
        null=True
    )

    def __str__(self):
        return self.titulo



class Sala(models.Model):
    nombre = models.CharField(max_length=50)
    filas = models.PositiveIntegerField()
    columnas = models.PositiveIntegerField()

    @property
    def capacidad(self):
        return self.filas * self.columnas

    def __str__(self):
        return self.nombre

class Funcion(models.Model):
    pelicula = models.ForeignKey(Pelicula, on_delete=models.CASCADE)
    sala = models.ForeignKey(Sala, on_delete=models.CASCADE)
    fecha = models.DateField()
    hora = models.TimeField()
    precio = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return f"{self.pelicula} - {self.fecha} - {self.hora}"


class Asiento(models.Model):
    sala = models.ForeignKey(Sala, on_delete=models.CASCADE)
    numero = models.CharField(max_length=10)

    class Meta:
        unique_together = ('sala', 'numero')

    def __str__(self):
        return f"{self.sala} - {self.numero}"


class Pago(models.Model):

    METODOS_PAGO = [
        ('tarjeta', 'Tarjeta de crédito o débito'),
    ]

    ESTADOS_PAGO = [
        ('pendiente', 'Pendiente'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
    ]

    metodo = models.CharField(
        max_length=30,
        choices=METODOS_PAGO
    )

    monto = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS_PAGO,
        default='pendiente'
    )

    referencia = models.CharField(
        max_length=40,
        unique=True
    )

    fecha_pago = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Pago {self.referencia}"



class Boleto(models.Model):
    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    funcion = models.ForeignKey(
        Funcion,
        on_delete=models.CASCADE
    )

    asiento = models.ForeignKey(
        Asiento,
        on_delete=models.CASCADE
    )

    nombre_cliente = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    correo_cliente = models.EmailField(
        blank=True,
        default=""
    )

    telefono_cliente = models.CharField(
        max_length=20,
        blank=True,
        default=""
    )

    fecha_compra = models.DateTimeField(auto_now_add=True)

    pago = models.ForeignKey(
    Pago,
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name='boletos'
)

    class Meta:
        unique_together = ('funcion', 'asiento')

    def __str__(self):
        return f"Boleto {self.id}"



class Producto(models.Model):

    CATEGORIAS = [
        ('palomitas', 'Palomitas'),
        ('bebidas', 'Bebidas'),
        ('nachos', 'Nachos'),
        ('dulces', 'Dulces'),
        ('combos', 'Combos'),
        ('otros', 'Otros'),
    ]

    nombre = models.CharField(max_length=100)

    categoria = models.CharField(
        max_length=20,
        choices=CATEGORIAS,
        default='otros'
    )

    descripcion = models.TextField(blank=True)

    precio = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    existencia = models.PositiveIntegerField(default=0)

    imagen = models.ImageField(
        upload_to='dulceria/',
        blank=True,
        null=True
    )

    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class VentaDulceria(models.Model):

    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name='ventas'
    )

    pago = models.ForeignKey(
        Pago,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='ventas_dulceria'
    )

    cantidad = models.PositiveIntegerField()

    precio_unitario = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Venta {self.id} - {self.producto}"



@receiver(post_save, sender=Sala)
def generar_asientos(sender, instance, created, **kwargs):
    if created:
        for fila in range(instance.filas):
            letra = chr(65 + fila)

            for columna in range(1, instance.columnas + 1):
                Asiento.objects.get_or_create(
                    sala=instance,
                    numero=f"{letra}{columna}"
                )




class PerfilCliente(models.Model):

    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='perfil_cliente'
    )

    fecha_nacimiento = models.DateField()

    def __str__(self):
        return f"Perfil de {self.usuario.username}"
