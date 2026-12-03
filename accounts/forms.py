from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.forms import forms
from config.form_mixins import BootstrapFormMixin

from accounts.models import AppUser

class RegisterForm(BootstrapFormMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = AppUser
        fields = ('email', 'username')
        labels = {'email': 'E-Mail', 'username': 'Display name'}
        help_texts = {'username': 'Shown to other users. Letters, digits and @/./+/-/_ only.'}
        error_messages = {
            'username': {'unique': 'This display name is already taken'}
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs['placeholders'] = 'you@example.com'
        self.fields['username'].widget.attrs['placeholders'] = 'Your display name'
        self.fields['password1'].widget.attrs['placeholders'] = 'Password'
        self.fields['password2'].widget.attrs['placeholders'] = 'Repeat the password'
        self.fields['password2'].label = 'Confirm your password'
        self.apply_bootstrap()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if AppUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

class LoginForm(BootstrapFormMixin, AuthenticationForm):
    error_messages = {
        'invalid_login': 'Wrong email or password. Please try again.',
        'inactive': 'This account is disabled.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email'
        self.fields['username'].widget.attrs['placeholder'] = 'you@example.com'
        self.fields['password'].widget.attrs['placeholder'] = 'Password'
        self.sapply_bootstrap()