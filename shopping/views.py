from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.views import get_profile, role_required

from .forms import ShoppingItemForm, ShoppingListForm
from .models import ShoppingItem, ShoppingList


def _own_list(request, pk):
    """Return a list the current user owns, or 404."""
    return get_object_or_404(ShoppingList, pk=pk, owner=request.user)


def _own_item(request, list_pk, item_pk):
    return get_object_or_404(
        ShoppingItem, pk=item_pk, shopping_list__pk=list_pk, shopping_list__owner=request.user
    )


@role_required('shopper')
def list_index(request):
    lists = (
        ShoppingList.objects.filter(owner=request.user)
        .prefetch_related('items')
        .annotate(item_count=Count('items'))
    )
    return render(request, 'shopping/list_index.html', {'lists': lists})


@role_required('shopper')
def list_create(request):
    form = ShoppingListForm(request.POST or None, owner=request.user)
    if request.method == 'POST':
        if form.is_valid():
            shopping_list = form.save(commit=False)
            shopping_list.owner = request.user
            shopping_list.save()
            messages.success(request, f'"{shopping_list.name}" was created. Add your first items below.')
            return redirect(shopping_list)
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'shopping/list_form.html', {'form': form, 'is_new': True})


@login_required
def list_detail(request, pk):
    """Owners can manage their list. Admins can view any list read-only."""
    shopping_list = get_object_or_404(
        ShoppingList.objects.select_related('owner').prefetch_related('items'), pk=pk
    )
    is_owner = shopping_list.owner_id == request.user.id
    if not is_owner and get_profile(request.user).role != 'admin':
        raise Http404('Shopping list not found.')
    return render(request, 'shopping/list_detail.html', {
        'shopping_list': shopping_list,
        'items': shopping_list.items.all(),
        'item_form': ShoppingItemForm(shopping_list=shopping_list) if is_owner else None,
        'can_edit': is_owner,
    })


@role_required('shopper')
def list_edit(request, pk):
    shopping_list = _own_list(request, pk)
    form = ShoppingListForm(request.POST or None, instance=shopping_list, owner=request.user)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'List details were updated.')
            return redirect(shopping_list)
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'shopping/list_form.html', {
        'form': form, 'is_new': False, 'shopping_list': shopping_list,
    })


@role_required('shopper')
def list_delete(request, pk):
    shopping_list = _own_list(request, pk)
    if request.method == 'POST':
        name = shopping_list.name
        with transaction.atomic():
            shopping_list.delete()
        messages.success(request, f'"{name}" was deleted.')
        return redirect('shopping:list_index')
    return render(request, 'shopping/confirm_delete.html', {
        'object_label': f'the list "{shopping_list.name}" and all {shopping_list.items.count()} item(s) in it',
        'cancel_url': shopping_list.get_absolute_url(),
    })


@role_required('shopper')
@require_POST
def item_add(request, pk):
    shopping_list = _own_list(request, pk)
    form = ShoppingItemForm(request.POST, shopping_list=shopping_list)
    if form.is_valid():
        item = form.save(commit=False)
        item.shopping_list = shopping_list
        with transaction.atomic():
            item.save()
            shopping_list.save(update_fields=['updated_at'])
        messages.success(request, f'Added {item.name}.')
        if shopping_list.is_over_budget:
            messages.warning(request, 'Heads up: this list is now over your budget.')
        return redirect(shopping_list)
    messages.error(request, 'The item was not added. Please fix the errors below.')
    return render(request, 'shopping/list_detail.html', {
        'shopping_list': shopping_list,
        'items': shopping_list.items.all(),
        'item_form': form,
        'can_edit': True,
    }, status=400)


@role_required('shopper')
def item_edit(request, pk, item_pk):
    item = _own_item(request, pk, item_pk)
    form = ShoppingItemForm(request.POST or None, instance=item)
    if request.method == 'POST':
        if form.is_valid():
            with transaction.atomic():
                form.save()
                item.shopping_list.save(update_fields=['updated_at'])
            messages.success(request, f'Updated {item.name}.')
            return redirect(item.shopping_list)
        messages.error(request, 'Please fix the errors below.')
    return render(request, 'shopping/item_form.html', {'form': form, 'item': item})


@role_required('shopper')
def item_delete(request, pk, item_pk):
    item = _own_item(request, pk, item_pk)
    shopping_list = item.shopping_list
    if request.method == 'POST':
        with transaction.atomic():
            item.delete()
            shopping_list.save(update_fields=['updated_at'])
        messages.success(request, f'Removed {item.name}.')
        return redirect(shopping_list)
    return render(request, 'shopping/confirm_delete.html', {
        'object_label': f'"{item.name}" from {shopping_list.name}',
        'cancel_url': shopping_list.get_absolute_url(),
    })


@role_required('shopper')
@require_POST
def item_toggle(request, pk, item_pk):
    item = _own_item(request, pk, item_pk)
    item.is_bought = not item.is_bought
    item.save(update_fields=['is_bought'])
    return redirect(item.shopping_list)


@role_required('admin')
def admin_list_index(request):
    lists = (
        ShoppingList.objects.select_related('owner')
        .prefetch_related('items')
        .annotate(item_count=Count('items'))
    )
    return render(request, 'shopping/admin_list_index.html', {'lists': lists})
