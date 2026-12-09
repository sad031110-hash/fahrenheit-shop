from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from shop.models import Category, Product  # проверь названия полей в своих моделях

User = get_user_model()

class Command(BaseCommand):
    help = 'Creates superuser and sample products if DB is empty'

    def handle(self, *args, **kwargs):
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin12345')
            self.stdout.write('Superuser created: admin / admin12345')

        if not Product.objects.exists():
            cat, _ = Category.objects.get_or_create(name='Одежда', slug='clothes')
            Product.objects.create(
                category=cat,
                name='Худи Fahrenheit Black',
                slug='hoodie-fahrenheit-black',
                price=1890,
                stock=15,
                available=True,
                description='Тёплое оверсайз худи из плотного футера.'
            )
            Product.objects.create(
                category=cat,
                name='Футболка Fahrenheit Basic',
                slug='tshirt-fahrenheit-basic',
                price=850,
                stock=30,
                available=True,
                description='Базовая хлопковая футболка.'
            )
            self.stdout.write('Sample products created')
