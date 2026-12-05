from decimal import Decimal

from django import forms

from .models import ShoppingItem, ShoppingList


class ShoppingListForm(forms.ModelForm):
    class Meta:
        model = ShoppingList
        fields = ['name', 'budget', 'shopping_date', 'notes']
        labels = {'budget': 'Budget (₱)', 'shopping_date': 'Planned shopping date'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Weekly groceries'}),
            'budget': forms.NumberInput(attrs={'step': '0.01', 'min': '1', 'placeholder': '1500.00'}),
            'shopping_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Optional notes'}),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if not name:
            raise forms.ValidationError('Please give your list a name.')
        if self.owner is not None:
            taken = self.owner.shopping_lists.filter(name__iexact=name).exclude(pk=self.instance.pk)
            if taken.exists():
                raise forms.ValidationError('You already have a list with this name.')
        return name

    def clean_budget(self):
        budget = self.cleaned_data['budget']
        if budget is not None and budget < Decimal('1.00'):
            raise forms.ValidationError('Budget must be at least ₱1.00.')
        return budget


class ShoppingItemForm(forms.ModelForm):
    class Meta:
        model = ShoppingItem
        fields = ['name', 'category', 'quantity', 'unit', 'estimated_price']
        labels = {'estimated_price': 'Price per unit (₱)'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Rice'}),
            'quantity': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01'}),
            'estimated_price': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': '0.00'}),
        }

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if not name:
            raise forms.ValidationError('Item name is required.')
        return name

    def clean_quantity(self):
        qty = self.cleaned_data['quantity']
        if qty is not None and qty <= 0:
            raise forms.ValidationError('Quantity must be more than zero.')
        return qty

    def clean_estimated_price(self):
        price = self.cleaned_data['estimated_price']
        if price is not None and price < 0:
            raise forms.ValidationError('Price cannot be negative.')
        return price
