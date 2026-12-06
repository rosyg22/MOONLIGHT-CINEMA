
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.safestring import mark_safe


class RegistroClienteForm(UserCreationForm):

    first_name = forms.CharField(
        label="Nombre(s)",
        max_length=150,
        required=True
    )

    last_name = forms.CharField(
        label="Apellidos",
        max_length=150,
        required=True
    )

    email = forms.EmailField(
        label="Correo electrónico",
        required=True
    )

    fecha_nacimiento = forms.DateField(
        label="Fecha de nacimiento",
        required=True,
        widget=forms.DateInput(
            attrs={
                'type': 'date'
            }
        )
    )

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email'
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['password1'].help_text = mark_safe("""
            <ul>
                <li>La contraseña no puede ser demasiado similar a tu información personal.</li>
                <li>Debe contener al menos 8 caracteres.</li>
                <li>No puede ser una contraseña demasiado común.</li>
                <li>No puede estar formada únicamente por números.</li>
            </ul>
        """)

    def clean_fecha_nacimiento(self):

        fecha = self.cleaned_data['fecha_nacimiento']

        if fecha > timezone.localdate():
            raise forms.ValidationError(
                "La fecha de nacimiento no puede ser futura."
            )

        return fecha
