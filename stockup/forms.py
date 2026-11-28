from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User, Inventory, ProductVariant, Sales


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["business_name", "email", "username"]


class LoginForm(AuthenticationForm):
    pass


class IventoryForm(forms.ModelForm):
    class Meta:
        model = Inventory
        fields = ["product_name", "category"]

        widgets = {
            "product_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Nike Training Jersey"
            }),
            "category": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Sportswear"
            }),
        }


class ProductVariantForm(forms.ModelForm):
    class Meta:
        model = ProductVariant
        fields = [
            "sku",
            "size",
            "colour",
            "quantity",
            "price",
            "is_low_stock"
        ]

        widgets = {
            "sku": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Optional product SKU"
            }),
            "size": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Medium"
            }),
            "colour": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Black"
            }),
            "quantity": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0"
            }),
            "price": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01"
            }),
            "is_low_stock": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "placeholder": "e.g. 5"
            }),
        }

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return price


class editForm(forms.ModelForm):
    class Meta:
        model = Inventory
        fields = ["product_name", "category"]


# Sale from an individual product's details page
class MakeSale(forms.ModelForm):
    variant = forms.ModelChoiceField(
        queryset=ProductVariant.objects.none(),
        empty_label="Select size / colour"
    )

    class Meta:
        model = Sales
        fields = ["variant", "quantity"]

    def __init__(self, *args, product=None, **kwargs):
        super().__init__(*args, **kwargs)

        if product:
            self.fields["variant"].queryset = product.variants.all()

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]

        if quantity < 1:
            raise forms.ValidationError(
                "Sale quantity must be at least 1."
            )

        return quantity


# Sale from the general sales page
class RecordSaleForm(forms.ModelForm):
    variant = forms.ModelChoiceField(
        queryset=ProductVariant.objects.none(),
        empty_label="Select product variation"
    )

    class Meta:
        model = Sales
        fields = ["variant", "quantity"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        if user:
            self.fields["variant"].queryset = (
                ProductVariant.objects.filter(
                    product__owner=user,
                    product__is_active=True
                ).select_related("product")
            )

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if quantity < 1:
            raise forms.ValidationError(
                "Sale quantity must be at least 1."
            )
        return quantity