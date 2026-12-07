from django.db.models import Q
from django.utils import timezone

from config.form_mixins import BootstrapFormMixin
from django import forms

from locations.models import Area
from posts.models import Post, Category, Report


class PostCreateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Post
        fields = ['kind', 'title', 'description', 'photo', 'event_date', 'reward', 'category', 'area', 'tags']
        labels = {
            'kind': 'I have...',
            'title': 'Title',
            'description': 'Description',
            'photo': 'Photo',
            'event_date': 'Date lost or found',
            'reward': 'Reward (EUR)',
            'category': 'Category',
            'area': 'Area',
            'tags': 'Tags',
        }
        help_texts = {
            'description': 'Describe the item, where and when. Do not publish serial numbers or private details.',
            'photo': 'Optional. JPG or PNG up to 3 MB.',
            'reward': 'Optional. Only for lost items.',
            'tags': 'Pick everything that fits. It helps matching.'
        }
        error_messages = {
            'title': {'required': 'Please give your post a title.'},
            'description': {'required': 'Please describe the item.'},
            'event_date': {'required': 'Please enter the date.', 'invalid': 'Please enter a valid date.'},
            'category': {'required': 'Please choose a category.'},
            'area': {'required': 'Please choose an area.'}
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'For example: Black leather wallet.'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Please describe the item...'}),
            'event_date': forms.DateInput(format="%Y-%m-%d", attrs={'type': 'date'}),
            'reward': forms.NumberInput(attrs={'placeholder': '0.00', 'step': '0.01', 'min': '0.01'}),
            'tags': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = 'Choose a category.'
        self.fields['area'].empty_label = 'Choose an area.'
        self.fields['event_date'].widget.attrs['max'] = timezone.localdate().isoformat()
        self.apply_bootstrap()

class PostEditForm(PostCreateForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['kind'].disabled = True
        self.fields['kind'].help_text = 'The type of a post cannot be changed.'

class PostSearchForm(BootstrapFormMixin, forms.Form):
    SORT_CHOICES = [
        ('newest', 'Newest first'),
        ('oldest', 'Oldest first'),
        ('title', 'Title A-Z')
    ]
    SORT_FIELDS = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'title': 'title',
    }
    q = forms.CharField(
        required=False,
        label='Search',
        widget=forms.TextInput(
            attrs={'placeholder': 'Search title, description or tag'}
        )
    )
    kind = forms.ChoiceField(
        required=False,
        label='Type',
        choices=[('', 'Lost and found')] + Post.Kind.choices
    )
    category = forms.ModelChoiceField(
        required=False,
        queryset=Category.objects.all(),
        empty_label='All categories'
    )
    area = forms.ModelChoiceField(
        required=False,
        queryset=Area.objects.all(),
        empty_label='All areas'
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial='newest'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()

    def filter_queryset(self, queryset):
        data = self.cleaned_data
        if data.get('q'):
            term = data['q']
            queryset = queryset.filter(
                Q(title__icontains=term) | Q(description__icontains=term) | Q(tags__name__icontains=term)
            ).distinct()
        if data.get('kind'):
            queryset = queryset.filter(kind=data['kind'])
        if data.get('category'):
            queryset = queryset.filter(category=data['category'])
        if data.get('area'):
            queryset = queryset.filter(area=data['area'])
        return queryset.order_by(self.SORT_FIELDS.get(data.get('sort') or 'newest'))

class ReportForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Report
        fields = ['reason', 'comment']
        labels = {
            'reason': 'Why are you reporting this post?',
            'comment': 'Details'
        }
        help_texts = {
            'comment': 'Optional, but required if you choose "Other".'
        }
        error_messages = {
            'reason': {
                'required': 'Please choose a reason.'
            }
        }
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'What is wrong with this post?'})
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('reason') == Report.Reason.OTHER and not cleaned.get('comment', '').strip():
            self.add_error('comment', 'Please explain what is wrong.')
        return cleaned