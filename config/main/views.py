from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg
from django.utils import timezone
from django.http import HttpResponse
from datetime import datetime, timedelta
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from .models import Farmer, EggProduction, EggInventory
from .forms import EggProductionForm, EggInventoryForm


def user_login(request):
    """Handle user login for farmers."""
    if request.method == 'POST':
        email = request.POST.get('email')
        # For simplicity, we'll use email as username and a default password
        # In production, you'd want proper authentication
        try:
            farmer = Farmer.objects.get(email=email, is_active=True)
            # Simulate login by storing farmer in session
            request.session['farmer_id'] = farmer.id
            request.session['farmer_name'] = farmer.name
            messages.success(request, f'Welcome back, {farmer.name}!')
            return redirect('user_dashboard')
        except Farmer.DoesNotExist:
            messages.error(request, 'Invalid email address or account not active.')

    return render(request, 'main/login.html')


def user_register(request):
    """Handle user registration for farmers."""
    if request.method == 'POST':
        from .forms import FarmerRegistrationForm
        form = FarmerRegistrationForm(request.POST)
        if form.is_valid():
            # Create new farmer
            farmer = Farmer.objects.create(
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                location=form.cleaned_data.get('location', ''),
                veggies_planted=form.cleaned_data.get('veggies_planted', ''),
                is_active=True
            )

            # Auto-login after registration
            request.session['farmer_id'] = farmer.id
            request.session['farmer_name'] = farmer.name

            messages.success(request, f'Welcome to the cooperative, {farmer.name}! Your account has been created.')
            return redirect('user_dashboard')
    else:
        from .forms import FarmerRegistrationForm
        form = FarmerRegistrationForm()

    return render(request, 'main/register.html', {'form': form})


def user_logout(request):
    """Handle user logout."""
    request.session.flush()
    messages.info(request, 'You have been logged out.')
    return redirect('user_login')


def get_current_farmer(request):
    """Helper function to get current farmer from session."""
    farmer_id = request.session.get('farmer_id')
    if farmer_id:
        try:
            return Farmer.objects.get(id=farmer_id, is_active=True)
        except Farmer.DoesNotExist:
            pass
    return None


def login_required_farmer(view_func):
    """Decorator to require farmer login."""
    def wrapper(request, *args, **kwargs):
        if not get_current_farmer(request):
            messages.warning(request, 'Please log in to access this page.')
            return redirect('user_login')
        return view_func(request, *args, **kwargs)
    return wrapper




@login_required_farmer
def user_dashboard(request):
    """Main dashboard for farmers."""
    farmer = get_current_farmer(request)

    # Get production statistics
    total_production = EggProduction.objects.filter(farmer=farmer).aggregate(
        total_eggs=Sum('egg_count'))['total_eggs'] or 0

    # Recent production (last 30 days)
    thirty_days_ago = timezone.now().date() - timezone.timedelta(days=30)
    recent_production = EggProduction.objects.filter(
        farmer=farmer,
        production_date__gte=thirty_days_ago
    ).aggregate(total_eggs=Sum('egg_count'))['total_eggs'] or 0

    # Today's production
    today = timezone.now().date()
    today_production = EggProduction.objects.filter(
        farmer=farmer,
        production_date=today
    ).aggregate(total_eggs=Sum('egg_count'))['total_eggs'] or 0

    # Recent records
    recent_records = EggProduction.objects.filter(farmer=farmer).order_by('-production_date')[:10]

    # Egg size distribution
    quality_stats = EggProduction.objects.filter(farmer=farmer).values('egg_sizes').annotate(
        count=Count('egg_sizes'),
        total_eggs=Sum('egg_count')
    ).order_by('egg_sizes')

    total_trays = EggInventory.objects.filter(farmer=farmer).aggregate(total=Sum('trays_count'))['total'] or 0
    remaining_stock = EggInventory.objects.filter(farmer=farmer).aggregate(total=Sum('remaining_stocks'))['total'] or 0
    total_collectibles = EggInventory.objects.filter(farmer=farmer).aggregate(total=Sum('collectibles'))['total'] or 0.00
    inventory_records = EggInventory.objects.filter(farmer=farmer).order_by('-date_of_pick')[:10]

    context = {
        'farmer': farmer,
        'total_production': total_production,
        'recent_production': recent_production,
        'today_production': today_production,
        'recent_records': recent_records,
        'quality_stats': quality_stats,
        'total_trays': total_trays,
        'remaining_stock': remaining_stock,
        'total_collectibles': total_collectibles,
        'inventory_records': inventory_records,
    }

    return render(request, 'main/dashboard.html', context)


@login_required_farmer
def record_production(request):
    """Record new egg production."""
    farmer = get_current_farmer(request)

    if request.method == 'POST':
        form = EggProductionForm(request.POST)
        if form.is_valid():
            production = form.save(commit=False)
            production.farmer = farmer
            production.save()
            messages.success(request, f'Production record added successfully! {production.egg_count} eggs recorded.')
            return redirect('production_history')
    else:
        form = EggProductionForm()

    return render(request, 'main/record_production.html', {
        'form': form,
        'farmer': farmer,
        'editing': False,
        'page_title': 'Record Egg Production',
        'submit_label': 'Save Production Record',
    })


@login_required_farmer
def edit_production(request, pk):
    """Edit an existing egg production record."""
    farmer = get_current_farmer(request)
    production = get_object_or_404(EggProduction, pk=pk, farmer=farmer)

    if request.method == 'POST':
        form = EggProductionForm(request.POST, instance=production)
        if form.is_valid():
            form.save()
            messages.success(request, f'Production record updated successfully!')
            return redirect('production_history')
    else:
        form = EggProductionForm(instance=production)

    return render(request, 'main/record_production.html', {
        'form': form,
        'farmer': farmer,
        'editing': True,
        'page_title': 'Edit Production Record',
        'submit_label': 'Update Production Record',
    })


@login_required_farmer
def delete_production(request, pk):
    """Delete a production record after confirmation."""
    farmer = get_current_farmer(request)
    production = get_object_or_404(EggProduction, pk=pk, farmer=farmer)

    if request.method == 'POST':
        production.delete()
        messages.success(request, 'Production record deleted successfully.')
        return redirect('production_history')

    return render(request, 'main/confirm_delete.html', {
        'farmer': farmer,
        'object_name': 'Production Record',
        'object_description': f'{production.production_date} — {production.egg_count} eggs',
        'cancel_url': 'production_history',
        'delete_action': request.path,
    })


@login_required_farmer
def record_inventory(request):
    """Record inventory details for egg trays, sales, and stock."""
    farmer = get_current_farmer(request)

    if request.method == 'POST':
        form = EggInventoryForm(request.POST)
        if form.is_valid():
            inventory = form.save(commit=False)
            inventory.farmer = farmer
            inventory.save()
            messages.success(request, 'Inventory record added successfully!')
            return redirect('inventory_history')
    else:
        form = EggInventoryForm()

    return render(request, 'main/record_inventory.html', {
        'form': form,
        'farmer': farmer,
        'editing': False,
        'page_title': 'Record Egg Inventory',
        'submit_label': 'Save Inventory Record',
    })


@login_required_farmer
def edit_inventory(request, pk):
    """Edit an existing inventory record."""
    farmer = get_current_farmer(request)
    inventory = get_object_or_404(EggInventory, pk=pk, farmer=farmer)

    if request.method == 'POST':
        form = EggInventoryForm(request.POST, instance=inventory)
        if form.is_valid():
            form.save()
            messages.success(request, 'Inventory record updated successfully.')
            return redirect('inventory_history')
    else:
        form = EggInventoryForm(instance=inventory)

    return render(request, 'main/record_inventory.html', {
        'form': form,
        'farmer': farmer,
        'editing': True,
        'page_title': 'Edit Inventory Record',
        'submit_label': 'Update Inventory Record',
    })


@login_required_farmer
def delete_inventory(request, pk):
    """Delete an inventory record after confirmation."""
    farmer = get_current_farmer(request)
    inventory = get_object_or_404(EggInventory, pk=pk, farmer=farmer)

    if request.method == 'POST':
        inventory.delete()
        messages.success(request, 'Inventory record deleted successfully.')
        return redirect('inventory_history')

    return render(request, 'main/confirm_delete.html', {
        'farmer': farmer,
        'object_name': 'Inventory Record',
        'object_description': f'{inventory.date_of_pick} — {inventory.trays_count} trays',
        'cancel_url': 'inventory_history',
        'delete_action': request.path,
    })


@login_required_farmer
def inventory_history(request):
    """View inventory history for the logged-in farmer."""
    farmer = get_current_farmer(request)
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    size_filter = request.GET.get('egg_size', '')

    inventories = EggInventory.objects.filter(farmer=farmer).order_by('-date_of_pick')
    if date_from:
        inventories = inventories.filter(date_of_pick__gte=date_from)
    if date_to:
        inventories = inventories.filter(date_of_pick__lte=date_to)
    if size_filter:
        inventories = inventories.filter(egg_sizes=size_filter)

    page = int(request.GET.get('page', 1))
    per_page = 20
    start = (page - 1) * per_page
    end = start + per_page
    total_records = inventories.count()
    inventories = inventories[start:end]

    context = {
        'farmer': farmer,
        'inventories': inventories,
        'egg_size_choices': EggInventory.EGG_SIZE_CHOICES,
        'current_page': page,
        'total_pages': (total_records + per_page - 1) // per_page,
        'date_from': date_from,
        'date_to': date_to,
        'size_filter': size_filter,
    }
    return render(request, 'main/inventory_history.html', context)


@login_required_farmer
def production_history(request):
    """View production and inventory history."""
    farmer = get_current_farmer(request)

    # PRODUCTION FILTERS
    quality_filter = request.GET.get('quality', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    # Build production queryset
    productions = EggProduction.objects.filter(farmer=farmer).order_by('-production_date')

    if quality_filter:
        productions = productions.filter(egg_sizes=quality_filter)

    if date_from:
        productions = productions.filter(production_date__gte=date_from)

    if date_to:
        productions = productions.filter(production_date__lte=date_to)

    # Production Pagination
    page = int(request.GET.get('page', 1))
    per_page = 20
    start = (page - 1) * per_page
    end = start + per_page
    total_records = productions.count()
    total_pages = (total_records + per_page - 1) // per_page
    page_numbers = list(range(1, total_pages + 1)) if total_pages > 0 else []
    productions = productions[start:end]

    # INVENTORY FILTERS
    inv_size_filter = request.GET.get('inv_egg_size', '')
    inv_date_from = request.GET.get('inv_date_from', '')
    inv_date_to = request.GET.get('inv_date_to', '')

    # Build inventory queryset
    inventories = EggInventory.objects.filter(farmer=farmer).order_by('-date_of_pick')

    if inv_size_filter:
        inventories = inventories.filter(egg_sizes=inv_size_filter)

    if inv_date_from:
        inventories = inventories.filter(date_of_pick__gte=inv_date_from)

    if inv_date_to:
        inventories = inventories.filter(date_of_pick__lte=inv_date_to)

    # Inventory Pagination
    inv_page = int(request.GET.get('inv_page', 1))
    inv_start = (inv_page - 1) * per_page
    inv_end = inv_start + per_page
    inv_total_records = inventories.count()
    inv_total_pages = (inv_total_records + per_page - 1) // per_page
    inv_page_numbers = list(range(1, inv_total_pages + 1)) if inv_total_pages > 0 else []
    inventories = inventories[inv_start:inv_end]

    context = {
        'farmer': farmer,
        # Production context
        'productions': productions,
        'quality_choices': EggProduction.EGG_SIZE_CHOICES,
        'current_page': page,
        'total_pages': (total_records + per_page - 1) // per_page,
        'quality_filter': quality_filter,
        'date_from': date_from,
        'date_to': date_to,
        'page_numbers': page_numbers,
        # Inventory context
        'inventories': inventories,
        'inv_egg_size_choices': EggInventory.EGG_SIZE_CHOICES,
        'inv_current_page': inv_page,
        'inv_total_pages': inv_total_pages,
        'inv_page_numbers': inv_page_numbers,
        'inv_size_filter': inv_size_filter,
        'inv_date_from': inv_date_from,
        'inv_date_to': inv_date_to,
    }

    return render(request, 'main/production_history.html', context)


def _truncate_text(text, max_length=40):
    text = str(text or '')
    return text if len(text) <= max_length else text[:max_length - 1] + '…'


def _render_pdf_header(pdf_canvas, title, farmer_name, filter_summary, page_number):
    width, height = letter
    margin = 40
    pdf_canvas.setFont('Helvetica-Bold', 16)
    pdf_canvas.drawString(margin, height - margin, title)
    pdf_canvas.setFont('Helvetica', 10)
    pdf_canvas.drawString(margin, height - margin - 18, f'Farmer: {farmer_name}')
    pdf_canvas.drawString(margin, height - margin - 34, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    if filter_summary:
        pdf_canvas.drawString(margin, height - margin - 50, filter_summary)
    pdf_canvas.drawRightString(width - margin, height - margin, f'Page {page_number}')
    pdf_canvas.line(margin, height - margin - 58, width - margin, height - margin - 58)
    return height - margin - 76


def _draw_pdf_table(pdf_canvas, headers, rows, title, farmer_name, filter_summary):
    width, height = letter
    margin = 40
    row_height = 16
    max_y = height - margin - 90
    min_y = margin + row_height
    page_number = 1
    y = max_y

    column_width = (width - margin * 2) / len(headers)
    pdf_canvas.setFont('Helvetica-Bold', 10)
    for index, header in enumerate(headers):
        pdf_canvas.drawString(margin + index * column_width, y, header)
    y -= row_height
    pdf_canvas.line(margin, y + 6, width - margin, y + 6)
    pdf_canvas.setFont('Helvetica', 9)

    for row in rows:
        if y < min_y:
            pdf_canvas.showPage()
            page_number += 1
            y = max_y
            _render_pdf_header(pdf_canvas, title, farmer_name, filter_summary, page_number)
            pdf_canvas.setFont('Helvetica-Bold', 10)
            for index, header in enumerate(headers):
                pdf_canvas.drawString(margin + index * column_width, y, header)
            y -= row_height
            pdf_canvas.line(margin, y + 6, width - margin, y + 6)
            pdf_canvas.setFont('Helvetica', 9)

        for index, cell in enumerate(row):
            pdf_canvas.drawString(margin + index * column_width, y, _truncate_text(cell, 30))
        y -= row_height


def _generate_pdf_response(file_name, title, farmer_name, headers, rows, filter_summary):
    buffer = BytesIO()
    pdf_canvas = canvas.Canvas(buffer, pagesize=letter)
    _render_pdf_header(pdf_canvas, title, farmer_name, filter_summary, 1)
    _draw_pdf_table(pdf_canvas, headers, rows, title, farmer_name, filter_summary)
    pdf_canvas.save()
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{file_name}"'
    return response


@login_required_farmer
def export_production_history_pdf(request):
    farmer = get_current_farmer(request)
    quality_filter = request.GET.get('quality', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    productions = EggProduction.objects.filter(farmer=farmer).order_by('-production_date')
    filter_parts = []
    if quality_filter:
        productions = productions.filter(egg_sizes=quality_filter)
        filter_parts.append(f'Size: {dict(EggProduction.EGG_SIZE_CHOICES).get(quality_filter, quality_filter)}')
    if date_from:
        productions = productions.filter(production_date__gte=date_from)
        filter_parts.append(f'From: {date_from}')
    if date_to:
        productions = productions.filter(production_date__lte=date_to)
        filter_parts.append(f'To: {date_to}')

    rows = [
        [
            production.production_date.strftime('%Y-%m-%d'),
            str(production.egg_count),
            production.get_egg_sizes_display(),
            _truncate_text(production.batch_source or '-', 30),
            _truncate_text(production.notes or '-', 30),
        ]
        for production in productions
    ]
    headers = ['Date', 'Egg Count', 'Sizes', 'Batch Number', 'Notes']
    filter_summary = ', '.join(filter_parts)
    if not filter_summary:
        filter_summary = 'No filters applied.'

    return _generate_pdf_response(
        'production_history.pdf',
        'Egg Production History',
        farmer.name,
        headers,
        rows,
        filter_summary,
    )


@login_required_farmer
def export_inventory_history_pdf(request):
    farmer = get_current_farmer(request)
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    size_filter = request.GET.get('egg_size', '')

    inventories = EggInventory.objects.filter(farmer=farmer).order_by('-date_of_pick')
    filter_parts = []
    if date_from:
        inventories = inventories.filter(date_of_pick__gte=date_from)
        filter_parts.append(f'From: {date_from}')
    if date_to:
        inventories = inventories.filter(date_of_pick__lte=date_to)
        filter_parts.append(f'To: {date_to}')
    if size_filter:
        inventories = inventories.filter(egg_sizes=size_filter)
        filter_parts.append(f'Size: {dict(EggInventory.EGG_SIZE_CHOICES).get(size_filter, size_filter)}')

    rows = [
        [
            inventory.date_of_pick.strftime('%Y-%m-%d'),
            str(inventory.trays_count),
            inventory.get_egg_sizes_display(),
            f'₱{inventory.price_per_tray}',
            str(inventory.sales),
            str(inventory.remaining_stocks),
            f'₱{inventory.collectibles}',
        ]
        for inventory in inventories
    ]
    headers = ['Date', 'Trays', 'Sizes', 'Price/Tray', 'Sold', 'Remaining', 'Collectibles']
    filter_summary = ', '.join(filter_parts)
    if not filter_summary:
        filter_summary = 'No filters applied.'

    return _generate_pdf_response(
        'inventory_history.pdf',
        'Egg Inventory History',
        farmer.name,
        headers,
        rows,
        filter_summary,
    )


@login_required_farmer
def farmer_profile(request):
    """View and edit farmer profile."""
    farmer = get_current_farmer(request)

    if request.method == 'POST':
        # Handle photo upload
        if 'update_photo' in request.POST:
            if 'profile_photo' in request.FILES:
                # Delete old photo if exists
                if farmer.profile_photo:
                    farmer.profile_photo.delete()
                farmer.profile_photo = request.FILES['profile_photo']
                farmer.save()
                messages.success(request, 'Profile photo updated successfully!')
            else:
                messages.warning(request, 'Please select a photo to upload.')
            return redirect('farmer_profile')

        # Handle profile update
        elif 'update_profile' in request.POST:
            farmer.name = request.POST.get('name', farmer.name)
            farmer.email = request.POST.get('email', farmer.email)
            farmer.phone_number = request.POST.get('phone_number', '')
            farmer.date_of_birth = request.POST.get('date_of_birth') or None
            farmer.gender = request.POST.get('gender', '')
            farmer.farming_experience = request.POST.get('farming_experience') or None

            # Address fields
            farmer.address = request.POST.get('address', '')
            farmer.city = request.POST.get('city', '')
            farmer.province = request.POST.get('province', '')
            farmer.postal_code = request.POST.get('postal_code', '')

            # Farming fields
            farmer.farm_size = request.POST.get('farm_size') or None
            farmer.location = request.POST.get('location', '')
            farmer.veggies_planted = request.POST.get('veggies_planted', '')

            farmer.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('farmer_profile')

        # Handle photo removal
        elif 'remove_photo' in request.POST:
            if farmer.profile_photo:
                farmer.profile_photo.delete()
                farmer.profile_photo = None
                farmer.save()
                messages.success(request, 'Profile photo removed successfully!')
            return redirect('farmer_profile')

    total_records = farmer.egg_records.count()
    total_eggs = farmer.egg_records.aggregate(total_eggs=Sum('egg_count'))['total_eggs'] or 0
    premium_batches = farmer.egg_records.filter(egg_sizes='premium').count()
    last_production_record = farmer.egg_records.order_by('-production_date').first()
    last_production_date = last_production_record.production_date if last_production_record else None

    return render(request, 'main/profile.html', {
        'farmer': farmer,
        'total_records': total_records,
        'total_eggs': total_eggs,
        'premium_batches': premium_batches,
        'last_production_date': last_production_date,
    })
