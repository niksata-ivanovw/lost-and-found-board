from django import forms

from config.form_mixins import BootstrapFormMixin
from matches.models import Match, Alert

class AlertForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Alert
        fields = ['name', 'category', 'areas', 'keywords', 'is_active']
        labels = {
            'name': 'Alert name',
            'category': 'Category',
            'areas': 'Areas',
            'keywords': 'Keywords',
            'is_active': 'Alert is active',
        }
        help_texts = {
            'areas': 'Leave all unticked to watch every area',
            'keywords': 'Optional. Separate with commas, for example: wallet, leather.'
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'For example: lost phone in Mladost'}),
            'areas': forms.CheckboxSelectMultiple(),
            'keywords': forms.TextInput(attrs={'placeholder': 'wallet, black, leather'})
        }
        error_messages = {
            'name': {'required': 'Please name your alert.'},
            'category': {'required': 'Please choose a category.'},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = 'Choose a category'
        self.apply_bootstrap()

    def clean_keywords(self):
        words = [word.strip().lower() for word in self.cleaned_data['keywords'].split(',')]
        return ', '.join(word for word in words if word)

class MatchStatusForm(forms.ModelForm):
    class Meta:
        model = Match
        fields = ['status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].choices = [
            (Match.Status.CONFIRMED, 'Confirm'),
            (Match.Status.REJECTED, 'Reject'),
        ]