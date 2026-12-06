from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django import forms
from config.form_mixins import BootstrapFormMixin
from accounts.models import AppUser, Profile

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
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'
        self.fields['username'].widget.attrs['placeholder'] = 'Your display name'
        self.fields['password1'].widget.attrs['placeholder'] = 'Password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Repeat the password'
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
        self.apply_bootstrap()

class ProfileEditForm(BootstrapFormMixin, forms.ModelForm):
    username = forms.CharField(
        label='Display name',
        disabled=True,
        required=False,
    )
    email = forms.EmailField(
        label='Email',
        disabled=True,
        required=False,
    )

    field_order = ['username', 'email', 'phone', 'city', 'avatar', 'bio']

    class Meta:
        model = Profile
        fields = ['phone', 'city', 'avatar', 'bio']
        labels = {
            'phone': 'Phone',
            'city': 'City',
            'avatar': 'Profile picture',
            'bio': 'About you'
        }
        help_texts = {
            'phone': 'Optional. Only you can see it.',
            'avatar': 'Optional. JPG or PNG.',
            'bio': 'Optional. up to 500 characters.'
        }
        widgets = {
            'phone': forms.TextInput(attrs={'placeholder': '+359 888 123 456'}),
            'city': forms.TextInput(attrs={'placeholder': 'Sofia'}),
            'bio': forms.Textarea(attrs={'rows': 4, 'placeholder': 'A few words about you'})
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['username'].initial = self.instance.user.username
            self.fields['email'].initial = self.instance.user.email
        self.apply_bootstrap()