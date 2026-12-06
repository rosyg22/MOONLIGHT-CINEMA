
import json
import re
from uuid import uuid4

from django.shortcuts import render, get_object_or_404, redirect
from django.db import IntegrityError, transaction
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from .forms import RegistroClienteForm
from django.utils import timezone

from .models import (
    Pelicula,
    Sala,
    Funcion,
    Asiento,
    Boleto,
    Pago,
    Producto,
    VentaDulceria,
    PerfilCliente
)


# =====================================================
# 1. PAGINA PRINCIPAL Y CARTELERA
# =====================================================

def inicio(request):

    peliculas = Pelicula.objects.prefetch_related(
        'funcion_set'
    ).all()

    return render(
        request,
        'core/inicio.html',
        {
            'peliculas': peliculas
        }
    )


# =====================================================
# 2. SELECCION DE ASIENTOS
# =====================================================

def seleccionar_asientos(request, funcion_id):

    funcion = get_object_or_404(
        Funcion,
        id=funcion_id
    )

    asientos = Asiento.objects.filter(
        sala=funcion.sala
    ).order_by('numero')

    asientos_ocupados = set(
        Boleto.objects.filter(
            funcion=funcion
        ).values_list(
            'asiento_id',
            flat=True
        )
    )

    asientos_seleccionados = []
    error = None

    if request.method == 'POST':

        try:
            ids = [
                int(valor)
                for valor in request.POST.get(
                    'asientos', ''
                ).split(',')
                if valor
            ]

        except ValueError:
            ids = []

        # Eliminar identificadores repetidos
        ids = list(dict.fromkeys(ids))

        if not ids:

            error = "Debes seleccionar al menos un asiento."

        else:

            seleccion = Asiento.objects.filter(
                id__in=ids,
                sala=funcion.sala
            )

            if seleccion.count() != len(ids):

                error = "La selección contiene asientos no válidos."

            else:

                ocupados = set(ids) & asientos_ocupados

                if ocupados:

                    error = (
                        "Uno o más asientos ya están ocupados. "
                        "Selecciona otros."
                    )

                else:

                    request.session['compra_funcion_id'] = funcion.id
                    request.session['compra_asientos'] = ids
                    request.session.modified = True

                    return redirect('opciones_compra')

    return render(
        request,
        'core/seleccionar_asientos.html',
        {
            'funcion': funcion,
            'asientos': asientos,
            'asientos_ocupados': asientos_ocupados,
            'asientos_seleccionados': asientos_seleccionados,
            'error': error,
        }
    )


# =====================================================
# 3. OPCIONES PARA CONTINUAR LA COMPRA
# =====================================================

def opciones_compra(request):

    funcion_id = request.session.get('compra_funcion_id')
    ids = request.session.get('compra_asientos', [])

    if not funcion_id or not ids:
        return redirect('inicio')

    funcion = get_object_or_404(
        Funcion,
        id=funcion_id
    )

    asientos = list(
        Asiento.objects.filter(
            id__in=ids,
            sala=funcion.sala
        ).order_by('numero')
    )

    if len(asientos) != len(ids):

        return redirect(
            'seleccionar_asientos',
            funcion_id=funcion.id
        )

    # Verificar disponibilidad
    ocupados = set(
        Boleto.objects.filter(
            funcion=funcion,
            asiento_id__in=ids
        ).values_list(
            'asiento_id',
            flat=True
        )
    )

    if ocupados.intersection(ids):

        return redirect(
            'seleccionar_asientos',
            funcion_id=funcion.id
        )

    total = funcion.precio * len(asientos)

    # Si el cliente ya inició sesión,
    # pasa directamente al pago.

    if request.user.is_authenticated:

        datos_previos = request.session.get(
            'datos_cliente_compra', {}
        )

        request.session['datos_cliente_compra'] = {
            'nombre': (
                request.user.get_full_name().strip()
                or request.user.username
            ),
            'correo': request.user.email or '',
            'telefono': datos_previos.get('telefono', '')
        }

        request.session.modified = True

        return redirect('procesar_pago')

    # Opciones para clientes sin sesión

    if request.method == 'POST':

        tipo = request.POST.get('tipo')

        if tipo == 'iniciar':

            return redirect('iniciar_sesion')

        elif tipo == 'registrar':

            return redirect('registro')

        elif tipo == 'invitado':

            return redirect('compra_invitado')

    return render(
        request,
        'core/opciones_compra.html',
        {
            'funcion': funcion,
            'asientos': asientos,
            'asientos_nombres': [
                asiento.numero for asiento in asientos
            ],
            'total': total,
        }
    )


# =====================================================
# 4. COMPRA COMO INVITADO
# =====================================================

def compra_invitado(request):

    funcion_id = request.session.get('compra_funcion_id')
    ids = request.session.get('compra_asientos', [])

    if not funcion_id or not ids:
        return redirect('inicio')

    funcion = get_object_or_404(
        Funcion,
        id=funcion_id
    )

    asientos = list(
        Asiento.objects.filter(
            id__in=ids,
            sala=funcion.sala
        ).order_by('numero')
    )

    if len(asientos) != len(ids):

        return redirect(
            'seleccionar_asientos',
            funcion_id=funcion.id
        )

    ocupados = set(
        Boleto.objects.filter(
            funcion=funcion,
            asiento__in=asientos
        ).values_list(
            'asiento_id',
            flat=True
        )
    )

    if ocupados:

        return redirect(
            'seleccionar_asientos',
            funcion_id=funcion.id
        )

    error = None

    if request.method == 'POST':

        nombre = request.POST.get(
            'nombre', ''
        ).strip()

        correo = request.POST.get(
            'correo', ''
        ).strip()

        telefono = request.POST.get(
            'telefono', ''
        ).strip()

        if not nombre or not correo or not telefono:

            error = "Todos los campos son obligatorios."

        else:

            try:
                validate_email(correo)

            except ValidationError:
                error = "Ingresa un correo electrónico válido."

        if not error:

            request.session['datos_cliente_compra'] = {
                'nombre': nombre,
                'correo': correo,
                'telefono': telefono,
            }

            request.session.modified = True

            return redirect('procesar_pago')

    total = funcion.precio * len(asientos)

    return render(
        request,
        'core/compra_invitado.html',
        {
            'funcion': funcion,
            'asientos': asientos,
            'total': total,
            'error': error,
        }
    )


# =====================================================
# 5. VALIDACION DE TARJETAS
# =====================================================

def validar_numero_tarjeta(numero):

    digitos = re.sub(r'\D', '', numero or '')

    if not 13 <= len(digitos) <= 19:
        return False

    suma = 0
    alternar = False

    for digito in reversed(digitos):

        valor = int(digito)

        if alternar:

            valor *= 2

            if valor > 9:
                valor -= 9

        suma += valor
        alternar = not alternar

    return suma % 10 == 0


def validar_vencimiento(vencimiento):

    if not re.fullmatch(
        r'(0[1-9]|1[0-2])/\d{2}',
        vencimiento or ''
    ):
        return False

    mes = int(vencimiento[:2])
    anio = 2000 + int(vencimiento[3:])

    hoy = timezone.localdate()

    return (anio, mes) >= (hoy.year, hoy.month)


# =====================================================
# 6. PROCESAMIENTO DE PAGOS DE BOLETOS
# =====================================================

def procesar_pago(request):

    funcion_id = request.session.get('compra_funcion_id')
    ids = request.session.get('compra_asientos', [])

    if not funcion_id or not ids:
        return redirect('inicio')

    funcion = get_object_or_404(
        Funcion,
        id=funcion_id
    )

    asientos = list(
        Asiento.objects.filter(
            id__in=ids,
            sala=funcion.sala
        ).order_by('numero')
    )

    if len(asientos) != len(ids):

        return redirect(
            'seleccionar_asientos',
            funcion_id=funcion.id
        )

    # Recuperar los datos del cliente

    if request.user.is_authenticated:

        datos_previos = request.session.get(
            'datos_cliente_compra', {}
        )

        datos_cliente = {
            'nombre': (
                request.user.get_full_name().strip()
                or request.user.username
            ),
            'correo': request.user.email or '',
            'telefono': datos_previos.get('telefono', '')
        }

        request.session['datos_cliente_compra'] = datos_cliente
        request.session.modified = True

    else:

        datos_cliente = request.session.get(
            'datos_cliente_compra'
        )

        if not datos_cliente:
            return redirect('compra_invitado')

    total = funcion.precio * len(asientos)

    error = None

    if request.method == 'POST':

        titular = request.POST.get(
            'titular', ''
        ).strip()

        numero_tarjeta = request.POST.get(
            'numero_tarjeta', ''
        ).strip()

        vencimiento = request.POST.get(
            'vencimiento',
            request.POST.get('fecha_vencimiento', '')
        ).strip()

        cvv = request.POST.get(
            'cvv', ''
        ).strip()

        # Validar información de tarjeta

        if not titular:

            error = "Ingresa el nombre del titular."

        elif len(titular) > 100:

            error = "El nombre del titular es demasiado largo."

        elif not validar_numero_tarjeta(numero_tarjeta):

            error = "El número de tarjeta no es válido."

        elif not validar_vencimiento(vencimiento):

            error = "Ingresa una fecha válida en formato MM/AA."

        elif not re.fullmatch(r'\d{3}', cvv):

            error = "El CVV debe contener exactamente 3 dígitos."

        # Registrar pago rechazado

        if error:

            Pago.objects.create(
                metodo='tarjeta',
                monto=total,
                estado='rechazado',
                referencia=f"CIN-{uuid4().hex[:12].upper()}"
            )

        else:

            try:

                with transaction.atomic():

                    # Comprobar que los asientos sigan disponibles

                    ocupados = set(
                        Boleto.objects.filter(
                            funcion=funcion,
                            asiento__in=asientos
                        ).values_list(
                            'asiento_id',
                            flat=True
                        )
                    )

                    if ocupados:

                        error = (
                            "Uno o más asientos ya fueron vendidos. "
                            "Selecciona otros lugares."
                        )

                    else:

                        # Registrar pago

                        pago = Pago.objects.create(
                            metodo='tarjeta',
                            monto=total,
                            estado='aprobado',
                            referencia=f"CIN-{uuid4().hex[:12].upper()}"
                        )

                        boletos = []

                        # Generar boletos

                        for asiento in asientos:

                            boleto = Boleto.objects.create(
                                usuario=(
                                    request.user
                                    if request.user.is_authenticated
                                    else None
                                ),
                                funcion=funcion,
                                asiento=asiento,
                                nombre_cliente=datos_cliente['nombre'],
                                correo_cliente=datos_cliente['correo'],
                                telefono_cliente=datos_cliente['telefono'],
                                pago=pago
                            )

                            boletos.append(boleto)

                # Confirmar compra

                if not error:

                    nombre = datos_cliente['nombre']

                    # Limpiar información temporal

                    request.session.pop(
                        'compra_funcion_id', None
                    )

                    request.session.pop(
                        'compra_asientos', None
                    )

                    request.session.pop(
                        'tipo_compra', None
                    )

                    request.session.pop(
                        'datos_cliente_compra', None
                    )

                    return render(
                        request,
                        'core/compra_invitado.html',
                        {
                            'compra_exitosa': True,
                            'funcion': funcion,
                            'boletos': boletos,
                            'total': total,
                            'nombre': nombre,
                            'pago': pago,
                        }
                    )

            except IntegrityError:

                error = (
                    "No fue posible completar la compra. "
                    "Uno o más asientos ya no están disponibles."
                )

    return render(
        request,
        'core/pago.html',
        {
            'funcion': funcion,
            'asientos': asientos,
            'total': total,
            'datos_cliente': datos_cliente,
            'error': error,
        }
    )


# =====================================================
# 7. INICIAR SESION DE CLIENTES
# =====================================================

def iniciar_sesion(request):

    error = None

    if request.user.is_authenticated:

        if request.session.get('compra_funcion_id'):
            return redirect('opciones_compra')

        return redirect('inicio')

    if request.method == 'POST':

        usuario = request.POST.get(
            'usuario', ''
        ).strip()

        contrasena = request.POST.get(
            'contrasena', ''
        )

        if not usuario or not contrasena:

            error = "Completa todos los campos."

        else:

            cliente = authenticate(
                request,
                username=usuario,
                password=contrasena
            )

            if cliente is not None:

                login(request, cliente)

                # Si existe una compra pendiente,
                # continuar con el proceso de compra.

                if (
                    request.session.get('compra_funcion_id')
                    and request.session.get('compra_asientos')
                ):

                    return redirect('opciones_compra')

                return redirect('inicio')

            else:

                error = "Usuario o contraseña incorrectos."

    return render(
        request,
        'core/iniciar_sesion.html',
        {
            'error': error
        }
    )


# =====================================================
# 8. REGISTRO DE CLIENTES
# =====================================================


def registro(request):

    if request.user.is_authenticated:

        if request.session.get('compra_funcion_id'):
            return redirect('opciones_compra')

        return redirect('inicio')

    formulario = RegistroClienteForm()

    if request.method == 'POST':

        formulario = RegistroClienteForm(request.POST)

        if formulario.is_valid():

            funcion_id = request.session.get(
                'compra_funcion_id'
            )

            asientos = request.session.get(
                'compra_asientos', []
            )

            # Crear usuario y perfil
            with transaction.atomic():

                cliente = formulario.save()

                PerfilCliente.objects.create(
                    usuario=cliente,
                    fecha_nacimiento=formulario.cleaned_data[
                        'fecha_nacimiento'
                    ]
                )

            # Iniciar sesión automáticamente
            login(request, cliente)

            # Conservar información de compra
            if funcion_id and asientos:

                request.session['datos_cliente_compra'] = {
                    'nombre': cliente.get_full_name().strip(),
                    'correo': cliente.email or '',
                    'telefono': ''
                }

                request.session.modified = True

                return redirect('opciones_compra')

            return redirect('inicio')

    return render(
        request,
        'core/registro.html',
        {
            'formulario': formulario
        }
    )


# =====================================================
# 9. CERRAR SESION
# =====================================================

def cerrar_sesion(request):

    logout(request)

    return redirect('inicio')


# =====================================================
# 10. HISTORIAL DE BOLETOS DEL CLIENTE
# =====================================================

@login_required(login_url='iniciar_sesion')
def mis_boletos(request):

    boletos = Boleto.objects.filter(
        usuario=request.user
    ).select_related(
        'funcion__pelicula',
        'funcion__sala',
        'asiento',
        'pago'
    ).order_by('-fecha_compra')

    return render(
        request,
        'core/mis_boletos.html',
        {
            'boletos': boletos
        }
    )


# =====================================================
# 11. DULCERIA MOONLIGHT CINEMA
# =====================================================

def dulceria(request):

    productos = Producto.objects.filter(
        activo=True
    ).order_by(
        'categoria',
        'nombre'
    )

    return render(
        request,
        'core/dulceria.html',
        {
            'productos': productos
        }
    )


# =====================================================
# 12. INICIAR COMPRA DE DULCERIA
# =====================================================

def iniciar_compra_dulceria(request):

    if request.method != 'POST':
        return redirect('dulceria')

    try:

        carrito = json.loads(
            request.POST.get('carrito', '{}')
        )

    except (json.JSONDecodeError, TypeError):

        return redirect('dulceria')

    if not isinstance(carrito, dict) or not carrito:
        return redirect('dulceria')

    carrito_validado = []

    for producto_id, datos in carrito.items():

        try:

            producto_id = int(producto_id)
            cantidad = int(datos.get('cantidad', 0))

        except (ValueError, TypeError, AttributeError):

            return redirect('dulceria')

        if cantidad <= 0:
            return redirect('dulceria')

        producto = Producto.objects.filter(
            id=producto_id,
            activo=True
        ).first()

        if not producto or cantidad > producto.existencia:
            return redirect('dulceria')

        carrito_validado.append({
            'producto_id': producto_id,
            'cantidad': cantidad
        })

    request.session['dulceria_carrito'] = carrito_validado
    request.session.modified = True

    return redirect('datos_compra_dulceria')


# =====================================================
# 13. OBTENER DETALLE DEL CARRITO
# =====================================================

def obtener_detalle_dulceria(request):

    carrito = request.session.get(
        'dulceria_carrito', []
    )

    if not isinstance(carrito, list) or not carrito:
        return [], 0

    ids = [
        item['producto_id']
        for item in carrito
    ]

    productos = Producto.objects.filter(
        id__in=ids,
        activo=True
    )

    productos_dict = {
        producto.id: producto
        for producto in productos
    }

    lineas = []
    total = 0

    for item in carrito:

        producto = productos_dict.get(
            item['producto_id']
        )

        if not producto:
            continue

        cantidad = item['cantidad']
        subtotal = producto.precio * cantidad

        lineas.append({
            'producto': producto,
            'cantidad': cantidad,
            'subtotal': subtotal
        })

        total += subtotal

    return lineas, total


# =====================================================
# 14. DATOS DEL CLIENTE DE DULCERIA
# =====================================================

def datos_compra_dulceria(request):

    lineas, total = obtener_detalle_dulceria(request)

    if not lineas:
        return redirect('dulceria')

    error = None

    if request.method == 'POST':

        nombre = request.POST.get(
            'nombre', ''
        ).strip()

        correo = request.POST.get(
            'correo', ''
        ).strip()

        telefono = request.POST.get(
            'telefono', ''
        ).strip()

        if not nombre or not correo or not telefono:

            error = "Completa todos los campos."

        else:

            try:

                validate_email(correo)

            except ValidationError:

                error = "Ingresa un correo electrónico válido."

        if not error:

            request.session['dulceria_cliente'] = {
                'nombre': nombre,
                'correo': correo,
                'telefono': telefono
            }

            request.session.modified = True

            return redirect('pago_dulceria')

    return render(
        request,
        'core/dulceria_datos.html',
        {
            'lineas': lineas,
            'total': total,
            'error': error
        }
    )


# =====================================================
# 15. PAGO DE DULCERIA
# =====================================================

def pago_dulceria(request):

    lineas, total = obtener_detalle_dulceria(request)

    datos_cliente = request.session.get(
        'dulceria_cliente'
    )

    if not lineas or not datos_cliente:
        return redirect('dulceria')

    error = None

    if request.method == 'POST':

        titular = request.POST.get(
            'titular', ''
        ).strip()

        numero_tarjeta = request.POST.get(
            'numero_tarjeta', ''
        ).strip()

        vencimiento = request.POST.get(
            'fecha_vencimiento',
            request.POST.get('vencimiento', '')
        ).strip()

        cvv = request.POST.get(
            'cvv', ''
        ).strip()

        # Validar datos de tarjeta

        if not titular:

            error = "Ingresa el nombre del titular."

        elif len(titular) > 100:

            error = "El nombre del titular es demasiado largo."

        elif not validar_numero_tarjeta(numero_tarjeta):

            error = "El número de tarjeta no es válido."

        elif not validar_vencimiento(vencimiento):

            error = "Ingresa una fecha válida en formato MM/AA."

        elif not re.fullmatch(r'\d{3}', cvv):

            error = "El CVV debe contener exactamente 3 dígitos."

        # Procesar pago

        if not error:

            try:

                with transaction.atomic():

                    carrito = request.session.get(
                        'dulceria_carrito', []
                    )

                    ids = [
                        item['producto_id']
                        for item in carrito
                    ]

                    productos = list(
                        Producto.objects.select_for_update().filter(
                            id__in=ids,
                            activo=True
                        )
                    )

                    productos_dict = {
                        producto.id: producto
                        for producto in productos
                    }

                    if len(productos) != len(ids):

                        raise ValueError(
                            "Uno o más productos ya no están disponibles."
                        )

                    total_actual = 0

                    # Verificar existencias

                    for item in carrito:

                        producto = productos_dict[
                            item['producto_id']
                        ]

                        cantidad = item['cantidad']

                        if cantidad > producto.existencia:

                            raise ValueError(
                                f"No hay suficiente existencia de "
                                f"{producto.nombre}."
                            )

                        total_actual += producto.precio * cantidad

                    # Crear registro de pago

                    pago = Pago.objects.create(
                        metodo='tarjeta',
                        monto=total_actual,
                        estado='aprobado',
                        referencia=(
                            f'DUL-{uuid4().hex[:12].upper()}'
                        )
                    )

                    ventas_confirmadas = []

                    # Registrar ventas y descontar inventario

                    for item in carrito:

                        producto = productos_dict[
                            item['producto_id']
                        ]

                        cantidad = item['cantidad']

                        subtotal = producto.precio * cantidad

                        VentaDulceria.objects.create(
                            producto=producto,
                            pago=pago,
                            cantidad=cantidad,
                            precio_unitario=producto.precio,
                            total=subtotal
                        )

                        producto.existencia -= cantidad

                        producto.save(
                            update_fields=['existencia']
                        )

                        ventas_confirmadas.append({
                            'nombre': producto.nombre,
                            'cantidad': cantidad,
                            'subtotal': subtotal
                        })

                # Limpiar carrito y datos del cliente
                # después de confirmar la compra.

                request.session.pop(
                    'dulceria_carrito', None
                )

                request.session.pop(
                    'dulceria_cliente', None
                )

                request.session.modified = True

                return render(
                    request,
                    'core/dulceria_confirmacion.html',
                    {
                        'ventas': ventas_confirmadas,
                        'total': total_actual,
                        'pago': pago,
                        'cliente': datos_cliente
                    }
                )

            except ValueError as e:

                error = str(e)

            except IntegrityError:

                error = (
                    "No fue posible registrar la compra. "
                    "Intenta nuevamente."
                )

    return render(
        request,
        'core/dulceria_pago.html',
        {
            'lineas': lineas,
            'total': total,
            'cliente': datos_cliente,
            'error': error
        }
    )
