from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm, UsernameField

from identity.accounts import cuenta_suspendida, login_candidates
from identity.throttle import (
    LOCKOUT_MESSAGE,
    LOGIN_FAILURE_LIMIT,
    clear_failures,
    client_ip,
    is_locked,
    register_failure,
)


class CustomAuthenticationForm(AuthenticationForm):
    """Autentica por nombre o correo y conserva un límite por cuenta e IP."""

    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': 'Nombre de usuario o contraseña incorrectos.',
        'inactive': (
            'Tu cuenta todavía no está activada. Revisa el correo de verificación, '
            'incluida la carpeta de spam.'
        ),
    }

    def clean(self):
        identifier = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        self.offer_resend = False
        if not identifier or not password:
            return self.cleaned_data

        matches = login_candidates(identifier)
        account = matches[0] if matches else None
        username = account.username if account is not None else identifier
        ip = client_ip(self.request)
        if is_locked(username, ip):
            raise forms.ValidationError(LOCKOUT_MESSAGE, code='locked')

        self.user_cache = authenticate(self.request, username=username, password=password)
        if self.user_cache is None:
            if account is not None and not account.is_active and account.check_password(password):
                if cuenta_suspendida(account):
                    raise forms.ValidationError(
                        'Esta cuenta está desactivada. No puede entrar hasta que el laboratorio la active.',
                        code='inactive',
                    )
                self.offer_resend = True
                self.resend_user_id = account.pk
                raise forms.ValidationError(self.error_messages['inactive'], code='inactive')
            if register_failure(username, ip) >= LOGIN_FAILURE_LIMIT:
                raise forms.ValidationError(LOCKOUT_MESSAGE, code='locked')
            raise self.get_invalid_login_error()

        self.confirm_login_allowed(self.user_cache)
        clear_failures(username, ip)
        return self.cleaned_data


class LabAdminAuthenticationForm(CustomAuthenticationForm, AdminAuthenticationForm):
    """Reutiliza la autenticación y conserva la comprobación de staff de Django."""

    username = UsernameField(
        label='Usuario o correo',
        widget=forms.TextInput(attrs={'autofocus': True}),
    )
