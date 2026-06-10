/**
 * config.js
 * ─────────────────────────────────────────────
 * Central shared state and global API helper.
 * All other modules import from here via window.STATE
 * and window.apiCall.
 */

// ── Shared Application State ─────────────────────────────────
window.STATE = {
    user: null,               // { user_id, name, email, role, token }
    activeClaimId: null,
    currentWizardStep: 1,
    submittingClaimId: null,
    settings: {
        api_key: localStorage.getItem("gemini_api_key") || "",
        use_mock_mode: localStorage.getItem("use_mock_mode") === "true"
    }
};

// ── Global API Fetch Helper ───────────────────────────────────
window.apiCall = async function(endpoint, options = {}) {
    const headers = options.headers || {};

    if (STATE.settings.api_key) {
        headers["Gemini-API-Key"] = STATE.settings.api_key;
    }
    if (STATE.user && STATE.user.token) {
        headers["Authorization"] = `Bearer ${STATE.user.token}`;
    }
    options.headers = headers;

    try {
        const response = await fetch(endpoint, options);
        if (!response.ok) {
            const errData = await response.json().catch(() => ({ detail: "API Error" }));
            throw new Error(errData.detail || `HTTP error! status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error("[API] Call failed:", endpoint, error);
        throw error;
    }
};
