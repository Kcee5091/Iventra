from django.shortcuts import render, redirect, get_object_or_404
from .models import User, Inventory, ProductVariant, Sales
from .forms import (
    RecordSaleForm, RegisterForm, LoginForm,
    IventoryForm, ProductVariantForm, MakeSale, editForm
)
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.http import JsonResponse
from django.db import transaction
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db.models import F, Sum, Count, Min, Max, Q, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.core.paginator import Paginator
from django.template.loader import render_to_string


# Create your views here.
@login_required
def index(request):
    products = Inventory.objects.filter(
        is_active=True,
        owner=request.user
    )

    variants = ProductVariant.objects.filter(
        product__owner=request.user,
        product__is_active=True
    )

    history = Sales.objects.filter(
        variant__product__owner=request.user
    ).select_related(
        "variant",
        "variant__product"
    ).order_by("-created_at")

    history_paginator = Paginator(history, 10)
    history_page = history_paginator.get_page(1)

    low_stock = variants.filter(
        quantity__lte=F("is_low_stock")
    ).count()

    total_product = products.count()

    summary = variants.aggregate(
        total_units=Sum("quantity"),
        inventory_value=Sum(F("quantity") * F("price"))
    )

    total_stocks = summary["total_units"] or 0

    today = timezone.localdate()

    today_sales_queryset = history.filter(
        created_at__date=today
    )

    today_revenue = today_sales_queryset.aggregate(
        total=Sum(F("quantity") * F("price_per_item"))
    )["total"] or 0

    today_sales = today_sales_queryset.count()

    recent_sales = history[:5]

    return render(request, "stockup/index.html", {
        "history": history_page,
        "low_stock": low_stock,
        "total_product": total_product,
        "total_stocks": total_stocks,
        "today_revenue": today_revenue,
        "today_sales": today_sales,
        "recent_sales": recent_sales,
    })



@login_required
def load_more_sales(request):
    history = Sales.objects.filter(
        variant__product__owner=request.user
    ).order_by("-created_at")

    paginator = Paginator(history, 10)
    page_number = request.GET.get("page", 2)
    page_obj = paginator.get_page(page_number)

    html = render_to_string(
        "stockup/markup/sale_history_rows.html",
        {"sales": page_obj},
        request=request
    )

    return JsonResponse({
        "html": html,
        "has_next": page_obj.has_next()
    })








@login_required
def NewIventory(request):
    if request.method == "POST":
        product_form = IventoryForm(request.POST)
        variant_form = ProductVariantForm(request.POST)

        if product_form.is_valid() and variant_form.is_valid():
            with transaction.atomic():
                product = product_form.save(commit=False)
                product.owner = request.user
                product.save()

                variant = variant_form.save(commit=False)
                variant.product = product
                variant.save()

            messages.success(request, "Product added successfully.")
            return redirect("details", product_id=product.id)

    else:
        product_form = IventoryForm()
        variant_form = ProductVariantForm()

    return render(
        request,
        "stockup/create.html",
        {
            "form": product_form,
            "variant_form": variant_form
        }
    )



@login_required
def IventoryDetails(request, product_id):
    product = get_object_or_404(
        Inventory,
        pk=product_id,
        owner=request.user
    )

    variants = product.variants.all().order_by("size", "colour")

    variant_form = ProductVariantForm()

    if request.method == "POST":
        variant_id = request.POST.get("variant_id")

        if variant_id:
            variant = get_object_or_404(
                ProductVariant,
                pk=variant_id,
                product=product
            )
            variant_form = ProductVariantForm(
                request.POST,
                instance=variant
            )
        else:
            variant_form = ProductVariantForm(request.POST)

        if variant_form.is_valid():
            with transaction.atomic():
                variant = variant_form.save(commit=False)
                variant.product = product
                variant.save()

            messages.success(
                request,
                "Variant updated successfully."
                if variant_id else "Variant added successfully."
            )

            return redirect("details", product_id=product.id)

    form1 = MakeSale(product=product)
    form2 = editForm(instance=product)

    sales = Sales.objects.filter(
        variant__product=product
    ).select_related(
        "variant",
        "variant__product"
    ).order_by("-created_at")[:5]

    stock_summary = variants.aggregate(
        total_quantity=Sum("quantity")
    )

    total_quantity = stock_summary["total_quantity"] or 0

    low_stock = variants.filter(
        quantity__lte=F("is_low_stock")
    ).exists()

    return render(request, "stockup/details.html", {
        "product": product,
        "variants": variants,
        "total_quantity": total_quantity,
        "form1": form1,
        "form2": form2,
        "variant_form": variant_form,
        "sales": sales,
        "low_stock": low_stock,
    })



@require_POST
@login_required
def sale_view(request, product_id):
    product = get_object_or_404(
        Inventory,
        pk=product_id,
        is_active=True,
        owner=request.user
    )

    form = MakeSale(request.POST, product=product)

    if form.is_valid():
        sale_quantity = form.cleaned_data["quantity"]
        selected_variant = form.cleaned_data["variant"]

        with transaction.atomic():
            variant = ProductVariant.objects.select_for_update().get(
                pk=selected_variant.pk,
                product=product
            )

            if sale_quantity > variant.quantity:
                form.add_error(
                    "quantity",
                    f"Only {variant.quantity} units available for "
                    f"{variant.size or 'this variation'} "
                    f"{variant.colour or ''}."
                )
            else:
                sale = form.save(commit=False)
                sale.variant = variant
                sale.price_per_item = variant.price
                sale.total_amount = variant.price * sale_quantity
                sale.save()

                variant.quantity -= sale_quantity
                variant.save(update_fields=["quantity", "updated_at"])

                messages.success(request, "Sale recorded successfully.")

                return redirect("details", product_id=product.id)

    variants = product.variants.all()

    total_quantity = variants.aggregate(
        total=Sum("quantity")
    )["total"] or 0

    low_stock = variants.filter(
        quantity__lte=F("is_low_stock")
    ).exists()

    form2 = editForm(instance=product)

    sales = Sales.objects.filter(
        variant__product=product
    ).order_by("-created_at")[:5]

    return render(
        request,
        "stockup/details.html",
        {
            "product": product,
            "variants": variants,
            "total_quantity": total_quantity,
            "form1": form,
            "form2": form2,
            "sales": sales,
            "low_stock": low_stock,
        }
    ) 



   
@require_POST
@login_required
def editIventory(request, product_id):
    product = get_object_or_404(
        Inventory,
        pk=product_id,
        is_active=True,
        owner=request.user
    )

    form = editForm(request.POST, instance=product)

    if form.is_valid():
        form.save()
        messages.success(request, "Product updated successfully.")
    else:
        for error in form.errors.values():
            for message in error:
                messages.error(request, message)

    return redirect("details", product_id=product.id)



@login_required
def product_list(request):
    products = Inventory.objects.filter(
        owner=request.user,
        is_active=True
    ).annotate(
        total_quantity=Coalesce(
            Sum("variants__quantity"),
            Value(0)
        ),
        variant_count=Count("variants", distinct=True),
        low_stock_variants=Count(
            "variants",
            filter=Q(
                variants__quantity__lte=F("variants__is_low_stock")
            ),
            distinct=True
        ),
        min_variant_price=Min("variants__price"),
        max_variant_price=Max("variants__price")
    ).order_by("-created_at")

    variants = ProductVariant.objects.filter(
        product__owner=request.user,
        product__is_active=True
    )

    total_product = products.count()

    summary = variants.aggregate(
        total_units=Sum("quantity"),
        inventory_value=Sum(F("quantity") * F("price"))
    )

    in_stock = products.filter(
        total_quantity__gt=0,
        low_stock_variants=0
    ).count()

    low_stock = products.filter(
        total_quantity__gt=0,
        low_stock_variants__gt=0
    ).count()

    out_of_stock = products.filter(
        total_quantity=0
    ).count()

    return render(request, "stockup/products.html", {
        "products": products,
        "in_stock": in_stock,
        "out_of_stock": out_of_stock,
        "total_product": total_product,
        "total_stocks": summary["total_units"] or 0,
        "inventory_value": summary["inventory_value"] or 0,
        "low_stock": low_stock,
    })



@login_required
def deleteIventory(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(
            Inventory, pk=product_id, owner=request.user
        )
        product.is_active = False
        product.save(update_fields=["is_active"])

        messages.success(request, "Product deactivated successfully.")
        return redirect("index")

    return redirect("index")



@login_required
def low_stockView(request):
    variants = ProductVariant.objects.filter(
        product__owner=request.user,
        product__is_active=True,
        quantity__lte=F("is_low_stock")
    ).select_related("product").order_by("-updated_at")

    out_of_stock = variants.filter(quantity=0).count()
    low_stock_count = variants.filter(quantity__gt=0).count()

    return render(request, "stockup/lowstock.html", {
        "variants": variants,
        "out_of_stock": out_of_stock,
        "low_stock": low_stock_count,
        "total_low_stock": variants.count()
    })



@login_required
def record_sale(request):
    if request.method == "POST":
        form = RecordSaleForm(request.POST, user=request.user)

        if form.is_valid():
            quantity = form.cleaned_data["quantity"]
            selected_variant = form.cleaned_data["variant"]

            with transaction.atomic():
                variant = ProductVariant.objects.select_for_update().get(
                    pk=selected_variant.pk,
                    product__owner=request.user,
                    product__is_active=True
                )

                if quantity > variant.quantity:
                    form.add_error(
                        "quantity",
                        f"Only {variant.quantity} units are available."
                    )
                else:
                    sale = form.save(commit=False)
                    sale.variant = variant
                    sale.price_per_item = variant.price
                    sale.total_amount = variant.price * quantity
                    sale.save()

                    variant.quantity -= quantity
                    variant.save(update_fields=["quantity", "updated_at"])

                    messages.success(request, "Sale recorded successfully.")
                    return redirect("index")

    else:
        form = RecordSaleForm(user=request.user)

    return render(request, "stockup/record_sale.html", {
        "form": form
    })




def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = RegisterForm()
    return render(request, "stockup/register.html", {"form": form})    


def loginView(request):
    if request.method =="POST":
        form = LoginForm(request, data=request.POST)  
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)   
            return redirect("index")

    else:
        form = LoginForm(  )

    return render(request, "stockup/login.html", {"form": form})  


def guest_login(request):
    if request.method == "POST":
        user = User.objects.get(username="iventra_demo")
        auth_login(request, user)
        return redirect("index")

    return redirect("login")



def logoutView(request):
    auth_logout(request)
    return redirect("login")