document.addEventListener("DOMContentLoaded", function () {
    const root = document.documentElement;
    const btn = document.getElementById("theme-toggle");

    // Determine initial theme
    const storedTheme = localStorage.getItem("theme");
    const prefersDark = window.matchMedia &&
        window.matchMedia("(prefers-color-scheme: dark)").matches;

    const initialTheme = storedTheme || (prefersDark ? "dark" : "light");
    root.setAttribute("data-theme", initialTheme);

    function updateButton(theme) {
        if (!btn) return;
        if (theme === "dark") {
            btn.textContent = "☀️ Light";
        } else {
            btn.textContent = "🌙 Dark";
        }
    }

    updateButton(initialTheme);

    if (btn) {
        btn.addEventListener("click", function () {
            const current = root.getAttribute("data-theme") === "dark" ? "dark" : "light";
            const next = current === "dark" ? "light" : "dark";
            root.setAttribute("data-theme", next);
            localStorage.setItem("theme", next);
            updateButton(next);
        });
    }
});
