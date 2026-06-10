/**
 * ui.js
 * ─────────────────────────────────────────────
 * UI utility functions:
 *   - Screen/router switcher
 *   - Navbar updater
 *   - Loading overlay
 *   - Theme toggle
 *   - Modal helpers
 *   - Text escape utility
 */

// ── Screen Router ─────────────────────────────────────────────
window.showScreen = function(screenId) {
    document.querySelectorAll(".screen").forEach(s => s.classList.remove("active"));

    const target = document.getElementById(screenId);
    if (target) target.classList.add("active");

    const header = document.querySelector("header");
    if (screenId === "screen-login") {
        header.style.display = "none";
    } else {
        header.style.display = "block";
        updateNavBar();
    }

    // Delegate screen-specific init to the correct module
    const screenInits = {
        "screen-customer-dashboard":  () => window.initCustomerDashboard?.(),
        "screen-reviewer-dashboard":  () => window.initReviewerDashboard?.(),
        "screen-submit-claim":        () => window.initClaimWizard?.(),
        "screen-reviewer-claim-view": () => window.initClaimPreassessment?.(),
        "screen-settings":            () => window.initSettingsScreen?.(),
    };
    screenInits[screenId]?.();
};

// ── Navbar ────────────────────────────────────────────────────
function updateNavBar() {
    if (STATE.user) {
        const nameEl = document.getElementById("nav-user-name");
        const roleEl = document.getElementById("nav-user-role");
        if (nameEl) nameEl.textContent = STATE.user.name;
        if (roleEl) roleEl.textContent = `(${STATE.user.role.toUpperCase()})`;
    }
}

// ── Loading Overlay ───────────────────────────────────────────
window.showLoader = function(message = "Loading...") {
    const el = document.getElementById("loader-message");
    const overlay = document.getElementById("loading-overlay");
    if (el) el.textContent = message;
    if (overlay) overlay.style.display = "flex";
};

window.hideLoader = function() {
    const overlay = document.getElementById("loading-overlay");
    if (overlay) overlay.style.display = "none";
};

// ── Theme Toggle ──────────────────────────────────────────────
window.toggleTheme = function() {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);

    const icon = document.querySelector(".theme-toggle i");
    if (icon) icon.className = next === "dark" ? "fas fa-sun" : "fas fa-moon";
};

// ── Document Text Modal ───────────────────────────────────────
window.showDocumentTextModal = function(filename, text) {
    document.getElementById("modal-doc-title").textContent = filename;
    document.getElementById("modal-doc-text").textContent = text || "No text extracted from this document.";
    document.getElementById("doc-text-modal").style.display = "flex";
};

window.closeDocTextModal = function() {
    document.getElementById("doc-text-modal").style.display = "none";
};

// ── Text Escape Utility ───────────────────────────────────────
window.escapeText = function(str) {
    if (!str) return "No text extracted.";
    return str
        .replace(/\\/g, "\\\\")
        .replace(/`/g, "\\`")
        .replace(/\$/g, "\\$")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
};

// ── Theme init on load ────────────────────────────────────────
window.addEventListener("DOMContentLoaded", () => {
    const savedTheme = localStorage.getItem("theme") || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
    const icon = document.querySelector(".theme-toggle i");
    if (icon) icon.className = savedTheme === "dark" ? "fas fa-sun" : "fas fa-moon";
});
