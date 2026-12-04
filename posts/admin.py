from django.contrib import admin

from posts.models import Category, Tag, Post, Report


# Register your models here.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields=('name',)

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'kind', 'status', 'category', 'area', 'owner', 'created_at')
    list_filter = ('kind', 'status', 'category', 'area')
    search_fields = ('title', 'description', 'owner__email')
    autocomplete_fields = ('tags',)

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('post', 'reporter', 'reason', 'is_handled', 'created_at')
    list_filter = ('reason', 'is_handled')
