from django.db import models
from django.core.validators import RegexValidator

# Create your models here.

class Farmer(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    # Profile photo
    profile_photo = models.ImageField(upload_to='farmer_photos/', blank=True, null=True)

    # Personal Information
    phone_regex = RegexValidator(regex=r'^\+?1?\d{9,15}$', message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed.")
    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=True, help_text="Enter phone number with country code")
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=20, choices=[
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say')
    ], blank=True)

    # Address Information
    address = models.TextField(blank=True, help_text="Full address")
    city = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)

    # Farming Information
    veggies_planted = models.TextField(help_text="List of vegetables planted", blank=True)
    farm_size = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Farm size in hectares")
    farming_experience = models.PositiveIntegerField(blank=True, null=True, help_text="Years of farming experience")

    # Additional fields
    location = models.CharField(max_length=100, blank=True)  # Keep for backward compatibility
    date_joined = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-date_joined']


class EggProduction(models.Model):
    EGG_SIZE_CHOICES = [
       ('below_pewee', 'Below Pewee'),
        ('pewee', 'Pewee'),
        ('small', 'Small'),
        ('medium', 'Medium'),
        ('large', 'Large'),
        ('extra_large', 'Extra Large'),
        ('jumbo', 'Jumbo'),
        ('reject', 'Reject')
    ]

    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='egg_records')
    production_date = models.DateField()
    egg_count = models.PositiveIntegerField()
    batch_source = models.CharField(max_length=150, blank=True, help_text='Optional batch or coop identifier')
    egg_sizes = models.CharField(max_length=20, choices=EGG_SIZE_CHOICES, default='medium')
    notes = models.TextField(blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.farmer.name} - {self.production_date} ({self.egg_count} eggs)"

    class Meta:
        ordering = ['-production_date', '-recorded_at']
        verbose_name = 'Egg Production Record'
        verbose_name_plural = 'Egg Production Records'


class EggInventory(models.Model):
    EGG_SIZE_CHOICES = [
        ('below_pewee', 'Below Pewee'),
        ('pewee', 'Pewee'),
        ('small', 'Small'),
        ('medium', 'Medium'),
        ('large', 'Large'),
        ('extra_large', 'Extra Large'),
        ('jumbo', 'Jumbo'),
        ('reject', 'Reject')
    ]

    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='inventory_records', null=True, blank=True)
    date_of_pick = models.DateField(help_text="Date when eggs were collected")
    trays_count = models.PositiveIntegerField(help_text="Number of trays collected")
    egg_sizes = models.CharField(max_length=20, choices=EGG_SIZE_CHOICES, default='medium', help_text="Sizes of eggs in the batch")
    price_per_tray = models.DecimalField(max_digits=8, decimal_places=2, help_text="Price per tray in currency")
    sales = models.PositiveIntegerField(default=0, help_text="Number of trays sold")
    remaining_stocks = models.PositiveIntegerField(default=0, help_text="Number of trays remaining in stock")
    collectibles = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Amount still to be collected from sales")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Total amount (calculated as trays_count * price_per_tray)")
    notes = models.TextField(blank=True, help_text="Additional notes")
    recorded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Auto-calculate total_amount if not provided
        if self.total_amount is None:
            self.total_amount = self.trays_count * self.price_per_tray
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Egg Inventory - {self.date_of_pick} ({self.trays_count} trays)"

    class Meta:
        ordering = ['-date_of_pick', '-recorded_at']
        verbose_name = 'Egg Inventory'
        verbose_name_plural = 'Egg Inventory'
