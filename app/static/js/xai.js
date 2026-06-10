/**
 * xai.js
 * ─────────────────────────────────────────────────────────────────
 * Frontend module for rendering Explainable AI (XAI) and 
 * Responsible AI (RAI) layers in the Claim Assessment view.
 */

window.renderXAIReport = function(mlAnalysis, xaiReport, raiAudit) {
    if (!mlAnalysis || !xaiReport) return '';

    let html = `
    <div class="xai-container" style="background: rgba(255,255,255,0.05); border-left: 4px solid var(--accent); padding: 20px; border-radius: 8px; margin-top: 25px;">
        <h3 style="color: var(--accent); margin-top: 0; display: flex; align-items: center; gap: 8px;">
            <i class="ri-brain-line"></i> AI Reasoning & Explainability (XAI)
        </h3>
        
        <div style="display: flex; gap: 20px; margin-top: 15px; flex-wrap: wrap;">
            
            <!-- ML Intelligence -->
            <div style="flex: 1; min-width: 250px; background: rgba(0,0,0,0.2); padding: 15px; border-radius: 8px;">
                <h4 style="color: var(--text-muted); margin-top: 0;">Intelligence Layers</h4>
                
                <div style="margin-bottom: 10px;">
                    <strong>Fraud Risk:</strong> 
                    <span style="color: ${mlAnalysis.fraud_detection.risk_level === 'High' ? 'var(--danger)' : 'var(--success)'}; font-weight: 600;">
                        ${mlAnalysis.fraud_detection.risk_level} (${mlAnalysis.fraud_detection.fraud_score}/100)
                    </span>
                    ${mlAnalysis.fraud_detection.reasons.length > 0 ? 
                        `<ul style="margin: 5px 0 0; padding-left: 20px; color: var(--text-muted); font-size: 0.9em;">
                            ${mlAnalysis.fraud_detection.reasons.map(r => `<li>${r}</li>`).join('')}
                        </ul>` : ''}
                </div>
                
                <div style="margin-bottom: 10px;">
                    <strong>Statistical Anomaly:</strong> 
                    <span style="color: ${mlAnalysis.anomaly_detection.is_anomaly ? 'var(--danger)' : 'var(--success)'}; font-weight: 600;">
                        ${mlAnalysis.anomaly_detection.is_anomaly ? 'Detected' : 'Normal'} (Score: ${mlAnalysis.anomaly_detection.anomaly_score})
                    </span>
                </div>
                
                <div>
                    <strong>NLP Consistency:</strong> 
                    <span style="color: ${mlAnalysis.nlp_consistency.is_consistent ? 'var(--success)' : 'var(--warning)'}; font-weight: 600;">
                        ${mlAnalysis.nlp_consistency.consistency_score}% Match
                    </span>
                </div>
            </div>

            <!-- XAI Reasoning Chain -->
            <div style="flex: 1.5; min-width: 300px; background: rgba(0,0,0,0.2); padding: 15px; border-radius: 8px;">
                <h4 style="color: var(--text-muted); margin-top: 0;">AI Reasoning Chain</h4>
                <p style="font-weight: 500; margin-bottom: 10px;">${xaiReport.decision_summary || 'Analysis complete.'}</p>
                <ol style="margin: 0; padding-left: 20px; color: var(--text-muted); font-size: 0.9em; line-height: 1.6;">
                    ${(xaiReport.reasoning_chain || []).map(step => `<li>${step}</li>`).join('')}
                </ol>
            </div>
        </div>

        <!-- Responsible AI Audit -->
        ${renderRAIAudit(raiAudit)}
    </div>
    `;

    return html;
}

function renderRAIAudit(raiAudit) {
    if (!raiAudit) return '';
    
    let html = `
    <div style="margin-top: 20px; padding-top: 15px; border-top: 1px solid rgba(255,255,255,0.1);">
        <h4 style="color: #a855f7; margin-top: 0; display: flex; align-items: center; gap: 8px;">
            <i class="ri-shield-check-line"></i> Responsible AI Audit
        </h4>
        
        ${raiAudit.bias_flags && raiAudit.bias_flags.length > 0 ? `
            <div style="background: rgba(234, 179, 8, 0.1); border-left: 3px solid #eab308; padding: 10px; border-radius: 4px; margin-bottom: 10px;">
                <strong style="color: #eab308; font-size: 0.9em;">Bias Warning:</strong>
                <ul style="margin: 5px 0 0; padding-left: 20px; color: var(--text-muted); font-size: 0.85em;">
                    ${raiAudit.bias_flags.map(f => `<li>${f}</li>`).join('')}
                </ul>
            </div>
        ` : `
            <div style="color: var(--success); font-size: 0.9em; margin-bottom: 10px;">
                <i class="ri-check-line"></i> No demographic bias detected in reasoning chain.
            </div>
        `}

        <div style="background: rgba(255,255,255,0.05); padding: 10px; border-radius: 4px; font-size: 0.85em; color: var(--text-muted);">
            <strong>Mandatory Disclaimers:</strong>
            <ul style="margin: 5px 0 0; padding-left: 20px;">
                ${(raiAudit.disclaimers || []).map(d => `<li>${d}</li>`).join('')}
            </ul>
        </div>
    </div>
    `;
    return html;
}
