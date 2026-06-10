/**
 * claims.js
 * ─────────────────────────────────────────────
 * Handles all claim-related UI:
 *   - Customer dashboard (claim list + stats)
 *   - Reviewer dashboard (pending claims list + stats)
 *   - Claim submission wizard (3 steps)
 *   - Document upload per claim
 *   - Reviewer decision submit
 */

// ─────────────────────────────────────────────
// CUSTOMER DASHBOARD
// ─────────────────────────────────────────────
window.initCustomerDashboard = async function() {
    showLoader("Loading your claims...");
    try {
        const claims = await apiCall(`/api/claims/customer/${STATE.user.user_id}`);
        const tbody = document.getElementById("customer-claims-table");
        if (!tbody) return;
        tbody.innerHTML = "";

        // Stats
        _setEl("stat-cust-total",    claims.length);
        _setEl("stat-cust-approved", claims.filter(c => c.status === "Approved").length);
        _setEl("stat-cust-pending",  claims.filter(c =>
            ["Submitted", "Under Review", "Escalated"].includes(c.status)).length);

        if (claims.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted)">
                No claims yet. Click 'New Claim' to get started.</td></tr>`;
        } else {
            claims.forEach(c => {
                const badge = _badgeClass(c.status);
                tbody.innerHTML += `
                    <tr>
                        <td style="font-weight:700;color:var(--primary-blue)">${c.claim_id}</td>
                        <td>${c.plan_id?.replace("_"," ").toUpperCase() || "-"}</td>
                        <td>₹${Number(c.claim_amount).toLocaleString()}</td>
                        <td>${c.diagnosis || "-"}</td>
                        <td><span class="badge ${badge}">${c.status}</span></td>
                        <td>${c.created_at || "-"}</td>
                    </tr>`;
            });
        }
    } catch (err) {
        _alertErr("Failed to load claims", err);
    } finally {
        hideLoader();
    }
};

// ─────────────────────────────────────────────
// REVIEWER DASHBOARD
// ─────────────────────────────────────────────
window.initReviewerDashboard = async function() {
    showLoader("Loading pending claims...");
    try {
        const claims = await apiCall("/api/reviewer/claims");
        const tbody = document.getElementById("reviewer-claims-table");
        if (!tbody) return;
        tbody.innerHTML = "";

        // Stats
        _setEl("stat-rev-total",     claims.length);
        _setEl("stat-rev-pending",   claims.filter(c => ["Submitted","Under Review"].includes(c.status)).length);
        _setEl("stat-rev-escalated", claims.filter(c => c.status === "Escalated").length);

        if (claims.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted)">
                No claims in the system.</td></tr>`;
        } else {
            claims.forEach(c => {
                const badge = _badgeClass(c.status);
                tbody.innerHTML += `
                    <tr>
                        <td style="font-weight:700;color:var(--primary-blue)">${c.claim_id}</td>
                        <td>${c.customer_id}</td>
                        <td>${c.plan_id?.replace("_"," ").toUpperCase() || "-"}</td>
                        <td>₹${Number(c.claim_amount).toLocaleString()}</td>
                        <td><span class="badge ${badge}">${c.status}</span></td>
                        <td>${c.created_at || "-"}</td>
                        <td>
                            <button class="btn btn-primary btn-sm"
                                onclick="viewClaimPreassessment('${c.claim_id}')">
                                <i class="fas fa-chart-bar"></i> Pre-Assess
                            </button>
                        </td>
                    </tr>`;
            });
        }
    } catch (err) {
        _alertErr("Failed to load dashboard", err);
    } finally {
        hideLoader();
    }
};

// ─────────────────────────────────────────────
// CLAIM SUBMISSION WIZARD
// ─────────────────────────────────────────────
window.initClaimWizard = async function(forcedClaimType = null) {
    STATE.currentWizardStep = 1;
    STATE.submittingClaimId = null;
    _updateWizardUI();

    const form = document.getElementById("claim-details-form");
    if (form) form.reset();
    const checklist = document.getElementById("wizard-checklist-container");
    if (checklist) checklist.innerHTML = "";

    // Auto-detect pathway locks based on user role
    if (!forcedClaimType && STATE.user) {
        if (STATE.user.role === "customer") {
            forcedClaimType = "reimbursement";
        } else if (STATE.user.role === "hospital_staff") {
            forcedClaimType = "cashless";
        }
    }

    const claimTypeSelect = document.getElementById("wizard-claim-type");
    if (claimTypeSelect) {
        if (forcedClaimType) {
            claimTypeSelect.value = forcedClaimType;
            claimTypeSelect.disabled = true;
        } else {
            claimTypeSelect.disabled = false;
        }
    }

    const hospNameInput = document.getElementById("wizard-hospital-name");
    if (hospNameInput) {
        if (STATE.user?.role === "hospital_staff") {
            hospNameInput.value = STATE.user.name;
            hospNameInput.disabled = true;
        } else {
            hospNameInput.value = "";
            hospNameInput.disabled = false;
        }
    }

    // Patient ID conditional input group
    const patientIdGroup = document.getElementById("group-patient-id");
    const patientIdInput = document.getElementById("wizard-patient-id");
    if (patientIdGroup && patientIdInput) {
        if (STATE.user?.role === "hospital_staff") {
            patientIdGroup.style.display = "block";
            patientIdInput.required = true;
        } else {
            patientIdGroup.style.display = "none";
            patientIdInput.required = false;
        }
    }

    // Load insurance plans into dropdown
    try {
        const res = await apiCall("/api/portal/plans");
        const plans = res.plans || res;
        const select = document.getElementById("wizard-plan-id");
        if (select) {
            select.innerHTML = '<option value="">Select Insurance Plan</option>';
            plans.forEach(p => {
                select.innerHTML += `<option value="${p.plan_id}">${p.plan_name}</option>`;
            });
        }
    } catch (err) {
        console.error("[Wizard] Failed to load plans:", err);
    }
};

// Step 1 → Submit claim details
window.submitWizardDetails = async function() {
    const form = document.getElementById("claim-details-form");
    if (!form || !form.reportValidity()) return;

    showLoader("Initiating claim entry...");

    // Temporarily enable disabled fields so FormData includes them
    const disabledElements = Array.from(form.querySelectorAll("[disabled]"));
    disabledElements.forEach(el => el.disabled = false);

    const formData = new FormData(form);

    // Restore disabled states
    disabledElements.forEach(el => el.disabled = true);

    // Set correct customer_id based on role
    if (STATE.user.role === "customer") {
        formData.append("customer_id", STATE.user.user_id);
    } else if (STATE.user.role === "hospital_staff") {
        const patientId = document.getElementById("wizard-patient-id")?.value?.trim() || "";
        formData.append("customer_id", patientId);
    }

    try {
        const claim = await apiCall("/api/claims/submit", { method: "POST", body: formData });
        STATE.submittingClaimId = claim.claim_id;
        await _loadWizardChecklist(claim.claim_type);
        STATE.currentWizardStep = 2;
        _updateWizardUI();
    } catch (err) {
        _alertErr("Failed to submit claim details", err);
    } finally {
        hideLoader();
    }
};

// Load document checklist for Step 2
async function _loadWizardChecklist(claimType) {
    try {
        const res = await apiCall("/api/portal/checklists");
        let checklist = [];

        if (claimType === "cashless") {
            checklist = res.cashless;
        } else {
            // For reimbursement, we look up based on diagnosis.
            const diagnosis = document.getElementById("wizard-diagnosis")?.value?.trim()?.toLowerCase() || "";
            // Find matched documents in reimbursement checklist
            const matchedDocs = res.reimbursement.filter(item => 
                diagnosis.includes(item.Diagnosis?.toLowerCase() || "") || 
                (item.Diagnosis?.toLowerCase() || "").includes(diagnosis)
            );
            
            // Map the matched documents (or fallback to unique docs if none matched)
            const docsToUse = matchedDocs.length > 0 ? matchedDocs : res.reimbursement;
            
            // Map to standard checklist structure: { document_type, display_name, is_mandatory }
            const uniqueDocs = new Set();
            docsToUse.forEach(item => {
                const docName = item.Required_Document;
                if (docName && !uniqueDocs.has(docName)) {
                    uniqueDocs.add(docName);
                    checklist.push({
                        document_type: docName.toLowerCase().replace(/\s/g, "_"),
                        display_name: docName,
                        is_mandatory: true
                    });
                }
            });
        }
        
        const container = document.getElementById("wizard-checklist-container");
        if (!container) return;
        container.innerHTML = "";

        checklist.forEach(item => {
            const star = item.is_mandatory?.toString() === "true"
                ? '<span class="mandatory-star">*</span>' : "";
            const label = item.is_mandatory?.toString() === "true"
                ? "Mandatory Requirement" : "Optional document";

            container.innerHTML += `
                <div class="checklist-item-row" id="doc-row-${item.document_type}">
                    <div class="checklist-item-info">
                        <i class="fas fa-file-alt text-muted" id="icon-${item.document_type}"
                            style="font-size:1.4rem"></i>
                        <div>
                            <div style="font-weight:600">${item.display_name} ${star}</div>
                            <div style="font-size:0.8rem;color:var(--text-muted)">${label}</div>
                        </div>
                    </div>
                    <div class="file-input-wrapper">
                        <button class="btn btn-secondary btn-sm" id="btn-upload-${item.document_type}">
                            <i class="fas fa-upload"></i> Upload
                        </button>
                        <input type="file" id="file-${item.document_type}"
                            onchange="handleFileSelected('${item.document_type}', this)"
                            accept=".pdf,.png,.jpg,.jpeg">
                    </div>
                </div>`;
        });
    } catch (err) {
        console.error("[Wizard] Failed to load checklist:", err);
    }
}

// File upload handler (triggered on file select)
window.handleFileSelected = async function(docType, inputElement) {
    if (!inputElement.files?.length) return;
    const file = inputElement.files[0];
    const button = document.getElementById(`btn-upload-${docType}`);
    const icon   = document.getElementById(`icon-${docType}`);

    if (button) {
        button.disabled = true;
        button.innerHTML = `<i class="loader-spinner" style="width:14px;height:14px"></i> Processing...`;
    }

    const formData = new FormData();
    formData.append("claim_id", STATE.submittingClaimId);
    formData.append("document_type", docType);
    formData.append("file", file);

    try {
        await apiCall("/api/claims/upload", { method: "POST", body: formData });
        if (button) {
            button.innerHTML = `<i class="fas fa-check"></i> Uploaded`;
            button.style.cssText = "background:rgba(16,185,129,0.15);color:#059669;border-color:#059669;";
        }
        if (icon) { icon.className = "fas fa-check-circle"; icon.style.color = "#10B981"; }
    } catch (err) {
        _alertErr(`Failed to upload ${file.name}`, err);
        if (button) { button.disabled = false; button.innerHTML = `<i class="fas fa-upload"></i> Upload`; }
    }
};

// Step 3 → Complete wizard
window.completeWizard = function() {
    alert("Claim submitted! A reviewer will evaluate your documents shortly.");
    showScreen("screen-customer-dashboard");
};

// Navigate from reviewer table to pre-assessment screen
window.viewClaimPreassessment = function(claimId) {
    STATE.activeClaimId = claimId;
    showScreen("screen-reviewer-claim-view");
};

// ─────────────────────────────────────────────
// REVIEWER DECISION
// ─────────────────────────────────────────────
window.submitReviewerDecision = async function(status) {
    const notes = document.getElementById("reviewer-action-notes")?.value || "";
    showLoader("Submitting decision...");
    try {
        await apiCall(`/api/claims/${STATE.activeClaimId}/status`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: status })
        });
        alert(`Claim ${STATE.activeClaimId} marked as ${status}.`);
        showScreen("screen-reviewer-dashboard");
    } catch (err) {
        _alertErr("Failed to update status", err);
    } finally {
        hideLoader();
    }
};

// ─────────────────────────────────────────────
// SETTINGS SCREEN
// ─────────────────────────────────────────────
window.initSettingsScreen = function() {
    const keyEl  = document.getElementById("settings-api-key");
    const mockEl = document.getElementById("settings-mock-mode");
    if (keyEl)  keyEl.value   = STATE.settings.api_key;
    if (mockEl) mockEl.checked = STATE.settings.use_mock_mode;
};

window.saveSettings = function() {
    const key  = document.getElementById("settings-api-key")?.value?.trim() || "";
    const mock = document.getElementById("settings-mock-mode")?.checked || false;
    STATE.settings.api_key = key;
    STATE.settings.use_mock_mode = mock;
    localStorage.setItem("gemini_api_key", key);
    localStorage.setItem("use_mock_mode", mock);
    alert("Settings saved!");
    showScreen(STATE.user?.role === "reviewer" ? "screen-reviewer-dashboard" : "screen-customer-dashboard");
};

// ─────────────────────────────────────────────
// PRIVATE HELPERS
// ─────────────────────────────────────────────
function _badgeClass(status) {
    return `badge-${(status || "").toLowerCase().replace(/\s/g, "")}`;
}

function _setEl(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
}

function _alertErr(context, err) {
    console.error(`[Claims] ${context}:`, err);
    alert(`${context}: ${err.message}`);
}

function _updateWizardUI() {
    document.querySelectorAll(".wizard-content").forEach((panel, idx) => {
        panel.style.display = (idx + 1 === STATE.currentWizardStep) ? "block" : "none";
    });
    document.querySelectorAll(".wizard-step").forEach((step, idx) => {
        step.classList.remove("active", "completed");
        if (idx + 1 === STATE.currentWizardStep)     step.classList.add("active");
        else if (idx + 1 < STATE.currentWizardStep)  step.classList.add("completed");
    });
}

// ─────────────────────────────────────────────
// ADMIN DASHBOARD
// ─────────────────────────────────────────────
window.submitAdminRagUpload = async function() {
    const input = document.getElementById("admin-pdf-upload");
    if (!input || !input.files.length) return;
    
    const btn = document.getElementById("btn-admin-upload");
    const status = document.getElementById("admin-upload-status");
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Processing...`;
    status.textContent = "Uploading and indexing into ChromaDB...";
    status.style.color = "var(--primary-blue)";
    
    const formData = new FormData();
    formData.append("file", input.files[0]);
    
    try {
        const res = await apiCall("/api/admin/upload_policy", { method: "POST", body: formData });
        status.textContent = "✅ " + res.message;
        status.style.color = "var(--status-approved)";
        input.value = "";
    } catch (err) {
        status.textContent = "❌ Failed: " + err.message;
        status.style.color = "var(--status-rejected)";
    } finally {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-database"></i> Index into RAG`;
    }
};

// ---------------------------------------------
// HOSPITAL DASHBOARD
// ---------------------------------------------
window.startHospitalWizard = function() {
    showScreen('screen-submit-claim');
    initClaimWizard('cashless');
};
