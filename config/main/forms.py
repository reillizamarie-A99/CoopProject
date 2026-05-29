from django import forms
from .models import EggProduction, EggInventory


class EggProductionForm(forms.ModelForm):
    """Form for recording egg production."""

    production_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        label="Production Date"
    )

    class Meta:
        model = EggProduction
        fields = ['production_date', 'egg_count', 'batch_source', 'egg_sizes', 'notes']
        widgets = {
            'egg_count': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'placeholder': 'Number of eggs'
            }),
            'batch_source': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Optional batch identifier'
            }),
            'egg_sizes': forms.Select(attrs={
                'class': 'form-control'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional notes about the production'
            }),
        }
        labels = {
            'egg_count': 'Number of Eggs',
            'batch_source': 'Batch Source',
            'egg_sizes': 'Egg Sizes',
            'notes': 'Notes',
        }


class FarmerRegistrationForm(forms.Form):
    """Form for farmer registration."""

    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your full name'
        }),
        label="Full Name"
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        }),
        label="Email Address"
    )

    location = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'City, State (optional)'
        }),
        label="Location"
    )

    veggies_planted = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'List the vegetables you are currently growing (optional)'
        }),
        label="Vegetables Planted"
    )

    def clean_email(self):
        """Validate that the email is unique."""
        from .models import Farmer
        email = self.cleaned_data.get('email')
        if Farmer.objects.filter(email=email).exists():
            raise forms.ValidationError("A farmer with this email already exists.")
        return email


class EggInventoryForm(forms.ModelForm):
    """Form for recording egg inventory and sales details."""

    date_of_pick = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        label='Date of Pick'
    )

    class Meta:
        model = EggInventory
        fields = ['date_of_pick', 'trays_count', 'egg_sizes', 'price_per_tray', 'sales', 'remaining_stocks', 'collectibles', 'notes']
        widgets = {
            'trays_count': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'placeholder': 'Number of trays collected'
            }),
            'egg_sizes': forms.Select(attrs={
                'class': 'form-control'
            }),
            'price_per_tray': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'sales': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'remaining_stocks': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'collectibles': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional notes about inventory or sales'
            }),
        }
        labels = {
            'trays_count': 'Number of Trays',
            'egg_sizes': 'Egg Sizes',
            'price_per_tray': 'Price per Tray',
            'sales': 'Trays Sold',
            'remaining_stocks': 'Remaining Stocks',
            'collectibles': 'Collectibles',
            'notes': 'Notes',
        }
