
from django.urls import path
from . import views

urlpatterns = [

    # Página principal
    path(
        '',
        views.inicio,
        name='inicio'
    ),

    # Selección de asientos
    path(
        'funcion/<int:funcion_id>/asientos/',
        views.seleccionar_asientos,
        name='seleccionar_asientos'
    ),

    # Opciones de compra
    path(
        'compra/opciones/',
        views.opciones_compra,
        name='opciones_compra'
    ),

    # Compra como invitado
    path(
        'compra/invitado/',
        views.compra_invitado,
        name='compra_invitado'
    ),

    # Procesamiento de pago
    path(
        'compra/pago/',
        views.procesar_pago,
        name='procesar_pago'
    ),

    # Autenticación de clientes
    path(
        'iniciar-sesion/',
        views.iniciar_sesion,
        name='iniciar_sesion'
    ),

    path(
        'registro/',
        views.registro,
        name='registro'
    ),

    path(
        'cerrar-sesion/',
        views.cerrar_sesion,
        name='cerrar_sesion'
    ),


    # Historial de compras
    path(
        'mis-boletos/',
        views.mis_boletos,
        name='mis_boletos'
    ),


        # Dulcería MOONLIGHT CINEMA
    path(
        'dulceria/',
        views.dulceria,
        name='dulceria'
    ),

    # Compra de dulcería

    path(
        'dulceria/compra/',
        views.iniciar_compra_dulceria,
        name='iniciar_compra_dulceria'
    ),

    path(
        'dulceria/datos/',
        views.datos_compra_dulceria,
        name='datos_compra_dulceria'
    ),

    path(
        'dulceria/pago/',
        views.pago_dulceria,
        name='pago_dulceria'
    ),


]
