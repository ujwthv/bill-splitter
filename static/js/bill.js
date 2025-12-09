// Placeholder to avoid 404; add dynamic logic here if needed.
console.log("bill.js loaded");
document.addEventListener("DOMContentLoaded", function () {
    const qrContainer = document.getElementById("bill-qr");
    if (qrContainer && window.QRCode) {
        const url = qrContainer.dataset.url;
        if (url) {
            new QRCode(qrContainer, {
                text: url,
                width: 150,
                height: 150,
            });
        }
    }
});
