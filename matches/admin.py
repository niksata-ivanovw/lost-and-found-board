from django.contrib import admin

from matches.models import Match, Alert


# Register your models here.
@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ('lost_post', 'found_post', 'score', 'status', 'created_at')
    list_filter = ('status',)
    raw_id_fields = ('lost_post', 'found_post')

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'category', 'is_active')
    list_filter = ('is_active', 'category')