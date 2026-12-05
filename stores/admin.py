from django.contrib import admin

from .models import Product, Store, StorePrice, StoreRoute


class StorePriceInline(admin.TabularInline):
    model = StorePrice
    extra = 0
    autocomplete_fields = ['product']


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ('name', 'chain', 'city', 'opening_hours', 'is_sample')
    list_filter = ('chain', 'city', 'is_sample')
    search_fields = ('name', 'chain', 'address')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [StorePriceInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'unit', 'size')
    list_filter = ('category',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(StorePrice)
class StorePriceAdmin(admin.ModelAdmin):
    list_display = ('product', 'store', 'price', 'in_stock', 'price_date')
    list_filter = ('store', 'in_stock', 'product__category')
    search_fields = ('product__name', 'store__name')


@admin.register(StoreRoute)
class StoreRouteAdmin(admin.ModelAdmin):
    list_display = ('from_store', 'to_store', 'distance_km', 'travel_minutes', 'jeepney_fare', 'taxi_fare')
    list_filter = ('from_store', 'to_store')
