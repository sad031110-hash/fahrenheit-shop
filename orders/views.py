from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from cart.cart import Cart
from .forms import OrderCreateForm
from .models import Order, OrderItem, Coupon, ShippingAddress
from .utils import generate_order_pdf


@require_POST
@ratelimit(key='ip', rate='10/m', block=True)
def coupon_apply(request):
    ...

@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def order_create(request):
    ...


@require_POST
def coupon_apply(request):
    code = request.POST.get('code', '').strip()
    if not code:
        request.session.pop('coupon_id', None)
        messages.info(request, 'Промокод скасовано.')
        return redirect('orders:order_create')

    try:
        coupon = Coupon.objects.get(code__iexact=code)
        if coupon.is_valid():
            request.session['coupon_id'] = coupon.id
            messages.success(request, f'Промокод "{coupon.code}" застосовано (-{coupon.discount}%)!')
        else:
            request.session.pop('coupon_id', None)
            messages.error(request, 'Цей промокод недійсний або вичерпано ліміт використань.')
    except Coupon.DoesNotExist:
        request.session.pop('coupon_id', None)
        messages.error(request, 'Промокод не знайдено.')

    return redirect('orders:order_create')


def order_create(request):
    cart = Cart(request)
    if len(cart) == 0:
        return redirect('shop:product_list')

    coupon = None
    coupon_id = request.session.get('coupon_id')
    if coupon_id:
        coupon = Coupon.objects.filter(id=coupon_id).first()
        if not coupon or not coupon.is_valid():
            coupon = None
            request.session.pop('coupon_id', None)

    total_price = cart.get_total_price()
    discount_amount = Decimal('0.00')
    if coupon:
        discount_amount = (total_price * (Decimal(coupon.discount) / Decimal(100))).quantize(Decimal('0.01'))
    total_after_discount = total_price - discount_amount

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save(commit=False)
                if request.user.is_authenticated:
                    order.user = request.user

                # Сохраняем или находим адрес в ShippingAddress
                shipping_addr, _ = ShippingAddress.objects.get_or_create(
                    user=request.user if request.user.is_authenticated else None,
                    first_name=order.first_name,
                    last_name=order.last_name,
                    email=order.email,
                    city=order.city,
                    address=order.address,
                    postal_code=order.postal_code,
                )
                order.shipping_address = shipping_addr

                if coupon and coupon.is_valid():
                    order.coupon = coupon
                    order.discount = coupon.discount
                    Coupon.objects.filter(id=coupon.id).update(used_count=F('used_count') + 1)
                order.save()

                for item in cart:
                    product = item['product']
                    quantity = min(item['quantity'], product.stock)

                    if quantity > 0:
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            price=item['price'],
                            quantity=quantity
                        )
                        product.stock -= quantity
                        product.save()

            cart.clear()
            request.session.pop('coupon_id', None)

            # Отправка PDF-счёта на email
            pdf_buffer = generate_order_pdf(order)
            email = EmailMessage(
                subject=f'Замовлення №{order.id} у магазині Fahrenheit',
                body=f'Вітаємо, {order.first_name}!\n\nДякуємо за замовлення №{order.id} на суму {order.get_total_cost()} ₴.\nРахунок-фактура у форматі PDF додається до цього листа.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[order.email],
            )
            email.attach(f'invoice_{order.id}.pdf', pdf_buffer.getvalue(), 'application/pdf')
            email.send(fail_silently=True)

            return render(request, 'orders/created.html', {'order': order})
    else:
        initial_data = {}
        if request.user.is_authenticated:
            profile = getattr(request.user, 'profile', None)
            initial_data = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
                'city': profile.city if profile else '',
                'address': profile.address if profile else '',
                'postal_code': profile.postal_code if profile else '',
            }
        form = OrderCreateForm(initial=initial_data)

    context = {
        'cart': cart,
        'form': form,
        'coupon': coupon,
        'discount_amount': discount_amount,
        'total_after_discount': total_after_discount,
    }
    return render(request, 'orders/create.html', context)


def order_invoice_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    pdf_buffer = generate_order_pdf(order)
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.id}.pdf"'
    return response