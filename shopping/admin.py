from django.contrib import admin

from .models import ShoppingItem, ShoppingList


class ShoppingItemInline(admin.TabularInline):
    model = ShoppingItem
    extra = 0


@admin.register(ShoppingList)
class ShoppingListAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'budget', 'shopping_date', 'updated_at')
    list_filter = ('shopping_date',)
    search_fields = ('name', 'owner__username')
    inlines = [ShoppingItemInline]


@admin.register(ShoppingItem)
class ShoppingItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'shopping_list', 'quantity', 'unit', 'estimated_price', 'is_bought')
    list_filter = ('category', 'is_bought')
    search_fields = ('name',)
