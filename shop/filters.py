import django_filters
from .models import Product

class ProductFilter(django_filters.FilterSet):
    # 'icontains' makes it a case-insensitive partial match search
    title = django_filters.CharFilter(lookup_expr='icontains', label='Product Name')
    # Filter by price range
    price_min = django_filters.NumberFilter(field_name="price", lookup_expr='gte', label='Min Price')
    price_max = django_filters.NumberFilter(field_name="price", lookup_expr='lte', label='Max Price')

    class Meta:
        model = Product
        fields = ['category', 'title', 'price_min', 'price_max']