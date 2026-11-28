const searchInput = document.getElementById("product-search");
const filterButtons = document.querySelectorAll(".filter-btn");
const variantRows = document.querySelectorAll(".product-row");
const emptySearch = document.getElementById("empty-search");

let activeFilter = "all";

function filterVariants() {
    const searchTerm = searchInput.value.toLowerCase().trim();
    let visibleCount = 0;

    variantRows.forEach(row => {
        const variantName = row.dataset.name;
        const variantStatus = row.dataset.status;

        const matchesSearch = variantName.includes(searchTerm);

        const matchesFilter =
            activeFilter === "all" ||
            activeFilter === variantStatus;

        const visible = matchesSearch && matchesFilter;

        row.classList.toggle("d-none", !visible);

        if (visible) {
            visibleCount++;
        }
    });

    if (emptySearch) {
        emptySearch.classList.toggle("d-none", visibleCount !== 0);
    }
}

if (searchInput) {
    searchInput.addEventListener("input", filterVariants);
}

filterButtons.forEach(button => {
    button.addEventListener("click", () => {
        filterButtons.forEach(btn => btn.classList.remove("active"));

        button.classList.add("active");
        activeFilter = button.dataset.filter;

        filterVariants();
    });
});