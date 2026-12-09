from .models import Product


def recently_viewed(request):
    product_ids = request.session.get('recently_viewed', [])
    if not product_ids:
        return {'recently_viewed_products': []}

    # Достаем товары одним запросом и сортируем в порядке просмотра
    products_dict = Product.objects.filter(
        id__in=product_ids,
        available=True
    ).in_bulk()

    ordered_products = [
        products_dict[pid] for pid in product_ids if pid in products_dict
    ]
    return {'recently_viewed_products': ordered_products}