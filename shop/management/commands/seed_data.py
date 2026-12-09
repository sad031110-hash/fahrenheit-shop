import io
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from shop.models import Category, Product

User = get_user_model()


def make_image(filename: str, color: tuple[int, int, int]) -> SimpleUploadedFile:
    buf = io.BytesIO()
    img = Image.new('RGB', (800, 800), color=color)
    img.save(buf, format='JPEG')
    buf.seek(0)
    return SimpleUploadedFile(filename, buf.read(), content_type='image/jpeg')


class Command(BaseCommand):
    help = 'Creates superuser and sample products if DB is empty'

    def handle(self, *args, **kwargs):
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin12345')
            self.stdout.write(self.style.SUCCESS('Superuser created: admin / admin12345'))

        if not Product.objects.exists():
            hoodies, _ = Category.objects.get_or_create(
                name='Худи',
                slug='hoodies',
                defaults={'description': 'Тёплые худи из плотного хлопка'},
            )
            tshirts, _ = Category.objects.get_or_create(
                name='Футболки',
                slug='tshirts',
                defaults={'description': 'Базовые и оверсайз футболки'},
            )

            Product.objects.create(
                category=hoodies,
                name='Худи Fahrenheit Black',
                slug='hoodie-fahrenheit-black',
                description='Оверсайз худи из плотного футера трёхнитки.',
                price='1890.00',
                stock=15,
                available=True,
                is_featured=True,
                main_image=make_image('hoodie_black.jpg', (25, 25, 30)),
            )
            Product.objects.create(
                category=hoodies,
                name='Худи Fahrenheit Crimson',
                slug='hoodie-fahrenheit-crimson',
                description='Лимитированное худи тёмно-красного цвета.',
                price='1950.00',
                stock=8,
                available=True,
                is_featured=True,
                main_image=make_image('hoodie_crimson.jpg', (140, 20, 30)),
            )
            Product.objects.create(
                category=tshirts,
                name='Футболка Fahrenheit Basic',
                slug='tshirt-fahrenheit-basic',
                description='Базовая хлопковая футболка плотностью 220 г/м².',
                price='850.00',
                stock=30,
                available=True,
                is_featured=False,
                main_image=make_image('tshirt_basic.jpg', (45, 55, 75)),
            )
            self.stdout.write(self.style.SUCCESS('Sample products created'))
