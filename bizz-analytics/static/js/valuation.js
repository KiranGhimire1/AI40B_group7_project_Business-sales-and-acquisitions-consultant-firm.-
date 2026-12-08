
document.addEventListener("DOMContentLoaded", () => {
    const page = document.querySelector(".valuation-page");

    if (!page) return;

    const csrfToken = page.dataset.csrf;

    const getInputData = () => ({
        business_name: document.getElementById("businessName").value.trim(),
        industry: document.getElementById("industry").value,
        annual_revenue: document.getElementById("annualRevenue").value,
        annual_profit: document.getElementById("annualProfit").value,
        total_assets: document.getElementById("totalAssets").value,
        total_liabilities: document.getElementById("totalLiabilities").value
    });

    const formatMoney = (amount) => {
        return "NPR " + Number(amount).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    };

    let currentValuation = null;
    let valuationChart = null;

    const message = document.getElementById("valuationMessage");
    const results = document.getElementById("valuationResults");
    const saveMessage = document.getElementById("saveMessage");
    const saveButton = document.getElementById("saveValuation");
    const downloadButton = document.getElementById("downloadValuation");

    // CREATE OR UPDATE VALUATION GRAPH
    function updateValuationChart(result) {
        const canvas = document.getElementById("valuationChart");

        if (!canvas || typeof Chart === "undefined") {
            console.error("Chart.js or valuationChart canvas was not found.");
            return;
        }

        const chartData = [
            Number(result.revenue_value),
            Number(result.profit_value),
            Number(result.asset_value)
        ];

        if (valuationChart) {
            valuationChart.data.datasets[0].data = chartData;
            valuationChart.update();
            return;
        }

        valuationChart = new Chart(canvas, {
            type: "bar",

            data: {
                labels: [
                    "Revenue-based",
                    "Profit-based",
                    "Net assets"
                ],

                datasets: [{
                    label: "Estimated value (NPR)",
                    data: chartData,
                    backgroundColor: [
                        "#4776e6",
                        "#21a179",
                        "#e5a33d"
                    ],
                    borderRadius: 8,
                    maxBarThickness: 75
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return formatMoney(context.raw);
                            }
                        }
                    }
                },

                scales: {
                    y: {
                        beginAtZero: true,

                        ticks: {
                            callback: function(value) {
                                return "NPR " +
                                    Number(value).toLocaleString("en-IN");
                            }
                        },

                        grid: {
                            color: "#eeeeee"
                        }
                    },

                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    // CALCULATE VALUATION
    document.getElementById("calculateValuation").addEventListener("click", async () => {
        const data = getInputData();

        if (!data.business_name || !data.industry) {
            message.textContent = "Please enter the business name and select an industry.";
            return;
        }

        const amountFields = [
            "annual_revenue",
            "annual_profit",
            "total_assets",
            "total_liabilities"
        ];

        if (amountFields.some(field =>
            data[field] === "" || !Number.isFinite(Number(data[field]))
        )) {
            message.textContent = "Please enter valid numbers in all financial fields.";
            return;
        }

        message.textContent = "Calculating valuation...";
        currentValuation = null;
        saveButton.disabled = true;
        downloadButton.disabled = true;
        results.hidden = true;

        try {
            const response = await fetch("/api/valuation/calculate", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRF-Token": csrfToken
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Unable to calculate valuation.");
            }

            currentValuation = result;

            document.getElementById("resultBusinessName").textContent =
                result.business_name;

            document.getElementById("estimatedValue").textContent =
                formatMoney(result.estimated_value);

            document.getElementById("revenueValue").textContent =
                formatMoney(result.revenue_value);

            document.getElementById("revenueMultiple").textContent =
                `Revenue multiple: ${result.revenue_multiple}x`;

            document.getElementById("profitValue").textContent =
                formatMoney(result.profit_value);

            document.getElementById("profitMultiple").textContent =
                `Profit multiple: ${result.profit_multiple}x`;

            document.getElementById("assetValue").textContent =
                formatMoney(result.asset_value);

            document.getElementById("valuationMethod").textContent =
                `Selected valuation method: ${result.valuation_method.replace("_", " ")}`;

            document.getElementById("valuationAssumptions").textContent =
                result.assumptions;

            results.hidden = false;

            // Update graph after showing the results section.
            updateValuationChart(result);

            saveButton.disabled = false;
            message.textContent = "Valuation calculated successfully!";
            saveMessage.textContent = "";

        } catch (error) {
            message.textContent = error.message;
        }
    });

    // SAVE VALUATION
    saveButton.addEventListener("click", async () => {
        if (!currentValuation) return;

        saveButton.disabled = true;
        saveMessage.textContent = "Saving valuation...";

        try {
            const response = await fetch("/api/valuations", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRF-Token": csrfToken
                },
                body: JSON.stringify(getInputData())
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Unable to save valuation.");
            }

            currentValuation.id = result.id;
            downloadButton.disabled = false;
            saveMessage.textContent = "Valuation saved successfully!";

            loadSavedValuations();

        } catch (error) {
            saveMessage.textContent = error.message;
        } finally {
            saveButton.disabled = false;
        }
    });

    // DOWNLOAD CURRENT VALUATION
    downloadButton.addEventListener("click", () => {
        if (!currentValuation || !currentValuation.id) return;

        window.location.href =
            `/api/valuations/${currentValuation.id}/download`;
    });

    // LOAD SAVED VALUATIONS
    async function loadSavedValuations() {
        const container = document.getElementById("savedValuations");

        try {
            const response = await fetch("/api/valuations");
            const valuations = await response.json();

            if (!response.ok) {
                throw new Error(valuations.error || "Unable to load saved valuations.");
            }

            container.replaceChildren();

            if (valuations.length === 0) {
                container.textContent = "You have no saved valuations yet.";
                return;
            }

            valuations.forEach(valuation => {
                const item = document.createElement("article");
                item.className = "saved-valuation-item";

                const details = document.createElement("div");

                const name = document.createElement("strong");
                name.textContent = valuation.business_name;

                const info = document.createElement("p");
                info.textContent =
                    `${valuation.industry} · ${formatMoney(valuation.estimated_value)} · ${valuation.created_at}`;

                details.append(name, info);

                const actions = document.createElement("div");
                actions.className = "saved-actions";

                const download = document.createElement("button");
                download.type = "button";
                download.textContent = "Download";

                download.addEventListener("click", () => {
                    window.location.href =
                        `/api/valuations/${valuation.id}/download`;
                });

                const remove = document.createElement("button");
                remove.type = "button";
                remove.textContent = "Delete";
                remove.className = "delete-valuation";

                remove.addEventListener("click", async () => {
                    if (!confirm("Are you sure you want to delete this valuation?")) {
                        return;
                    }

                    try {
                        const deleteResponse = await fetch(
                            `/api/valuations/${valuation.id}`,
                            {
                                method: "DELETE",
                                headers: {
                                    "X-CSRF-Token": csrfToken
                                }
                            }
                        );

                        const deleteResult = await deleteResponse.json();

                        if (!deleteResponse.ok) {
                            throw new Error(
                                deleteResult.error || "Unable to delete valuation."
                            );
                        }

                        loadSavedValuations();

                    } catch (error) {
                        alert(error.message);
                    }
                });

                actions.append(download, remove);
                item.append(details, actions);
                container.appendChild(item);
            });

        } catch (error) {
            container.textContent = error.message;
        }
    }

    // INITIAL LOAD
    loadSavedValuations();
});
