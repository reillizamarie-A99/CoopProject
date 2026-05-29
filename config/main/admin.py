from datetime import timedelta

from django.contrib import admin
from django.db.models import Sum
from django.template.response import TemplateResponse
from django.urls import path
from django.utils import timezone

from .models import EggProduction, Farmer, EggInventory


class CustomAdminSite(admin.AdminSite):
    site_header = "Cooperative Management System"
    site_title = "Coop Admin"
    index_title = "Dashboard"

    def index(self, request, extra_context=None):
        from django.db.models import Count, Sum
        from django.utils import timezone

        # Basic counts
        farmer_count = Farmer.objects.count()
        active_farmer_count = Farmer.objects.filter(is_active=True).count()
        egg_production_count = EggProduction.objects.count()
        egg_inventory_count = EggInventory.objects.count()

        # Egg production size breakdown
        egg_quality_counts = EggProduction.objects.values('egg_sizes').annotate(count=Count('egg_sizes')).order_by('egg_sizes')

        # Recent production totals (last 7 days)
        week_ago = timezone.now().date() - timezone.timedelta(days=7)
        recent_production_total = EggProduction.objects.filter(production_date__gte=week_ago).aggregate(total=Sum('egg_count'))['total'] or 0

        # Today's production
        today = timezone.now().date()
        today_production = EggProduction.objects.filter(production_date=today).aggregate(total=Sum('egg_count'))['total'] or 0

        # Inventory stats
        total_trays = EggInventory.objects.aggregate(total=Sum('trays_count'))['total'] or 0
        total_sales = EggInventory.objects.aggregate(total=Sum('sales'))['total'] or 0
        remaining_stock = EggInventory.objects.aggregate(total=Sum('remaining_stocks'))['total'] or 0
        total_collectibles = EggInventory.objects.aggregate(total=Sum('collectibles'))['total'] or 0.00

        # Get latest production
        latest_production = EggProduction.objects.select_related('farmer').order_by('-production_date').first()

        # Get latest inventory
        latest_inventory = EggInventory.objects.order_by('-date_of_pick').first()

        # Get recent productions
        recent_productions = EggProduction.objects.select_related('farmer').order_by('-production_date')[:5]

        # Get recent inventory
        recent_inventory = EggInventory.objects.order_by('-date_of_pick')[:5]

        context = {
            **self.each_context(request),
            'farmer_count': farmer_count,
            'active_farmer_count': active_farmer_count,
            'egg_production_count': egg_production_count,
            'egg_inventory_count': egg_inventory_count,
            'egg_quality_counts': egg_quality_counts,
            'recent_production_total': recent_production_total,
            'today_production': today_production,
            'total_trays': total_trays,
            'total_sales': total_sales,
            'remaining_stock': remaining_stock,
            'total_collectibles': total_collectibles,
            'latest_production': latest_production,
            'latest_inventory': latest_inventory,
            'recent_productions': recent_productions,
            'recent_inventory': recent_inventory,
        }
        if extra_context:
            context.update(extra_context)
        return super().index(request, context)


class FarmerAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'location', 'is_active', 'date_joined')
    search_fields = ('name', 'email', 'location')
    list_filter = ('is_active',)
    ordering = ('-date_joined',)


class EggProductionAdmin(admin.ModelAdmin):
    list_display = ('farmer', 'production_date', 'egg_count', 'egg_sizes', 'batch_source', 'recorded_at')
    list_filter = ('production_date', 'egg_sizes', 'farmer__location')
    search_fields = ('farmer__name', 'farmer__email', 'batch_source', 'notes')
    date_hierarchy = 'production_date'
    ordering = ('-production_date', '-recorded_at')
    raw_id_fields = ('farmer',)
    change_list_template = 'admin/main/eggproduction/change_list.html'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('report/', self.admin_site.admin_view(self.egg_production_report), name='main_eggproduction_report'),
        ]
        return custom_urls + urls

    def egg_production_report(self, request):
        today = timezone.localdate()
        week_start = today - timedelta(days=6)

        week_total = EggProduction.objects.filter(production_date__gte=week_start).aggregate(total_eggs=Sum('egg_count'))['total_eggs'] or 0
        today_total = EggProduction.objects.filter(production_date=today).aggregate(total_eggs=Sum('egg_count'))['total_eggs'] or 0
        daily_trend = (
            EggProduction.objects
            .filter(production_date__gte=week_start)
            .values('production_date')
            .annotate(total_eggs=Sum('egg_count'))
            .order_by('-production_date')
        )
        top_farmers = (
            EggProduction.objects
            .filter(production_date__gte=week_start)
            .values('farmer__name')
            .annotate(total_eggs=Sum('egg_count'))
            .order_by('-total_eggs')[:10]
        )
        recent_records = EggProduction.objects.order_by('-production_date')[:10]

        context = {
            **self.admin_site.each_context(request),
            'title': 'Egg Production Overview',
            'today_total': today_total,
            'week_total': week_total,
            'daily_trend': daily_trend,
            'top_farmers': top_farmers,
            'recent_records': recent_records,
            'week_start': week_start,
            'today': today,
        }
        return TemplateResponse(request, 'admin/main/egg_production_report.html', context)


class EggInventoryAdmin(admin.ModelAdmin):
    list_display = ('date_of_pick', 'trays_count', 'egg_sizes', 'price_per_tray', 'sales', 'remaining_stocks', 'collectibles', 'total_amount', 'recorded_at')
    list_filter = ('date_of_pick', 'egg_sizes')
    search_fields = ('notes',)
    date_hierarchy = 'date_of_pick'
    ordering = ('-date_of_pick', '-recorded_at')
    readonly_fields = ('total_amount', 'recorded_at', 'updated_at')

    fieldsets = (
        ('Collection Details', {
            'fields': ('date_of_pick', 'trays_count', 'egg_sizes')
        }),
        ('Pricing & Sales', {
            'fields': ('price_per_tray', 'sales', 'remaining_stocks', 'collectibles', 'total_amount')
        }),
        ('Additional Info', {
            'fields': ('notes', 'recorded_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# Create custom admin site
admin_site = CustomAdminSite(name='custom_admin')
admin_site.register(Farmer, FarmerAdmin)
admin_site.register(EggProduction, EggProductionAdmin)
admin_site.register(EggInventory, EggInventoryAdmin)
