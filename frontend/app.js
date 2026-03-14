/**
 * Stock Movers Dashboard
 * ----------------------
 * Fetches top mover data from the API Gateway endpoint
 * and renders cards + a Chart.js bar chart.
 */

const API_URL = "https://1ov5qc1cv3.execute-api.us-east-1.amazonaws.com/prod/movers";

// -------------------------------------------------------
// DOM Elements
// -------------------------------------------------------
const cardsContainer = document.getElementById("cards-container");
const loadingEl = document.getElementById("loading");
const errorEl = document.getElementById("error");
const chartCanvas = document.getElementById("moversChart");

// -------------------------------------------------------
// Fetch Data
// -------------------------------------------------------
async function fetchMovers() {
    try {
        const response = await fetch(API_URL);

        if (!response.ok) {
            throw new Error(`API returned ${response.status}`);
        }

        const result = await response.json();
        return result.data || [];
    } catch (err) {
        console.error("Failed to fetch movers:", err);
        throw err;
    }
}

// -------------------------------------------------------
// Render Cards
// -------------------------------------------------------
function formatDate(dateStr) {
    const date = new Date(dateStr + "T00:00:00");
    return date.toLocaleDateString("en-US", {
        weekday: "short",
        month: "short",
        day: "numeric",
    });
}

function renderCards(data) {
    if (data.length === 0) {
        cardsContainer.innerHTML = '<p class="loading">No data available yet. Check back after market close.</p>';
        return;
    }

    cardsContainer.innerHTML = data
        .map((item) => {
            const isGain = item.PercentChange >= 0;
            const sign = isGain ? "+" : "";
            const changeClass = isGain ? "gain" : "loss";

            return `
                <div class="card">
                    <div class="card-left">
                        <span class="card-date">${formatDate(item.Date)}</span>
                        <span class="card-ticker">${item.Ticker}</span>
                    </div>
                    <div class="card-right">
                        <span class="card-price">$${item.ClosePrice.toFixed(2)}</span>
                        <span class="card-change ${changeClass}">${sign}${item.PercentChange.toFixed(2)}%</span>
                    </div>
                </div>
            `;
        })
        .join("");
}

// -------------------------------------------------------
// Render Chart
// -------------------------------------------------------
function renderChart(data) {
    const reversed = [...data].reverse();

    const labels = reversed.map((item) => {
        const date = new Date(item.Date + "T00:00:00");
        return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
    });

    const values = reversed.map((item) => item.PercentChange);

    const colors = values.map((val) =>
        val >= 0 ? "rgba(16, 185, 129, 0.8)" : "rgba(239, 68, 68, 0.8)"
    );

    const borderColors = values.map((val) =>
        val >= 0 ? "rgb(16, 185, 129)" : "rgb(239, 68, 68)"
    );

    const tickerLabels = reversed.map((item) => item.Ticker);

    new Chart(chartCanvas, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [
                {
                    label: "% Change",
                    data: values,
                    backgroundColor: colors,
                    borderColor: borderColors,
                    borderWidth: 1,
                    borderRadius: 6,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false,
                },
                tooltip: {
                    callbacks: {
                        title: function (context) {
                            const idx = context[0].dataIndex;
                            return `${labels[idx]} — ${tickerLabels[idx]}`;
                        },
                        label: function (context) {
                            const val = context.parsed.y;
                            const sign = val >= 0 ? "+" : "";
                            return ` ${sign}${val.toFixed(2)}%`;
                        },
                    },
                },
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        color: "rgba(0, 0, 0, 0.05)",
                    },
                    ticks: {
                        callback: function (value) {
                            return value + "%";
                        },
                    },
                },
                x: {
                    grid: {
                        display: false,
                    },
                },
            },
        },
    });
}

// -------------------------------------------------------
// Initialize
// -------------------------------------------------------
async function init() {
    try {
        const data = await fetchMovers();
        loadingEl.style.display = "none";
        renderCards(data);
        renderChart(data);
    } catch (err) {
        loadingEl.style.display = "none";
        errorEl.style.display = "block";
    }
}

init();
