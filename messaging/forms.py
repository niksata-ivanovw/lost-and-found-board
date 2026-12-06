from django import forms

from config.form_mixins import BootstrapFormMixin
from messaging.models import Message

class MessageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Message
        fields = ['text']
        labels = {'text': 'Message'}
        error_messages = {
            'text': {
                'required': 'Please write your message.',
                'max_length': 'Your message is too long (1000 characters at most).',
            }
        }
        widgets = {
            'text': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write your message...'})
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if len(text) < 2:
            raise forms.ValidationError('Your message is too short.')
        return text