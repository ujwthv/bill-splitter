document.addEventListener("DOMContentLoaded", function () {
    if (!window.Chart) return;

    // Bill totals bar chart
    const billCanvas = document.getElementById("billTotalsChart");
    if (billCanvas) {
        const labels = JSON.parse(billCanvas.dataset.labels || "[]");
        const values = JSON.parse(billCanvas.dataset.values || "[]");

        if (labels.length && values.length) {
            new Chart(billCanvas.getContext("2d"), {
                type: "bar",
                data: {
                    labels: labels,
                    datasets: [{
                        label: "Total per bill (₹)",
                        data: values,
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { display: false },
                        title: {
                            display: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }
    }

    // Participant totals doughnut chart
    const partCanvas = document.getElementById("participantTotalsChart");
    if (partCanvas) {
        const labels = JSON.parse(partCanvas.dataset.labels || "[]");
        const values = JSON.parse(partCanvas.dataset.values || "[]");

        if (labels.length && values.length) {
            new Chart(partCanvas.getContext("2d"), {
                type: "doughnut",
                data: {
                    labels: labels,
                    datasets: [{
                        label: "Amount owed (₹)",
                        data: values,
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: "bottom"
                        },
                        title: {
                            display: false
                        }
                    },
                    cutout: "55%"
                }
            });
        }
    }
});
