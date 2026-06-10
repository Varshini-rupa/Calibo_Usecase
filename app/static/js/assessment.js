/**
 * assessment.js
 * ─────────────────────────────────────────────
 * Handles the AI Pre-Assessment report screen:
 *   - Load claim details for reviewer
 *   - Fetch AI pre-assessment JSON from backend
 *   - Render:
 *       • Uploaded documents list
 *       • AI Recommendation badge
 *       • Document checklist table
 *       • Coverage parameters
 *       • Policy findings
 *       • RAG policy citations
 *       • Reviewer notes
 */

// ─────────────────────────────────────────────
// INIT — Called when reviewer opens a claim
// ─────────────────────────────────────────────
window.initClaimPreassessment = async function() {
    showLoader("Analyzing policy constraints & synthesizing pre-assessment report...");
    try {
        // 1. Load basic claim data
        const claim = await apiCall(`/api/claims/${STATE.activeClaimId}`);
        _populateClaimHeader(claim);
        _renderUploadedDocs(claim.documents || []);

        // 2. Fetch AI pre-assessment report
        const report = await apiCall(`/api/reviewer/preassess/${STATE.activeClaimId}`);
        _renderPreassessmentReport(report);

    } catch (err) {
        console.error("[Assessment] Failed:", err);
        alert(`Pre-assessment failed: ${err.message}`);
        showScreen("screen-reviewer-dashboard");
    } finally {
        hideLoader();
    }
};

// ─────────────────────────────────────────────
// PRIVATE — Populate claim header fields
// ─────────────────────────────────────────────
function _populateClaimHeader(claim) {
    _setEl("rev-claim-id",     claim.claim_id);
    _setEl("rev-patient-name", claim.customer_id);
    _setEl("rev-plan-id",      claim.plan_id?.replace("_", " ").toUpperCase() || "-");
    _setEl("rev-claim-amount", `₹${Number(claim.claim_amount).toLocaleString()}`);
    _setEl("rev-diagnosis",    claim.diagnosis || "-");
    _setEl("rev-hospital",     claim.hospital_name || claim.hospital_id || "-");
}

// ─────────────────────────────────────────────
// PRIVATE — Render uploaded documents list
// ─────────────────────────────────────────────
function _renderUploadedDocs(documents) {
    const docsList = document.getElementById("rev-uploaded-docs-list");
    if (!docsList) return;
    docsList.innerHTML = "";

    if (!documents.length) {
        docsList.innerHTML = `<div style="color:var(--text-muted);font-size:0.9rem">No documents uploaded.</div>`;
        return;
    }

    documents.forEach(d => {
        const sizeKb = d.file_size ? `(${(d.file_size / 1024).toFixed(1)} KB)` : "";
        const docType = d.classified_type?.replace(/_/g, " ").toUpperCase() || "DOCUMENT";
        docsList.innerHTML += `
            <div class="doc-item-view">
                <div>
                    <i class="fas fa-file-pdf" style="color:var(--primary-red);margin-right:8px"></i>
                    <strong>${docType}</strong>
                    <div style="font-size:0.75rem;color:var(--text-muted);margin-left:20px">
                        ${d.filename} ${sizeKb}
                    </div>
                </div>
                <button class="btn btn-secondary btn-sm"
                    onclick="showDocumentTextModal('${d.filename}', \`${escapeText(d.extracted_text)}\`)">
                    <i class="fas fa-eye"></i> View Text
                </button>
            </div>`;
    });
}

// ─────────────────────────────────────────────
// PRIVATE — Render full AI pre-assessment report
// ─────────────────────────────────────────────
function _renderPreassessmentReport(report) {
    _renderRecommendation(report.recommendation);
    _renderDocumentChecklist(report.missing_documents || []);
    _renderDocumentStatusList(report.document_status || []);
    _renderCoverageCheck(report.coverage_check || {});
    _renderPolicyFindings(report.policy_findings || []);
    _renderRAGContext(report.rag_context || []);
    _renderReviewerNotes(report.reviewer_notes);
    _renderXAI(report);
}

// AI Recommendation badge
function _renderRecommendation(recommendation) {
    const recDiv = document.getElementById("ai-recommendation-container");
    if (!recDiv) return;

    const recText = recommendation || "Ready for Review";
    const classMap = {
        "Need Additional Documents": "rec-documents",
        "Escalate":                  "rec-escalate",
        "Ready for Review":          "rec-ready"
    };
    const iconMap = {
        "Need Additional Documents": "fa-folder-open",
        "Escalate":                  "fa-exclamation-triangle",
        "Ready for Review":          "fa-check-circle"
    };

    const recClass = classMap[recText] || "rec-ready";
    const icon     = iconMap[recText]  || "fa-robot";

    recDiv.className = `recommendation-block ${recClass}`;
    recDiv.innerHTML = `<i class="fas ${icon}"></i> AI RECOMMENDATION: ${recText.toUpperCase()}`;
}

// Document checklist table (mandatory doc status)
function _renderDocumentChecklist(missingDocs) {
    const tbody = document.getElementById("report-checklist-tbody");
    if (!tbody) return;
    tbody.innerHTML = "";

    if (!missingDocs.length) {
        tbody.innerHTML = `<tr><td colspan="2" style="color:var(--text-muted)">No checklist data.</td></tr>`;
        return;
    }

    missingDocs.forEach(doc => {
        const isMissing  = doc.status?.includes("Missing");
        const dotColor   = isMissing ? (doc.is_mandatory ? "#EF4444" : "#F59E0B") : "#10B981";
        const textStyle  = isMissing && doc.is_mandatory ? "font-weight:700;color:#EF4444" : "";
        const star       = doc.is_mandatory ? '<span class="mandatory-star">*</span>' : "";

        tbody.innerHTML += `
            <tr>
                <td style="${textStyle}">${doc.display_name} ${star}</td>
                <td><span style="font-weight:600;color:${dotColor}">${doc.status}</span></td>
            </tr>`;
    });
}

// Real document status from uploaded_documents_repository
function _renderDocumentStatusList(docStatus) {
    const container = document.getElementById("report-doc-status-container");
    if (!container || !docStatus.length) return;

    container.innerHTML = "";
    docStatus.forEach(d => {
        const isUploaded = d.status?.toLowerCase() === "uploaded";
        const color = isUploaded ? "#10B981" : "#EF4444";
        const icon  = isUploaded ? "fa-check-circle" : "fa-times-circle";
        container.innerHTML += `
            <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">
                <i class="fas ${icon}" style="color:${color}"></i>
                <span>${d.document}</span>
                <span style="margin-left:auto;font-weight:600;color:${color};font-size:0.85rem">${d.status}</span>
            </div>`;
    });
}

// Coverage parameters block
function _renderCoverageCheck(check) {
    _setEl("check-limit",  `₹${Number(check.coverage_limit || 0).toLocaleString()}`);
    _setEl("check-amount", `₹${Number(check.claim_amount   || 0).toLocaleString()}`);
    _setEl("check-copay",  `${check.copay_percentage || 0}%`);

    // Plan name if available
    if (check.plan_name) _setEl("check-plan-name", check.plan_name);

    const limitStatus = document.getElementById("check-limit-status");
    if (limitStatus) {
        limitStatus.innerHTML = check.is_valid
            ? `<span style="color:#10B981;font-weight:600"><i class="fas fa-check-circle"></i> Within Limit</span>`
            : `<span style="color:#EF4444;font-weight:600"><i class="fas fa-exclamation-triangle"></i> Exceeded / Not Covered</span>`;
    }
}

// Policy findings list
function _renderPolicyFindings(findings) {
    const container = document.getElementById("report-findings-container");
    if (!container) return;
    container.innerHTML = "";

    if (!findings.length) {
        container.innerHTML = `<div class="assessment-finding finding-success">
            <i class="fas fa-check-circle"></i> No policy breaches detected.</div>`;
        return;
    }

    findings.forEach(f => {
        const styleMap = {
            success: { icon: "fa-check-circle",       cls: "finding-success" },
            warning: { icon: "fa-exclamation-triangle", cls: "finding-warning" },
            error:   { icon: "fa-times-circle",        cls: "finding-warning" },
            info:    { icon: "fa-info-circle",         cls: "finding-info"    }
        };
        const s = styleMap[f.status] || styleMap.info;
        container.innerHTML += `
            <div class="assessment-finding ${s.cls}">
                <i class="fas ${s.icon}" style="margin-top:3px"></i>
                <div>${f.message}</div>
            </div>`;
    });
}

// RAG policy citations
function _renderRAGContext(ragContext) {
    const container = document.getElementById("report-rag-context-container");
    if (!container) return;
    container.innerHTML = "";

    if (!ragContext.length) {
        container.innerHTML = `<div style="color:var(--text-muted);font-size:0.85rem">
            No relevant policy segments retrieved.</div>`;
        return;
    }

    ragContext.forEach(c => {
        container.innerHTML += `
            <div class="citation-box">
                <strong>📄 Source: ${c.source}</strong>
                <p style="margin-top:4px">${c.text}</p>
            </div>`;
    });
}

// Reviewer notes
function _renderReviewerNotes(notes) {
    const el = document.getElementById("report-reviewer-notes");
    if (!el) return;
    el.innerHTML = `
        <div style="background:rgba(28,63,148,0.03);border-left:4px solid var(--primary-blue);
            padding:12px 16px;border-radius:4px;font-style:italic">
            "${notes || "All parameters look consistent. Proceed with standard assessment protocols."}"
        </div>`;
}

// XAI Report
function _renderXAI(report) {
    const el = document.getElementById("report-xai-container");
    if (!el) return;
    if (window.renderXAIReport && report.ml_analysis) {
        el.innerHTML = window.renderXAIReport(report.ml_analysis, report.xai_report, report.rai_audit);
    } else {
        el.innerHTML = "";
    }
}

// ─────────────────────────────────────────────
// SHARED DOM HELPER
// ─────────────────────────────────────────────
function _setEl(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
}
