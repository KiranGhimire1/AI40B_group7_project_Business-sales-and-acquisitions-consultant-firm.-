
const API_URL = "/api/watchlist";

let deals = [];

const page = document.querySelector(".watchlist-page");
const csrfToken = page.dataset.csrf;

const dealList = document.getElementById("dealList");
const searchInput = document.getElementById("dealSearch");
const stageFilter = document.getElementById("stageFilter");
const resultsCount = document.getElementById("resultsCount");
const emptyState = document.getElementById("emptyState");

const totalDeals = document.getElementById("totalDeals");
const ongoingDeals = document.getElementById("ongoingDeals");
const completedDeals = document.getElementById("completedDeals");
const cancelledDeals = document.getElementById("cancelledDeals");

const addDealSection = document.getElementById("addDealSection");
const addDealForm = document.getElementById("addDealForm");
const addDealMessage = document.getElementById("addDealMessage");

const dialog = document.getElementById("dealDialog");

// ========================================
// FORMAT VALUE
// ========================================

function formatValue(value) {
    return "Rs. " + Number(value).toLocaleString("en-IN");
}

// ========================================
// LOAD DEALS FROM DATABASE
// ========================================

async function loadDeals() {
    try {
        const response = await fetch(API_URL);

        if (response.status === 401) {
            dealList.textContent = "Please log in to view your watchlist.";
            return;
        }

        if (response.status === 403) {
            dealList.textContent = "Buyer accounts only.";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load deals.");
        }

        const data = await response.json();
        deals = data.deals;

        updateStatistics();
        filterDeals();

    } catch (error) {
        console.error(error);
        dealList.textContent = "Unable to load deals. Please refresh.";
    }
}

// ========================================
// STATISTICS
// ========================================

function updateStatistics() {
    totalDeals.textContent = deals.length;

    ongoingDeals.textContent = deals.filter(deal =>
        !["Completed", "Cancelled"].includes(deal.stage)
    ).length;

    completedDeals.textContent =
        deals.filter(deal => deal.stage === "Completed").length;

    cancelledDeals.textContent =
        deals.filter(deal => deal.stage === "Cancelled").length;
}

// ========================================
// DISPLAY DEALS
// ========================================

function displayDeals(filteredDeals) {
    dealList.replaceChildren();

    resultsCount.textContent =
        `Showing ${filteredDeals.length} deals`;

    emptyState.hidden = filteredDeals.length !== 0;

    filteredDeals.forEach(deal => {
        const card = document.createElement("article");
        card.className = "deal-card";

        const details = document.createElement("div");

        const heading = document.createElement("h3");
        heading.textContent = deal.business_name;

        const category = document.createElement("p");
        category.textContent =
            `Category: ${deal.category || "Not specified"}`;

        const value = document.createElement("p");
        value.textContent =
            `Estimated value: ${formatValue(deal.estimated_value)}`;

        const stage = document.createElement("span");
        stage.className = "deal-stage";
        stage.textContent = deal.stage;

        details.append(heading, category, value, stage);

        const actions = document.createElement("div");
        actions.className = "deal-actions";

        const viewButton = document.createElement("button");
        viewButton.type = "button";
        viewButton.textContent = "View details";

        viewButton.addEventListener("click", () => {
            openDealDetails(deal);
        });

        actions.appendChild(viewButton);
        card.append(details, actions);
        dealList.appendChild(card);
    });
}

// ========================================
// SEARCH AND FILTER
// ========================================

function filterDeals() {
    const searchTerm = searchInput.value.toLowerCase();
    const selectedStage = stageFilter.value;

    const filteredDeals = deals.filter(deal => {
        const matchesSearch =
            deal.business_name.toLowerCase().includes(searchTerm) ||
            (deal.category || "").toLowerCase().includes(searchTerm);

        const matchesStage =
            selectedStage === "all" ||
            deal.stage === selectedStage;

        return matchesSearch && matchesStage;
    });

    displayDeals(filteredDeals);
}

// ========================================
// ADD DEAL FORM
// ========================================

document.getElementById("showAddDeal").addEventListener("click", () => {
    addDealSection.hidden = false;
    addDealMessage.textContent = "";
    document.getElementById("businessName").focus();
});

document.getElementById("cancelAddDeal").addEventListener("click", () => {
    addDealSection.hidden = true;
    addDealForm.reset();
    addDealMessage.textContent = "";
});

addDealForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const saveButton = document.getElementById("saveDealButton");
    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    const newDeal = {
        business_name: document.getElementById("businessName").value.trim(),
        category: document.getElementById("businessCategory").value.trim(),
        estimated_value: Number(document.getElementById("estimatedValue").value),
        stage: document.getElementById("dealStage").value,
        notes: document.getElementById("dealNotes").value.trim()
    };

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            },
            body: JSON.stringify(newDeal)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Could not save deal.");
        }

        addDealForm.reset();
        addDealSection.hidden = true;

        await loadDeals();

        addDealMessage.textContent = "Deal saved successfully!";

    } catch (error) {
        addDealMessage.textContent = error.message;
    } finally {
        saveButton.disabled = false;
        saveButton.textContent = "Save Deal";
    }
});

// ========================================
// DEAL DETAILS
// ========================================

function openDealDetails(deal) {
    document.getElementById("dialogBusinessName").textContent =
        deal.business_name;

    const content = document.getElementById("dialogContent");
    content.replaceChildren();

    [
        `Category: ${deal.category || "Not specified"}`,
        `Estimated value: ${formatValue(deal.estimated_value)}`,
        `Current stage: ${deal.stage}`,
        `Notes: ${deal.notes || "No notes"}`
    ].forEach(item => {
        const paragraph = document.createElement("p");
        paragraph.textContent = item;
        content.appendChild(paragraph);
    });

    dialog.showModal();
}

// ========================================
// EVENT LISTENERS
// ========================================

searchInput.addEventListener("input", filterDeals);
stageFilter.addEventListener("change", filterDeals);

document.getElementById("clearFilters").addEventListener("click", () => {
    searchInput.value = "";
    stageFilter.value = "all";
    filterDeals();
});

document.getElementById("closeDialog").addEventListener("click", () => {
    dialog.close();
});

// ========================================
// INITIALIZE
// ========================================

loadDeals();
