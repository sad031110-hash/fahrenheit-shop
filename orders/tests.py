from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from shop.models import Category, Product
from .forms import OrderCreateForm
from .models import Coupon, Order, OrderItem


class OrderCriticalTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Відеокарти', slug='videokarty')
        self.product = Product.objects.create(
            category=self.category,
            name='RTX 5070 Ti',
            slug='rtx-5070-ti',
            price=Decimal('35000.00'),
            stock=5,
            available=True,
        )
        now = timezone.now()
        self.coupon = Coupon.objects.create(
            code='SALE10',
            discount=10,
            valid_from=now - timedelta(days=1),
            valid_to=now + timedelta(days=1),
            max_uses=5,
            used_count=0,
            active=True,
        )

    def test_coupon_validity_and_expiration(self):
        self.assertTrue(self.coupon.is_valid())
        self.coupon.used_count = 5
        self.coupon.save()
        self.assertFalse(self.coupon.is_valid())

    def test_order_total_cost_with_discount(self):
        order = Order.objects.create(
            first_name='Олександр',
            last_name='Сальников',
            email='test@example.com',
            city='Одеса',
            address='вул. Дерибасівська, 1',
            postal_code='65000',
            coupon=self.coupon,
            discount=10,
        )
        OrderItem.objects.create(order=order, product=self.product, price=self.product.price, quantity=2)
        self.assertEqual(order.get_total_cost_before_discount(), Decimal('70000.00'))
        self.assertEqual(order.get_discount(), Decimal('7000.00'))
        self.assertEqual(order.get_total_cost(), Decimal('63000.00'))

    def test_order_create_form_valid_and_invalid(self):
        valid_form = OrderCreateForm(data={
            'first_name': 'Олександр',
            'last_name': 'Сальников',
            'email': 'alex@example.com',
            'city': 'Одеса',
            'address': 'просп. Добровольського, 10',
            'postal_code': '65025',
        })
        self.assertTrue(valid_form.is_valid())

        invalid_form = OrderCreateForm(data={'first_name': '', 'email': 'not-an-email'})
        self.assertFalse(invalid_form.is_valid())

    def test_order_create_view_and_pdf_generation(self):
        self.client.post(reverse('cart:cart_add', args=[self.product.id]), {'quantity': 2, 'override': False})
        session = self.client.session
        session['coupon_id'] = self.coupon.id
        session.save()

        response = self.client.post(reverse('orders:order_create'), {
            'first_name': 'Олександр',
            'last_name': 'Сальников',
            'email': 'alex@example.com',
            'city': 'Одеса',
            'address': 'вул. Дерибасівська, 14',
            'postal_code': '65000',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 1)

        self.product.refresh_from_db()
        self.coupon.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.coupon.used_count, 1)

        order = Order.objects.first()
        pdf_response = self.client.get(reverse('orders:order_invoice_pdf', args=[order.id]))
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response['Content-Type'], 'application/pdf')
