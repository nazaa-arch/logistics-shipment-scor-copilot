"use client";

import { useMemo, useState } from "react";
import { SAMPLE_SHIPMENTS } from "@/lib/sampleShipments";
import { analyzeShipments, classifyNotes } from "@/lib/scorEngine";
import { Severity } from "@/lib/types";

export default function ControlTowerPage() {
  const [severityFilter, setSeverityFilter] = useState<string>("all");
  const [noteInput, setNoteInput] = useState<string>(
    "Customs hold at transshipment hub: red channel X-ray inspection and HS code mismatch."
  );

  const report = useMemo(() => analyzeShipments(SAMPLE_SHIPMENTS), []);
  const notePrediction = useMemo(() => classifyNotes([noteInput]), [noteInput]);

  const filteredAlerts = useMemo(() => {
    if (severityFilter === "all") return report.alerts;
    return report.alerts.filter((alert) => alert.severity === (severityFilter as Severity));
  }, [report.alerts, severityFilter]);

  const m = report.scor_metrics;

  return (
    <main className="container">
      <header className="header">
        <div>
          <span className="eyebrow">SCOR Supply-Chain Control Tower</span>
          <h1>Logistics Shipment-Exception &amp; SCOR AI Copilot</h1>
          <p className="subtitle">
            Real-time ETA drift detection, NLP tracking-note triage, demurrage cost-at-risk
            scoring, and prioritized remediation playbooks.
          </p>
        </div>
      </header>

      <section className="summary-banner" aria-label="Executive summary">
        <strong>Copilot Briefing:</strong> {report.executive_summary}
      </section>

      <section className="kpi-grid" aria-label="SCOR KPI summary">
        <article className="kpi-card">
          <div className="kpi-label">SCOR Health Index</div>
          <div className="kpi-value">{m.overall_scor_health_index}/100</div>
          <div className="kpi-sub">{m.total_shipments} active shipments monitored</div>
        </article>
        <article className="kpi-card">
          <div className="kpi-label">Perfect Order Fulfillment (POF)</div>
          <div className="kpi-value">{m.perfect_order_fulfillment_pct}%</div>
          <div className="kpi-sub">
            OTD {m.on_time_delivery_pct}% · Docs {m.documentation_accuracy_pct}%
          </div>
        </article>
        <article className="kpi-card">
          <div className="kpi-label">Total Cost-at-Risk</div>
          <div className="kpi-value">${m.total_cost_at_risk_usd.toLocaleString()}</div>
          <div className="kpi-sub">
            D&amp;D Exposure: ${m.demurrage_exposure_usd.toLocaleString()}
          </div>
        </article>
        <article className="kpi-card">
          <div className="kpi-label">Avg Order Cycle &amp; Drift</div>
          <div className="kpi-value">{m.avg_order_fulfillment_cycle_days}d</div>
          <div className="kpi-sub">
            Avg ETA drift +{m.avg_eta_drift_hours}h · Agility {m.reroute_agility_score}/100
          </div>
        </article>
      </section>

      <section className="panel" aria-labelledby="exceptions-heading">
        <div className="panel-header">
          <h2 id="exceptions-heading">Detected Shipment Exceptions ({filteredAlerts.length})</h2>
          <div className="controls">
            <label htmlFor="severity-select" className="kpi-label">
              Filter severity:
            </label>
            <select
              id="severity-select"
              className="input"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
            >
              <option value="all">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
        </div>

        <div
          tabIndex={0}
          role="region"
          aria-labelledby="exceptions-table-caption"
          className="table-wrapper"
        >
          <table>
            <caption id="exceptions-table-caption">
              Active exception alerts ranked by severity and cost exposure
            </caption>
            <thead>
              <tr>
                <th>Shipment</th>
                <th>Category</th>
                <th>Severity</th>
                <th>SCOR Pillar</th>
                <th>ETA Drift</th>
                <th>Cost at Risk</th>
              </tr>
            </thead>
            <tbody>
              {filteredAlerts.map((alert) => (
                <tr key={alert.shipment_id}>
                  <th>{alert.shipment_id}</th>
                  <td>{alert.category.replace(/_/g, " ")}</td>
                  <td>
                    <span className={`badge badge-${alert.severity}`}>{alert.severity}</span>
                  </td>
                  <td>{alert.scor_attribute}</td>
                  <td>+{alert.eta_drift_hours}h</td>
                  <td>${alert.cost_at_risk_usd.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" aria-labelledby="nlp-heading">
        <div className="panel-header">
          <h2 id="nlp-heading">Interactive NLP Tracking-Note Classifier</h2>
        </div>
        <div className="controls">
          <input
            aria-label="Carrier tracking note"
            className="input"
            style={{ flex: "1 1 360px" }}
            value={noteInput}
            onChange={(e) => setNoteInput(e.target.value)}
            placeholder="Paste carrier EDI remark or port advisory..."
          />
          <div>
            <strong>Category:</strong> {notePrediction.category.replace(/_/g, " ")} ·{" "}
            <strong>Confidence:</strong> {Math.round(notePrediction.confidence * 100)}% ·{" "}
            <strong>Signals:</strong>{" "}
            {notePrediction.signals.length > 0 ? notePrediction.signals.join(", ") : "none"}
          </div>
        </div>
      </section>

      <section className="panel" aria-labelledby="playbooks-heading">
        <div className="panel-header">
          <h2 id="playbooks-heading">
            Actionable AI Remediation Playbooks ({report.recommendations.length})
          </h2>
        </div>
        <div className="playbook-grid">
          {report.recommendations.map((rec) => (
            <article key={rec.shipment_id} className="playbook-card">
              <div className="eyebrow">
                Priority #{rec.priority} · {rec.shipment_id}
              </div>
              <h3>{rec.title}</h3>
              <div className="playbook-meta">
                Owner: {rec.owner_role} · SLA: {rec.sla_hours}h · Est. Avoided: $
                {rec.estimated_cost_avoided_usd.toLocaleString()}
              </div>
              <div className="kpi-sub">{rec.scor_impact}</div>
              <ol className="playbook-steps">
                {rec.action_steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
