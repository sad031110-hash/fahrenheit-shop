from django.http import JsonResponse
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from .models import Category, Product


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    # select_related оптимизирует SQL-запросы при выводе категорий у товаров
    products = Product.objects.filter(available=True).select_related('category')

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    # Поиск с помощью Q objects (по названию, описанию или категории)
    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        )

    # Фильтр по цене и наличию
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    in_stock = request.GET.get('in_stock')

    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    if in_stock == '1':
        products = products.filter(stock__gt=0)

    # Сортировка
    sort_by = request.GET.get('sort', 'newest')
    sort_mapping = {
        'price_asc': 'price',
        'price_desc': '-price',
        'name': 'name',
        'newest': '-id',
    }
    products = products.order_by(sort_mapping.get(sort_by, '-id'))

    context = {
        'category': category,
        'categories': categories,
        'products': products,
        'query': query,
        'min_price': min_price or '',
        'max_price': max_price or '',
        'in_stock': in_stock,
        'sort_by': sort_by,
    }
    return render(request, 'shop/product_list.html', context)


def product_detail(request, id, slug):
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related('images'),
        id=id,
        slug=slug,
        available=True
    )

    # Сохраняет айди просмотренного товара в сессию (до 10 последних)
    recently_viewed = request.session.get('recently_viewed', [])
    if product.id in recently_viewed:
        recently_viewed.remove(product.id)
    recently_viewed.insert(0, product.id)
    request.session['recently_viewed'] = recently_viewed[:10]

    return render(request, 'shop/product_detail.html', {'product': product})

def live_search(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})

    products = Product.objects.filter(
        Q(name__icontains=query) | Q(description__icontains=query),
        available=True
    ).select_related('category')[:6]

    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name,
            'category': p.category.name,
            'price': str(p.price),
            'url': p.get_absolute_url(),
            'image': p.main_image.url if p.main_image else '',
            'in_stock': p.stock > 0,
        })

    return JsonResponse({'results': results})