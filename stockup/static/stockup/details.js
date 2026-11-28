// RECORD SALE
const showSale = document.getElementById("show-sale-form");
const saleContainer = document.getElementById("sale-form-container");
const cancelSale = document.getElementById("cancel-sale");

showSale.addEventListener("click", () => {
    saleContainer.classList.remove("d-none");
    showSale.classList.add("d-none");
});

cancelSale.addEventListener("click", () => {
    saleContainer.classList.add("d-none");
    showSale.classList.remove("d-none");
});


// EDIT PRODUCT
const showEdit = document.getElementById("show-edit-form");
const editContainer = document.getElementById("edit-form-container");
const cancelEdit = document.getElementById("cancel-edit");

showEdit.addEventListener("click", () => {
    editContainer.classList.remove("d-none");
    showEdit.classList.add("d-none");
});

cancelEdit.addEventListener("click", () => {
    editContainer.classList.add("d-none");
    showEdit.classList.remove("d-none");
});


// PRESERVE FORMS WHEN VALIDATION ERRORS OCCUR
if (saleContainer.dataset.hasErrors === "true") {
    saleContainer.classList.remove("d-none");
    showSale.classList.add("d-none");
}

if (editContainer.dataset.hasErrors === "true") {
    editContainer.classList.remove("d-none");
    showEdit.classList.add("d-none");
}


// EDIT PRODUCT VARIANT
const variantForm = document.getElementById("variant-form");
const variantId = document.getElementById("variant-id");
const variantTitle = document.getElementById("variant-form-title");
const variantSubmit = document.getElementById("variant-submit");
const cancelVariantEdit = document.getElementById("cancel-variant-edit");

const variantFields = {
    sku: variantForm.elements.namedItem("sku"),
    size: variantForm.elements.namedItem("size"),
    colour: variantForm.elements.namedItem("colour"),
    quantity: variantForm.elements.namedItem("quantity"),
    price: variantForm.elements.namedItem("price"),
    is_low_stock: variantForm.elements.namedItem("is_low_stock")
};


// Populate form when an Edit button is clicked
document.querySelectorAll(".edit-variant").forEach(button => {

    button.addEventListener("click", () => {

        variantId.value = button.dataset.variantId;

        variantFields.sku.value = button.dataset.sku;
        variantFields.size.value = button.dataset.size;
        variantFields.colour.value = button.dataset.colour;
        variantFields.quantity.value = button.dataset.quantity;
        variantFields.price.value = button.dataset.price;
        variantFields.is_low_stock.value = button.dataset.threshold;

        variantTitle.textContent = "Edit Variant";
        variantSubmit.innerHTML = '<i class="bi bi-check-lg me-2"></i>Update Variant';

        cancelVariantEdit.classList.remove("d-none");

        variantForm.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });

    });

});


// Cancel variant editing
cancelVariantEdit.addEventListener("click", () => {

    variantForm.reset();
    variantId.value = "";

    variantTitle.textContent = "Add Variant";
    variantSubmit.innerHTML = '<i class="bi bi-plus-lg me-2"></i>Add Variant';

    cancelVariantEdit.classList.add("d-none");

});


// Preserve edit mode if the submitted variant form has errors
if (variantId.value) {
    variantTitle.textContent = "Edit Variant";
    variantSubmit.innerHTML = '<i class="bi bi-check-lg me-2"></i>Update Variant';
    cancelVariantEdit.classList.remove("d-none");
}