/**
 * auth.js
 * ─────────────────────────────────────────────
 * Handles all authentication:
 *   - Login (customer / reviewer)
 *   - Logout
 *   - Session restore on page load
 *   - Auth tab switching
 *
 * Demo credentials:
 *   Customer  → username: CUST00001  password: hdfc@1234
 *   Reviewer  → username: EMP001     password: hdfc@1234
 */

// ── Login Handler ─────────────────────────────────────────────
window.handleLogin = async function(username, password) {
    showLoader("Logging in...");
    try {
        const data = await apiCall("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email: username, password })
        });

        STATE.user = data;
        localStorage.setItem("user_session", JSON.stringify(data));
        hideLoader();

        if (data.role === "reviewer") {
            showScreen("screen-reviewer-dashboard");
        } else if (data.role === "admin") {
            showScreen("screen-admin-dashboard");
        } else if (data.role === "hospital_staff") {
            showScreen("screen-hospital-dashboard");
        } else {
            showScreen("screen-customer-dashboard");
        }
    } catch (err) {
        hideLoader();
        showLoginError(err.message);
    }
};

// ── Logout Handler ────────────────────────────────────────────
window.handleLogout = function() {
    STATE.user = null;
    localStorage.removeItem("user_session");
    showScreen("screen-login");
};

// ── Show login error inline ───────────────────────────────────
function showLoginError(message) {
    let errEl = document.getElementById("login-error-msg");
    if (!errEl) {
        errEl = document.createElement("div");
        errEl.id = "login-error-msg";
        errEl.style.cssText = "color:#EF4444; font-size:0.85rem; margin-top:8px; text-align:center;";
        document.getElementById("login-form")?.appendChild(errEl);
    }
    errEl.textContent = `⚠️ ${message}`;
}

// ── Session Restore & Form Binding on DOM ready ───────────────
window.addEventListener("DOMContentLoaded", () => {
    // Restore session if already logged in
    const session = localStorage.getItem("user_session");
    if (session) {
        try {
            STATE.user = JSON.parse(session);
            if (STATE.user.role === "reviewer") {
                showScreen("screen-reviewer-dashboard");
            } else if (STATE.user.role === "admin") {
                showScreen("screen-admin-dashboard");
            } else if (STATE.user.role === "hospital_staff") {
                showScreen("screen-hospital-dashboard");
            } else {
                showScreen("screen-customer-dashboard");
            }
            return;
        } catch {
            localStorage.removeItem("user_session");
        }
    }

    showScreen("screen-login");

    // Login form submit
    const loginForm = document.getElementById("login-form");
    if (loginForm) {
        loginForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const username = document.getElementById("login-email").value.trim();
            const password = document.getElementById("login-password").value.trim();
            handleLogin(username, password);
        });
    }

    // Auth tab switching (Customer / Reviewer tabs)
    document.querySelectorAll(".auth-tab").forEach(tab => {
        tab.addEventListener("click", () => {
            document.querySelectorAll(".auth-tab").forEach(t => t.classList.remove("active"));
            tab.classList.add("active");

            // Update placeholder hint based on selected tab
            const role = tab.dataset.role;
            const emailInput = document.getElementById("login-email");
            if (emailInput) {
                if (role === "reviewer") emailInput.placeholder = "Enter Employee ID (e.g. EMP001)";
                else if (role === "admin") emailInput.placeholder = "Enter Admin ID (e.g. EMP010)";
                else if (role === "hospital") emailInput.placeholder = "Enter Hospital ID (e.g. HOSP001)";
                else emailInput.placeholder = "Enter Customer ID (e.g. CUST00001)";
            }
        });
    });
});
