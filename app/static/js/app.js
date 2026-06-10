// State Management
const STATE = {
    user: null, // { user_id, name, email, role, token }
    activeClaimId: null,
    currentWizardStep: 1,
    submittingClaimId: null,
    settings: {
        api_key: localStorage.getItem("gemini_api_key") || "",
        use_mock_mode: localStorage.getItem("use_mock_mode") === "true"
    }
};

// API Fetch Helper
async function apiCall(endpoint, options = {}) {
    const url = endpoint;
    const headers = options.headers || {};
    
    // Add Gemini API Key header if available
    if (STATE.settings.api_key) {
        headers["Gemini-API-Key"] = STATE.settings.api_key;
    }
    
    options.headers = headers;
    
    try {
        const response = await fetch(url, options);
        if (!response.ok) {
            const errData = await response.json().catch(() => ({ detail: "API Error" }));
            throw new Error(errData.detail || `HTTP error! status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error("API Call Failed:", error);
        throw error;
    }
}

// Router/Screen Switcher
function showScreen(screenId) {
    document.querySelectorAll(".screen").forEach(s => {
        s.classList.remove("active");
    });
    
    const target = document.getElementById(screenId);
    if (target) {
        target.classList.add("active");
    }
    
    // Header Visibility
    const header = document.querySelector("header");
    if (screenId === "screen-login") {
        header.style.display = "none";
    } else {
        header.style.display = "block";
        updateNavBar();
    }
    
    // Trigger Screen Inits
    if (screenId === "screen-customer-dashboard") {
        initCustomerDashboard();
    } else if (screenId === "screen-reviewer-dashboard") {
        initReviewerDashboard();
    } else if (screenId === "screen-submit-claim") {
        initClaimWizard();
    } else if (screenId === "screen-reviewer-claim-view") {
        initClaimPreassessment();
    } else if (screenId === "screen-settings") {
        initSettingsScreen();
    }
}

function updateNavBar() {
    if (STATE.user) {
        document.getElementById("nav-user-name").textContent = STATE.user.name;
        document.getElementById("nav-user-role").textContent = `(${STATE.user.role.toUpperCase()})`;
    }
}

// Auth Handlers
async function handleLogin(email, password, role) {
    showLoader("Logging in...");
    try {
        const data = await apiCall("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password })
        });
        
        STATE.user = data;
        localStorage.setItem("user_session", JSON.stringify(data));
        
        hideLoader();
        
        if (data.role === "reviewer") {
            showScreen("screen-reviewer-dashboard");
        } else {
            showScreen("screen-customer-dashboard");
        }
    } catch (err) {
        hideLoader();
        alert(`Login failed: ${err.message}`);
    }
}

function handleLogout() {
    STATE.user = null;
    localStorage.removeItem("user_session");
    showScreen("screen-login");
}

// Theme management
function toggleTheme() {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    
    const icon = document.querySelector(".theme-toggle i");
    if (icon) {
        icon.className = next === "dark" ? "fas fa-sun" : "fas fa-moon";
    }
}

// Init Customer Dashboard
async function initCustomerDashboard() {
    showLoader("Loading claims...");
    try {
        const claims = await apiCall(`/api/claims/customer/${STATE.user.user_id}`);
        const tbody = document.getElementById("customer-claims-table");
        tbody.innerHTML = "";
        
        // Update stats
        document.getElementById("stat-cust-total").textContent = claims.length;
        document.getElementById("stat-cust-approved").textContent = claims.filter(c => c.status === "Approved").length;
        document.getElementById("stat-cust-pending").textContent = claims.filter(c => c.status === "Submitted" || c.status === "Under Review" || c.status === "Escalated").length;
        
        if (claims.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-muted)">No claims submitted yet. Click 'New Claim' to start.</td></tr>`;
        } else {
            claims.forEach(c => {
                const badgeClass = `badge-${c.status.toLowerCase().replace(" ", "")}`;
                tbody.innerHTML += `
                    <tr>
                        <td style="font-weight:700; color:var(--primary-blue)">${c.claim_id}</td>
                        <td>${c.plan_id.replace("_", " ").toUpperCase()}</td>
                        <td>${c.claim_amount.toLocaleString()} INR</td>
                        <td>${c.diagnosis}</td>
                        <td><span class="badge ${badgeClass}">${c.status}</span></td>
                        <td>${c.created_at}</td>
                    </tr>
                `;
            });
        }
    } catch (err) {
        alert(`Failed to load claims: ${err.message}`);
    } finally {
        hideLoader();
    }
}

// Init Reviewer Dashboard
async function initReviewerDashboard() {
    showLoader("Loading pending claims...");
    try {
        const claims = await apiCall("/api/reviewer/claims");
        const tbody = document.getElementById("reviewer-claims-table");
        tbody.innerHTML = "";
        
        // Stats
        document.getElementById("stat-rev-total").textContent = claims.length;
        document.getElementById("stat-rev-pending").textContent = claims.filter(c => c.status === "Submitted" || c.status === "Under Review").length;
        document.getElementById("stat-rev-escalated").textContent = claims.filter(c => c.status === "Escalated").length;
        
        if (claims.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--text-muted)">No claims in the system.</td></tr>`;
        } else {
            claims.forEach(c => {
                const badgeClass = `badge-${c.status.toLowerCase().replace(" ", "")}`;
                tbody.innerHTML += `
                    <tr>
                        <td style="font-weight:700; color:var(--primary-blue)">${c.claim_id}</td>
                        <td>${c.customer_id}</td>
                        <td>${c.plan_id.replace("_", " ").toUpperCase()}</td>
                        <td>${c.claim_amount.toLocaleString()} INR</td>
                        <td><span class="badge ${badgeClass}">${c.status}</span></td>
                        <td>${c.created_at}</td>
                        <td>
                            <button class="btn btn-primary btn-sm" onclick="viewClaimPreassessment('${c.claim_id}')">
                                <i class="fas fa-chart-bar"></i> Pre-Assess
                            </button>
                        </td>
                    </tr>
                `;
            });
        }
    } catch (err) {
        alert(`Failed to load dashboard: ${err.message}`);
    } finally {
        hideLoader();
    }
}

// Claim wizard initialization
async function initClaimWizard() {
    STATE.currentWizardStep = 1;
    STATE.submittingClaimId = null;
    updateWizardUI();
    
    // Clear forms
    document.getElementById("claim-details-form").reset();
    document.getElementById("wizard-checklist-container").innerHTML = "";
    
    // Load plans dropdown
    try {
        const plans = await apiCall("/api/claims/plans");
        const select = document.getElementById("wizard-plan-id");
        select.innerHTML = '<option value="">Select Insured Plan</option>';
        plans.forEach(p => {
            select.innerHTML += `<option value="${p.plan_id}">${p.plan_name}</option>`;
        });
    } catch (err) {
        console.error("Failed to load plans:", err);
    }
}

function updateWizardUI() {
    // Show/hide content panels
    document.querySelectorAll(".wizard-content").forEach((panel, idx) => {
        if (idx + 1 === STATE.currentWizardStep) {
            panel.style.display = "block";
        } else {
            panel.style.display = "none";
        }
    });
    
    // Update step list markers
    document.querySelectorAll(".wizard-step").forEach((step, idx) => {
        step.classList.remove("active", "completed");
        if (idx + 1 === STATE.currentWizardStep) {
            step.classList.add("active");
        } else if (idx + 1 < STATE.currentWizardStep) {
            step.classList.add("completed");
        }
    });
}

// Handle Wizard Details Submission (Step 1)
async function submitWizardDetails() {
    const form = document.getElementById("claim-details-form");
    if (!form.reportValidity()) return;
    
    showLoader("Initiating claim entry...");
    
    const formData = new FormData(form);
    formData.append("customer_id", STATE.user.user_id);
    
    try {
        const claim = await apiCall("/api/claims/submit", {
            method: "POST",
            body: formData
        });
        
        STATE.submittingClaimId = claim.claim_id;
        
        // Load checklist for Step 2
        await loadWizardChecklist(claim.claim_type);
        
        STATE.currentWizardStep = 2;
        updateWizardUI();
    } catch (err) {
        alert(`Failed to submit claim details: ${err.message}`);
    } finally {
        hideLoader();
    }
}

// Load checklists dynamically
async function loadWizardChecklist(claimType) {
    try {
        const checklist = await apiCall(`/api/claims/checklists?claim_type=${claimType}`);
        const container = document.getElementById("wizard-checklist-container");
        container.innerHTML = "";
        
        checklist.forEach(item => {
            const star = item.is_mandatory.toString() === "true" ? '<span class="mandatory-star">*</span>' : '';
            container.innerHTML += `
                <div class="checklist-item-row" id="doc-row-${item.document_type}">
                    <div class="checklist-item-info">
                        <i class="fas fa-file-alt text-muted" id="icon-${item.document_type}" style="font-size:1.4rem"></i>
                        <div>
                            <div style="font-weight:600">${item.display_name} ${star}</div>
                            <div style="font-size:0.8rem; color:var(--text-muted)">${item.is_mandatory.toString() === "true" ? 'Mandatory Requirement' : 'Optional document'}</div>
                        </div>
                    </div>
                    <div class="file-input-wrapper">
                        <button class="btn btn-secondary btn-sm" id="btn-upload-${item.document_type}">
                            <i class="fas fa-upload"></i> Upload
                        </button>
                        <input type="file" id="file-${item.document_type}" onchange="handleFileSelected('${item.document_type}', this)" accept=".pdf,.png,.jpg,.jpeg">
                    </div>
                </div>
            `;
        });
    } catch (err) {
        console.error("Failed to load checklist:", err);
    }
}

// Upload file triggered immediately on file select
async function handleFileSelected(docType, inputElement) {
    if (!inputElement.files || inputElement.files.length === 0) return;
    
    const file = inputElement.files[0];
    const row = document.getElementById(`doc-row-${docType}`);
    const button = document.getElementById(`btn-upload-${docType}`);
    const icon = document.getElementById(`icon-${docType}`);
    
    button.disabled = true;
    button.innerHTML = `<i class="loader-spinner" style="width:14px; height:14px"></i> Processing...`;
    
    const formData = new FormData();
    formData.append("claim_id", STATE.submittingClaimId);
    formData.append("document_type", docType);
    formData.append("file", file);
    
    try {
        await apiCall("/api/claims/upload", {
            method: "POST",
            body: formData
        });
        
        // Update UI state to complete
        button.innerHTML = `<i class="fas fa-check"></i> Uploaded`;
        button.className = "btn btn-sm btn-secondary";
        button.style.backgroundColor = "rgba(16, 185, 129, 0.15)";
        button.style.color = "#059669";
        button.style.borderColor = "#059669";
        
        icon.className = "fas fa-check-circle";
        icon.style.color = "#10B981";
        
    } catch (err) {
        alert(`Failed to upload ${file.name}: ${err.message}`);
        button.disabled = false;
        button.innerHTML = `<i class="fas fa-upload"></i> Upload`;
    }
}

// Completes the wizard (Step 3)
function completeWizard() {
    alert("Claim pre-assessment has been queued. Reviewer will evaluate your submitted documents shortly!");
    showScreen("screen-customer-dashboard");
}

// View Pre-assessment (Transition to reviewer view)
function viewClaimPreassessment(claimId) {
    STATE.activeClaimId = claimId;
    showScreen("screen-reviewer-claim-view");
}

// Initialise review screen and pull AI report
async function initClaimPreassessment() {
    showLoader("Analyzing policy constraints & synthesizing pre-assessment report...");
    try {
        // 1. Load basic claim data
        const claim = await apiCall(`/api/claims/${STATE.activeClaimId}`);
        document.getElementById("rev-claim-id").textContent = claim.claim_id;
        document.getElementById("rev-patient-name").textContent = claim.customer_id;
        document.getElementById("rev-plan-id").textContent = claim.plan_id.replace("_", " ").toUpperCase();
        document.getElementById("rev-claim-amount").textContent = `${claim.claim_amount.toLocaleString()} INR`;
        document.getElementById("rev-diagnosis").textContent = claim.diagnosis;
        document.getElementById("rev-hospital").textContent = claim.hospital_name;
        
        // Render uploaded docs list
        const docsList = document.getElementById("rev-uploaded-docs-list");
        docsList.innerHTML = "";
        
        if (!claim.documents || claim.documents.length === 0) {
            docsList.innerHTML = `<div style="color:var(--text-muted); font-size:0.9rem">No documents uploaded.</div>`;
        } else {
            claim.documents.forEach(d => {
                docsList.innerHTML += `
                    <div class="doc-item-view">
                        <div>
                            <i class="fas fa-file-pdf" style="color:var(--primary-red); margin-right:8px"></i>
                            <strong>${d.classified_type.replace("_", " ").toUpperCase()}</strong>
                            <div style="font-size:0.75rem; color:var(--text-muted); margin-left: 20px">${d.filename} (${(d.file_size / 1024).toFixed(1)} KB)</div>
                        </div>
                        <button class="btn btn-secondary btn-sm" onclick="showDocumentTextModal('${d.filename}', \`${escapeText(d.extracted_text)}\`)">
                            <i class="fas fa-eye"></i> View Text
                        </button>
                    </div>
                `;
            });
        }

        // 2. Fetch Preassessment JSON
        const report = await apiCall(`/api/reviewer/preassess/${STATE.activeClaimId}`);
        renderPreassessmentReport(report);

    } catch (err) {
        alert(`Pre-assessment failed: ${err.message}`);
        showScreen("screen-reviewer-dashboard");
    } finally {
        hideLoader();
    }
}

// Escapes special characters for JS string interpolation in HTML
function escapeText(str) {
    if (!str) return "No text extracted.";
    return str.replace(/\\/g, '\\\\')
              .replace(/`/g, '\\`')
              .replace(/\$/g, '\\$')
              .replace(/"/g, '&quot;')
              .replace(/'/g, '&#39;');
}

// Displays extracted OCR text modal
function showDocumentTextModal(filename, text) {
    document.getElementById("modal-doc-title").textContent = filename;
    document.getElementById("modal-doc-text").textContent = text || "No text extracted from this document.";
    document.getElementById("doc-text-modal").style.display = "flex";
}

function closeDocTextModal() {
    document.getElementById("doc-text-modal").style.display = "none";
}

// Renders report findings and recommendations
function renderPreassessmentReport(report) {
    // Recommendation block
    const recDiv = document.getElementById("ai-recommendation-container");
    let recClass = "rec-ready";
    let recText = report.recommendation || "Ready for Review";
    
    if (recText === "Need Additional Documents") {
        recClass = "rec-documents";
    } else if (recText === "Escalate") {
        recClass = "rec-escalate";
    }
    
    recDiv.className = `recommendation-block ${recClass}`;
    recDiv.innerHTML = `<i class="fas fa-robot"></i> AI RECOMMENDATION: ${recText.toUpperCase()}`;

    // Checklist Summary
    const checkTbody = document.getElementById("report-checklist-tbody");
    checkTbody.innerHTML = "";
    (report.missing_documents || []).forEach(doc => {
        const isMissing = doc.status.includes("Missing");
        const dotColor = isMissing ? (doc.is_mandatory ? "#EF4444" : "#F59E0B") : "#10B981";
        const textStyle = isMissing && doc.is_mandatory ? "font-weight:700; color:#EF4444" : "";
        
        checkTbody.innerHTML += `
            <tr>
                <td style="${textStyle}">${doc.display_name} ${doc.is_mandatory ? '<span class="mandatory-star">*</span>' : ''}</td>
                <td><span style="font-weight:600; color:${dotColor}">${doc.status}</span></td>
            </tr>
        `;
    });

    // Coverage parameters
    const check = report.coverage_check || {};
    document.getElementById("check-limit").textContent = `${(check.coverage_limit || 0).toLocaleString()} INR`;
    document.getElementById("check-amount").textContent = `${(check.claim_amount || 0).toLocaleString()} INR`;
    document.getElementById("check-copay").textContent = `${check.copay_percentage || 0}%`;
    
    const limitStatus = document.getElementById("check-limit-status");
    if (check.is_valid) {
        limitStatus.innerHTML = `<span style="color:#10B981; font-weight:600"><i class="fas fa-check-circle"></i> Satisfied</span>`;
    } else {
        limitStatus.innerHTML = `<span style="color:#EF4444; font-weight:600"><i class="fas fa-exclamation-triangle"></i> Exceeded Limit</span>`;
    }

    // Policy Findings
    const findingsDiv = document.getElementById("report-findings-container");
    findingsDiv.innerHTML = "";
    
    if (!report.policy_findings || report.policy_findings.length === 0) {
        findingsDiv.innerHTML = `<div class="assessment-finding finding-success"><i class="fas fa-check-circle"></i> No policy breaches detected.</div>`;
    } else {
        report.policy_findings.forEach(f => {
            let icon = "fa-info-circle";
            let fClass = "finding-info";
            if (f.status === "warning" || f.status === "error") {
                icon = "fa-exclamation-triangle";
                fClass = "finding-warning";
            } else if (f.status === "success") {
                icon = "fa-check-circle";
                fClass = "finding-success";
            }
            
            findingsDiv.innerHTML += `
                <div class="assessment-finding ${fClass}">
                    <i class="fas ${icon}" style="margin-top: 3px"></i>
                    <div>${f.message}</div>
                </div>
            `;
        });
    }

    // RAG policy contextual segments
    const ragDiv = document.getElementById("report-rag-context-container");
    ragDiv.innerHTML = "";
    if (!report.rag_context || report.rag_context.length === 0) {
        ragDiv.innerHTML = `<div style="color:var(--text-muted); font-size:0.85rem">No relevant policy segments retrieved.</div>`;
    } else {
        report.rag_context.forEach(c => {
            ragDiv.innerHTML += `
                <div class="citation-box">
                    <strong>Source File: ${c.source}</strong>
                    <p style="margin-top:4px">${c.text}</p>
                </div>
            `;
        });
    }

    // Reviewer Notes
    document.getElementById("report-reviewer-notes").innerHTML = `
        <div style="background:rgba(28, 63, 148, 0.03); border-left:4px solid var(--primary-blue); padding:12px 16px; border-radius:4px; font-style:italic">
            "${report.reviewer_notes || "All parameters look consistent. Proceed with standard assessment protocols."}"
        </div>
    `;
}

// Reviewer decision submission
async function submitReviewerDecision(status) {
    const notes = document.getElementById("reviewer-action-notes").value;
    showLoader(`Submitting decision...`);
    try {
        await apiCall("/api/reviewer/status", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                claim_id: STATE.activeClaimId,
                status: status,
                notes: notes
            })
        });
        
        alert(`Claim ${STATE.activeClaimId} has been successfully marked as ${status}.`);
        showScreen("screen-reviewer-dashboard");
    } catch (err) {
        alert(`Failed to update status: ${err.message}`);
    } finally {
        hideLoader();
    }
}

// Settings initialization
function initSettingsScreen() {
    document.getElementById("settings-api-key").value = STATE.settings.api_key;
    document.getElementById("settings-mock-mode").checked = STATE.settings.use_mock_mode;
}

function saveSettings() {
    const key = document.getElementById("settings-api-key").value.strip();
    const mock = document.getElementById("settings-mock-mode").checked;
    
    STATE.settings.api_key = key;
    STATE.settings.use_mock_mode = mock;
    
    localStorage.setItem("gemini_api_key", key);
    localStorage.setItem("use_mock_mode", mock);
    
    alert("Settings updated successfully!");
    
    // Redirect back to dashboard depending on user role
    if (STATE.user) {
        if (STATE.user.role === "reviewer") {
            showScreen("screen-reviewer-dashboard");
        } else {
            showScreen("screen-customer-dashboard");
        }
    } else {
        showScreen("screen-login");
    }
}

// Loading UI Utility Helpers
function showLoader(message = "Loading...") {
    document.getElementById("loader-message").textContent = message;
    document.getElementById("loading-overlay").style.display = "flex";
}

function hideLoader() {
    document.getElementById("loading-overlay").style.display = "none";
}

// Window Onload Event hooks
window.addEventListener("DOMContentLoaded", () => {
    // Check theme
    const activeTheme = localStorage.getItem("theme") || "light";
    document.documentElement.setAttribute("data-theme", activeTheme);
    const icon = document.querySelector(".theme-toggle i");
    if (icon) {
        icon.className = activeTheme === "dark" ? "fas fa-sun" : "fas fa-moon";
    }

    // Auto login check
    const session = localStorage.getItem("user_session");
    if (session) {
        STATE.user = JSON.parse(session);
        if (STATE.user.role === "reviewer") {
            showScreen("screen-reviewer-dashboard");
        } else {
            showScreen("screen-customer-dashboard");
        }
    } else {
        showScreen("screen-login");
    }

    // Login Form bindings
    const loginForm = document.getElementById("login-form");
    if (loginForm) {
        loginForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const email = document.getElementById("login-email").value;
            const pass = document.getElementById("login-password").value;
            // The role is selected based on active login tab
            const role = document.querySelector(".auth-tab.active").dataset.role;
            handleLogin(email, pass, role);
        });
    }
    
    // Auth Tabs bindings
    document.querySelectorAll(".auth-tab").forEach(tab => {
        tab.addEventListener("click", () => {
            document.querySelectorAll(".auth-tab").forEach(t => t.classList.remove("active"));
            tab.classList.add("active");
        });
    });
});
