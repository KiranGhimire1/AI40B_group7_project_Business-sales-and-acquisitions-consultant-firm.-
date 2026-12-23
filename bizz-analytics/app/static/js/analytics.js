(() => {
    "use strict";

    const page = document.getElementById("analyticsPage");

    if (!page) return;

    const apiUrl = page.dataset.apiUrl;
    const form = document.getElementById("analyticsFilterForm");
    const message = document.getElementById("analyticsMessage");

    const elements = {
        totalViews: document.getElementById("totalViews"),
        totalInquiries: document.getElementById("totalInquiries"),
        conversionRate: document.getElementById("conversionRate"),
        listingTable: document.getElementById("listingTableBody"),
        listingCount: document.getElementById("listingCount"),
        lastUpdated: document.getElementById("lastUpdated"),
        listingFilter: document.getElementById("listingFilter"),
        consultantFilter: document.getElementById("consultantFilter"),
        resetButton: document.getElementById("resetAnalytics")
    };

    const numberFormat = new Intl.NumberFormat();

    let activityChart = null;
    let listingChart = null;
    let refreshing = false;

    function showMessage(text) {
        message.textContent = text || "";
    }

    function readFilters() {
        const params = new URLSearchParams();

        new FormData(form).forEach((value, key) => {
            if (value !== "") {
                params.set(key, value);
            }
        });

        return params;
    }

    function formatNumber(value) {
        return numberFormat.format(Number(value) || 0);
    }

    function formatDate(value) {
        const date = new Date(`${value}T00:00:00`);

        return date.toLocaleDateString(undefined, {
            day: "numeric",
            month: "short"
        });
    }

    function updateSummary(summary) {
        elements.totalViews.textContent =
            formatNumber(summary.total_views);

        elements.totalInquiries.textContent =
            formatNumber(summary.total_inquiries);

        elements.conversionRate.textContent =
            `${Number(summary.conversion_rate || 0).toFixed(2)}%`;
    }

    function updateListingOptions(listings, selectedId) {
        if (!elements.listingFilter) return;

        const select = elements.listingFilter;
        const previousValue = String(selectedId ?? "");

        select.replaceChildren();

        const allOption = document.createElement("option");
        allOption.value = "";
        allOption.textContent = "All listings";
        select.appendChild(allOption);

        listings.forEach((listing) => {
            const option = document.createElement("option");

            option.value = String(listing.id);
            option.textContent = listing.business_name;

            select.appendChild(option);
        });

        if (
            [...select.options].some(
                option => option.value === previousValue
            )
        ) {
            select.value = previousValue;
        } else {
            select.value = "";
        }
    }

    function updateTable(listings) {
        const fragment = document.createDocumentFragment();

        if (!listings.length) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 4;
            cell.className = "analytics-empty";
            cell.textContent =
                "No listing activity is available for this period.";

            row.appendChild(cell);
            fragment.appendChild(row);
        } else {
            listings.forEach((listing) => {
                const row = document.createElement("tr");

                const values = [
                    listing.business_name,
                    formatNumber(listing.views),
                    formatNumber(listing.inquiries),
                    `${Number(listing.conversion_rate || 0).toFixed(2)}%`
                ];

                values.forEach((value) => {
                    const cell = document.createElement("td");
                    cell.textContent = value;
                    row.appendChild(cell);
                });

                fragment.appendChild(row);
            });
        }

        elements.listingTable.replaceChildren(fragment);

        elements.listingCount.textContent =
            `${listings.length} listings`;
    }

    function updateActivityChart(trends) {
        const labels = trends.map(item => formatDate(item.date));
        const views = trends.map(item => item.views);
        const inquiries = trends.map(item => item.inquiries);

        if (!window.Chart) return;

        if (!activityChart) {
            activityChart = new Chart(
                document.getElementById("activityChart"),
                {
                    type: "line",
                    data: {
                        labels,
                        datasets: [
                            {
                                label: "Listing views",
                                data: views,
                                borderColor: "#168765",
                                backgroundColor: "#16876520",
                                tension: 0.35,
                                fill: true
                            },
                            {
                                label: "Inquiries",
                                data: inquiries,
                                borderColor: "#e29b43",
                                backgroundColor: "#e29b4320",
                                tension: 0.35,
                                fill: true
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        interaction: {
                            intersect: false,
                            mode: "index"
                        },
                        plugins: {
                            legend: {
                                position: "bottom"
                            }
                        },
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: {
                                    precision: 0
                                }
                            }
                        }
                    }
                }
            );

            return;
        }

        activityChart.data.labels = labels;
        activityChart.data.datasets[0].data = views;
        activityChart.data.datasets[1].data = inquiries;

        activityChart.update("none");
    }

    function updateListingChart(listings) {
        const labels = listings.map(item => item.business_name);
        const views = listings.map(item => item.views);
        const inquiries = listings.map(item => item.inquiries);

        if (!window.Chart) return;

        if (!listingChart) {
            listingChart = new Chart(
                document.getElementById("listingChart"),
                {
                    type: "bar",
                    data: {
                        labels,
                        datasets: [
                            {
                                label: "Views",
                                data: views,
                                backgroundColor: "#168765",
                                borderRadius: 5
                            },
                            {
                                label: "Inquiries",
                                data: inquiries,
                                backgroundColor: "#e29b43",
                                borderRadius: 5
                            }
                        ]
                    },
                    options: {
                        indexAxis: "y",
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: "bottom"
                            }
                        },
                        scales: {
                            x: {
                                beginAtZero: true,
                                ticks: {
                                    precision: 0
                                }
                            }
                        }
                    }
                }
            );

            return;
        }

        listingChart.data.labels = labels;
        listingChart.data.datasets[0].data = views;
        listingChart.data.datasets[1].data = inquiries;

        listingChart.update("none");
    }

    async function refresh() {
        if (refreshing) return;

        refreshing = true;

        try {
            const params = readFilters();
            const separator = apiUrl.includes("?") ? "&" : "?";
            const response = await fetch(
                `${apiUrl}${separator}${params.toString()}`,
                {
                    method: "GET",
                    headers: {
                        "Accept": "application/json"
                    },
                    cache: "no-store"
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || "Unable to load analytics."
                );
            }

            updateSummary(data.summary);

            updateListingOptions(
                data.available_listings,
                data.filters.listing_id
            );

            updateTable(data.listings);
            updateActivityChart(data.trends);
            updateListingChart(data.listings);

            elements.lastUpdated.textContent =
                `Last updated: ${new Date().toLocaleTimeString()}`;

            showMessage("");
        } catch (error) {
            showMessage(error.message || "Unable to refresh analytics.");
        } finally {
            refreshing = false;
        }
    }

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        refresh();
    });

    form.addEventListener("reset", () => {
        window.setTimeout(refresh, 0);
    });

    if (elements.consultantFilter && elements.listingFilter) {
        elements.consultantFilter.addEventListener("change", () => {
            elements.listingFilter.value = "";
        });
    }

    refresh();

    window.setInterval(() => {
        if (!document.hidden) {
            refresh();
        }
    }, 30000);
})();