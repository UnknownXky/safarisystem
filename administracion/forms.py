from django import forms
from django.contrib.auth.forms import UserCreationForm
from cuentas.models import Usuario
from mesas.models import Mesa


class UsuarioCrearForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ["username", "rut", "first_name", "last_name", "email", "rol", "is_active"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: mesero2"}),
            "rut": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: 12.345.678-9"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "rol": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update({"class": "form-control"})
        self.fields["password2"].widget.attrs.update({"class": "form-control"})


class UsuarioEditarForm(forms.ModelForm):
    def __init__(self, *args, es_propia_cuenta=False, **kwargs):
        super().__init__(*args, **kwargs)
        if es_propia_cuenta:
            self.fields["rol"].disabled = True
            self.fields["is_active"].disabled = True

    class Meta:
        model = Usuario
        fields = ["rut", "first_name", "last_name", "email", "rol", "is_active"]
        widgets = {
            "rut": forms.TextInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "rol": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class MesaForm(forms.ModelForm):
    class Meta:
        model = Mesa
        fields = ["codigo", "fila", "capacidad", "estado", "mesero"]
        labels = {
            "codigo": "Código",
            "fila": "Sector",
            "capacidad": "Capacidad",
            "estado": "Estado",
            "mesero": "Mesero",
        }
        widgets = {
            "codigo": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: A8"}),
            "fila": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: A", "maxlength": 1}),
            "capacidad": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "estado": forms.Select(attrs={"class": "form-select"}),
            "mesero": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_codigo(self):
        codigo = (self.cleaned_data.get("codigo") or "").strip().upper()
        if not codigo:
            raise forms.ValidationError("El código de la mesa es obligatorio.")
        return codigo

    def clean_fila(self):
        fila = (self.cleaned_data.get("fila") or "").strip().upper()
        if not fila:
            raise forms.ValidationError("El sector es obligatorio.")
        return fila

    def clean_capacidad(self):
        capacidad = self.cleaned_data.get("capacidad")
        if capacidad is None or capacidad < 1:
            raise forms.ValidationError("La capacidad debe ser al menos de 1 persona.")
        return capacidad
