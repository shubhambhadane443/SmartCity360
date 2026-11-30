
let trafficChart;
let pollutionChart;
let energyChart;
let wasteChart;
let cityMap;
let mapMarkers = [];

function formatNumber(value) {
    return Number(value || 0).toLocaleString("en-IN", {
        maximumFractionDigits: 1
    });
}

function makeChart(canvasId, type, labels, datasets, options = {}) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;

    return new Chart(canvas, {
        type: type,
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: datasets.length > 1,
                    position: "bottom"
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            },
            ...options
        }
    });
}

function updateChart(chart, labels, datasets) {
    if (!chart) return;

    chart.data.labels = labels;
    chart.data.datasets = datasets;
    chart.update();
}

function initializeMap() {
    const mapElement = document.getElementById("cityMap");
    if (!mapElement || typeof L === "undefined") return;

    cityMap = L.map("cityMap").setView([18.5204, 73.8567], 11);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors"
    }).addTo(cityMap);
}

function updateMap(locations) {
    if (!cityMap) return;

    mapMarkers.forEach(marker => cityMap.removeLayer(marker));
    mapMarkers = [];

    locations.forEach(place => {
        const marker = L.marker([
            place.latitude,
            place.longitude
        ]).addTo(cityMap);

        marker.bindPopup("<strong>" + place.name + "</strong>");
        mapMarkers.push(marker);
    });

    if (locations.length > 0) {
        const group = L.featureGroup(mapMarkers);
        cityMap.fitBounds(group.getBounds().pad(0.2));
    }
}

async function loadDashboard() {
    const area = document.getElementById("areaFilter").value;
    const startDate = document.getElementById("startDate").value;
    const endDate = document.getElementById("endDate").value;

    const params = new URLSearchParams();

    if (area) params.set("area", area);
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);

    try {
        const response = await fetch("/api/dashboard-data?" + params.toString());

        if (!response.ok) {
            throw new Error("Unable to load dashboard data.");
        }

        const data = await response.json();
        const stats = data.stats;

        document.getElementById("vehicles").textContent =
            formatNumber(stats.vehicles);

        document.getElementById("accidents").textContent =
            formatNumber(stats.accidents);

        document.getElementById("aqi").textContent =
            formatNumber(stats.avg_aqi);

        document.getElementById("electricity").textContent =
            formatNumber(stats.electricity);

        document.getElementById("water").textContent =
            formatNumber(stats.water);

        document.getElementById("recycling").textContent =
            formatNumber(stats.recycling_rate) + "%";

        updateChart(
            trafficChart,
            data.traffic.labels,
            [{
                label: "Vehicles",
                data: data.traffic.values,
                backgroundColor: "#5478e8",
                borderRadius: 7
            }]
        );

        updateChart(
            pollutionChart,
            data.pollution.labels,
            [{
                label: "Average AQI",
                data: data.pollution.values,
                borderColor: "#ed9b42",
                backgroundColor: "rgba(237,155,66,0.15)",
                fill: true,
                tension: 0.35
            }]
        );

        updateChart(
            energyChart,
            data.energy.labels,
            [{
                label: "Electricity (kWh)",
                data: data.energy.values,
                backgroundColor: "#8a6de9",
                borderRadius: 7
            }]
        );

        updateChart(
            wasteChart,
            data.waste.labels,
            [
                {
                    label: "Total Waste (kg)",
                    data: data.waste.values,
                    backgroundColor: "#5478e8",
                    borderRadius: 6
                },
                {
                    label: "Recycled (kg)",
                    data: data.waste.recycled,
                    backgroundColor: "#45b88a",
                    borderRadius: 6
                }
            ]
        );

        updateMap(data.map);

    } catch (error) {
        console.error(error);
        alert("Could not load dashboard data. Check that Flask is running.");
    }
}

document.addEventListener("DOMContentLoaded", function () {
    trafficChart = makeChart("trafficChart", "bar", [], [{
        label: "Vehicles",
        data: [],
        backgroundColor: "#5478e8",
        borderRadius: 7
    }]);

    pollutionChart = makeChart("pollutionChart", "line", [], [{
        label: "Average AQI",
        data: [],
        borderColor: "#ed9b42",
        backgroundColor: "rgba(237,155,66,0.15)",
        fill: true,
        tension: 0.35
    }]);

    energyChart = makeChart("energyChart", "bar", [], [{
        label: "Electricity (kWh)",
        data: [],
        backgroundColor: "#8a6de9",
        borderRadius: 7
    }]);

    wasteChart = makeChart("wasteChart", "bar", [], [
        {
            label: "Total Waste (kg)",
            data: [],
            backgroundColor: "#5478e8"
        },
        {
            label: "Recycled (kg)",
            data: [],
            backgroundColor: "#45b88a"
        }
    ]);

    initializeMap();
    loadDashboard();

    document.getElementById("applyFilters").addEventListener(
        "click", loadDashboard
    );

    document.getElementById("resetFilters").addEventListener(
        "click", function () {
            document.getElementById("areaFilter").value = "";
            document.getElementById("startDate").value = "";
            document.getElementById("endDate").value = "";
            loadDashboard();
        }
    );
});
