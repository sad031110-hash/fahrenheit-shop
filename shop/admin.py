from django.contrib import admin
from .models import Category, Product, ProductImage


class ProductImageInline(admin.TabularInline):
  model = ProductImage
  extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
  list_display = ('name', 'slug')
  prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
  list_display = (
      'name',
      'category',
      'price',
      'stock',
      'available',
      'is_featured',
      'created_at',
  )
  list_filter = ('available', 'is_featured', 'category', 'created_at')
  list_editable = ('price', 'stock', 'available', 'is_featured')
  prepopulated_fields = {'slug': ('name',)}
  inlines = [ProductImageInline]