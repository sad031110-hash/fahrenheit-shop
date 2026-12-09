from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse

class Category(models.Model):
  name = models.CharField(max_length=255, unique=True, verbose_name='Название')
  slug = models.SlugField(max_length=255, unique=True, verbose_name='URL (slug)')
  description = models.TextField(blank=True, verbose_name='Описание')

  class Meta:
    verbose_name = 'Категория'
    verbose_name_plural = 'Категории'
    ordering = ['name']

  def __str__(self):
    return self.name
  
  def get_absolute_url(self):
        return reverse('shop:product_list_by_category', args=[self.slug])


class Product(models.Model):
  category = models.ForeignKey(
      Category,
      related_name='products',
      on_delete=models.CASCADE,
      verbose_name='Категория',
  )
  name = models.CharField(max_length=255, verbose_name='Название')
  slug = models.SlugField(
      max_length=255, unique=True, verbose_name='URL (slug)'
  )
  description = models.TextField(verbose_name='Описание')
  price = models.DecimalField(
      max_digits=10, decimal_places=2, verbose_name='Цена'
  )
  stock = models.PositiveIntegerField(default=0, verbose_name='Остаток на складе')
  available = models.BooleanField(default=True, verbose_name='Доступен')
  is_featured = models.BooleanField(
      default=False, verbose_name='Хит продаж'
  )  # Доп. задание: популярные товары
  main_image = models.ImageField(
      upload_to='products/%Y/%m/%d/',
      validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp'])],
      verbose_name='Главное изображение',
      help_text='Дозволені формати: JPG, PNG, WebP',
  )
  created_at = models.DateTimeField(
      auto_now_add=True, verbose_name='Дата создания'
  )
  updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

  def get_absolute_url(self):
    return reverse('shop:product_detail', args=[self.id, self.slug])

  class Meta:
    verbose_name = 'Товар'
    verbose_name_plural = 'Товары'
    ordering = ['-created_at']

  def __str__(self):
    return self.name


class ProductImage(models.Model):
  product = models.ForeignKey(
      Product,
      related_name='images',
      on_delete=models.CASCADE,
      verbose_name='Товар',
  )
  image = models.ImageField(
      upload_to='products/extras/%Y/%m/%d/', verbose_name='Доп. изображение'
  )

  class Meta:
    verbose_name = 'Изображение товара'
    verbose_name_plural = 'Изображения товара'

  def __str__(self):
    return f'Изображение для {self.product.name}'