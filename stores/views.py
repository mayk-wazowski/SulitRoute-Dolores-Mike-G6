from accounts.views import role_required
from django.shortcuts import get_object_or_404, render

from shopping.models import ShoppingList

from .compare import compare_list


@role_required('shopper')
def list_compare(request, pk):
    """Show which sample store is cheapest for one of the shopper's lists."""
    shopping_list = get_object_or_404(
        ShoppingList.objects.prefetch_related('items'), pk=pk, owner=request.user
    )
    results, unmatched = compare_list(shopping_list)
    cheapest = results[0] if results else None
    priciest = max(
        (r for r in results if cheapest and r.missing == cheapest.missing),
        key=lambda r: r.total, default=None,
    )
    return render(request, 'stores/compare.html', {
        'shopping_list': shopping_list,
        'results': results,
        'cheapest': cheapest,
        'priciest': priciest,
        'unmatched': unmatched,
        'matched_count': shopping_list.items.count() - len(unmatched),
    })
