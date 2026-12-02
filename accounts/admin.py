from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import AppUser, Profile


# Register your models here.
@admin.register(AppUser)
class AppUserAdmin(admin.ModelAdmin):
    ordering = ('email',)
    list_display = ('email', 'username', 'is_staff', 'is_active')
    search_fields = ('email', 'username')
    add_fieldsets = UserAdmin.add_fieldsets + ((None, {'fields': ('email',)}),)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'city', 'phone', 'created_at')
    search_fields = ('user__email', 'city')