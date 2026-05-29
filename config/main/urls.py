from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('login/', views.user_login, name='user_login'),
    path('register/', views.user_register, name='user_register'),
    path('logout/', views.user_logout, name='user_logout'),

    # Dashboard
    path('', views.user_dashboard, name='user_dashboard'),

    # Production
    path('record-production/', views.record_production, name='record_production'),
    path('production/<int:pk>/edit/', views.edit_production, name='edit_production'),
    path('production/<int:pk>/delete/', views.delete_production, name='delete_production'),
    path('production-history/', views.production_history, name='production_history'),
    path('record-inventory/', views.record_inventory, name='record_inventory'),
    path('inventory/<int:pk>/edit/', views.edit_inventory, name='edit_inventory'),
    path('inventory/<int:pk>/delete/', views.delete_inventory, name='delete_inventory'),
    path('inventory-history/', views.inventory_history, name='inventory_history'),
    path('inventory-history/export/', views.export_inventory_history_pdf, name='export_inventory_history_pdf'),
    path('production-history/export/', views.export_production_history_pdf, name='export_production_history_pdf'),

    # Profile
    path('profile/', views.farmer_profile, name='farmer_profile'),
]
