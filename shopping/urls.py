from django.urls import path

from stores.views import list_compare

from . import views

app_name = 'shopping'

urlpatterns = [
    path('', views.list_index, name='list_index'),
    path('new/', views.list_create, name='list_create'),
    path('all/', views.admin_list_index, name='admin_list_index'),
    path('<int:pk>/', views.list_detail, name='list_detail'),
    path('<int:pk>/compare/', list_compare, name='list_compare'),
    path('<int:pk>/edit/', views.list_edit, name='list_edit'),
    path('<int:pk>/delete/', views.list_delete, name='list_delete'),
    path('<int:pk>/items/add/', views.item_add, name='item_add'),
    path('<int:pk>/items/<int:item_pk>/edit/', views.item_edit, name='item_edit'),
    path('<int:pk>/items/<int:item_pk>/delete/', views.item_delete, name='item_delete'),
    path('<int:pk>/items/<int:item_pk>/toggle/', views.item_toggle, name='item_toggle'),
]
