import {
  CopilotReport,
  ExceptionAlert,
  ExceptionCategory,
  RemediationAction,
  SCORMetrics,
  Severity,
  ShipmentRecord,
} from "./types";

const CATEGORY_LEXICONS: Record<Exclude<ExceptionCategory, "on_track" | "eta_drift">, Record<string, number>> = {
  customs_hold: {
    customs: 2.4,
    hold: 1.8,
    inspection: 2.2,
    "x-ray": 2.4,
    "hs code": 2.5,
    "red channel": 2.9,
  },
  port_congestion: {
    congestion: 2.8,
    berth: 2.3,
    anchorage: 2.4,
    queue: 1.9,
    crane: 1.8,
    backlog: 2.3,
    "vessel waiting": 2.6,
  },
  transshipment_delay: {
    transshipment: 2.6,
    "missed connection": 2.9,
    feeder: 2.0,
    "blank sailing": 2.7,
    "omitted port": 2.8,
  },
  detention_demurrage_risk: {
    demurrage: 3.0,
    detention: 3.0,
    "free time": 2.4,
    "last free day": 3.0,
    lfd: 2.8,
    "pickup delayed": 2.2,
  },
  documentation_mismatch: {
    "bill of lading": 2.5,
    "b/l": 2.4,
    discrepancy: 2.7,
    amendment: 2.0,
    "telex release": 2.4,
    mismatch: 2.5,
  },
  temperature_excursion: {
    reefer: 2.5,
    temperature: 2.4,
    excursion: 2.9,
    "cold chain": 2.8,
    genset: 2.4,
    "out of range": 2.7,
  },
  carrier_capacity_roll: {
    "rolled over": 2.8,
    overbooked: 2.8,
    "shut out": 2.7,
    "space constraint": 2.6,
  },
};

const CATEGORY_TO_SCOR: Record<ExceptionCategory, ExceptionAlert["scor_attribute"]> = {
  customs_hold: "Reliability",
  port_congestion: "Responsiveness",
  transshipment_delay: "Agility",
  detention_demurrage_risk: "Cost",
  eta_drift: "Reliability",
  documentation_mismatch: "Reliability",
  temperature_excursion: "Asset Management",
  carrier_capacity_roll: "Agility",
  on_track: "Reliability",
};

const PLAYBOOKS: Record<
  Exclude<ExceptionCategory, "on_track">,
  {
    title: string;
    owner_role: string;
    sla_hours: number;
    savings_factor: number;
    scor_impact: string;
    steps: string[];
  }
> = {
  customs_hold: {
    title: "Expedite Customs Clearance & Pre-File Broker Packet",
    owner_role: "Customs & Trade Compliance Lead",
    sla_hours: 6,
    savings_factor: 0.65,
    scor_impact: "Protects Reliability (POF %) and caps demurrage accrual",
    steps: [
      "Audit HS classification, commercial invoice, and certificate of origin.",
      "Escalate pre-clearance packet with port customs broker prior to LFD cutoff.",
      "Reserve priority consignee warehouse receiving dock slot.",
    ],
  },
  port_congestion: {
    title: "Activate Port Diversion or Priority Berth/Rail Slot",
    owner_role: "Ocean Operations & Carrier Manager",
    sla_hours: 12,
    savings_factor: 0.5,
    scor_impact: "Improves Responsiveness (Order Cycle Time) and Agility",
    steps: [
      "Evaluate alternate discharge terminal or intermodal rail ramp.",
      "Split urgent SKUs to air-sea bridge or regional safety stock.",
      "Update downstream ERP promise dates to mitigate SLA penalties.",
    ],
  },
  transshipment_delay: {
    title: "Rebook Next-Available Feeder & Protect Downstream Assembly",
    owner_role: "Global Routing & Control Tower Lead",
    sla_hours: 8,
    savings_factor: 0.55,
    scor_impact: "Restores Agility (Upside Adaptability) and Reliability",
    steps: [
      "Lock confirmed space on next feeder sailing or partner vessel.",
      "Assess partial air uplift for high-margin backorder SKUs.",
      "Recalculate safety-stock days-of-supply at destination DC.",
    ],
  },
  detention_demurrage_risk: {
    title: "Execute Immediate Gate-Out & Chassis Dispatch Before LFD",
    owner_role: "Drayage & Yard Dispatch Coordinator",
    sla_hours: 4,
    savings_factor: 0.78,
    scor_impact: "Directly reduces Cost (D&D Exposure) and Asset Dwell Time",
    steps: [
      "Dispatch drayage carrier with pre-cleared terminal pickup slot.",
      "Request 48-hour free-time extension citing terminal congestion.",
      "Transload to regional cross-dock to accelerate empty return.",
    ],
  },
  documentation_mismatch: {
    title: "Issue Amended Bill of Lading & Telex Release Override",
    owner_role: "Export/Import Documentation Specialist",
    sla_hours: 4,
    savings_factor: 0.8,
    scor_impact: "Boosts Reliability (Documentation Accuracy %)",
    steps: [
      "Reconcile B/L weight, consignee tax ID, and packing list.",
      "Submit electronic telex release / manifest amendment via EDI.",
      "Confirm broker receipt of corrected packet before berth arrival.",
    ],
  },
  temperature_excursion: {
    title: "Quarantine Reefer Unit & Run Cold-Chain QA Protocol",
    owner_role: "Cold-Chain Quality & Risk Officer",
    sla_hours: 2,
    savings_factor: 0.6,
    scor_impact: "Protects Asset Management & prevents total cargo write-off",
    steps: [
      "Verify reefer genset power and setpoint with terminal ops.",
      "Pull continuous IoT trace to assess Mean Kinetic Temperature.",
      "Trigger backup replenishment order for compromised lots.",
    ],
  },
  carrier_capacity_roll: {
    title: "Shift Rolled Booking to Backup Contracted Carrier Allocation",
    owner_role: "Procurement & Capacity Planning Lead",
    sla_hours: 8,
    savings_factor: 0.52,
    scor_impact: "Raises Agility and preserves Delivery Commit Date",
    steps: [
      "Invoke secondary carrier contract allocation or spot NVOCC space.",
      "File carrier service-failure notice to waive roll-over storage fees.",
      "Re-sequence fulfillment schedule at destination facility.",
    ],
  },
  eta_drift: {
    title: "Re-Baseline Customer Promise Dates & Stage Buffer Inventory",
    owner_role: "Supply-Chain Control Tower Analyst",
    sla_hours: 12,
    savings_factor: 0.45,
    scor_impact: "Stabilizes Responsiveness and customer SLA communication",
    steps: [
      "Verify AIS vessel position against carrier schedule.",
      "Reallocate regional DC stock to cover near-term orders.",
      "Send proactive revised ETA notice to commercial teams.",
    ],
  },
};

export function classifyNotes(notes: string[]): {
  category: ExceptionCategory;
  confidence: number;
  signals: string[];
} {
  const normalized = notes.join(" | ").toLowerCase();
  if (!normalized.trim()) {
    return { category: "on_track", confidence: 0.9, signals: [] };
  }

  let bestCategory: ExceptionCategory = "on_track";
  let bestScore = 0;
  let bestSignals: string[] = [];

  for (const [category, lexicon] of Object.entries(CATEGORY_LEXICONS)) {
    let score = 0;
    const hits: string[] = [];
    for (const [phrase, weight] of Object.entries(lexicon)) {
      if (normalized.includes(phrase)) {
        score += weight;
        hits.push(phrase);
      }
    }
    if (score > bestScore) {
      bestScore = score;
      bestCategory = category as ExceptionCategory;
      bestSignals = hits;
    }
  }

  if (bestScore < 1.5) {
    return { category: "on_track", confidence: 0.78, signals: [] };
  }

  const confidence = Math.min(0.99, Number((0.5 + 0.49 * (1 - Math.exp(-0.42 * bestScore))).toFixed(3)));
  return { category: bestCategory, confidence, signals: bestSignals };
}

function hoursBetween(startIso: string, endIso: string): number {
  return Number(((Date.parse(endIso) - Date.parse(startIso)) / 3_600_000).toFixed(2));
}

export function analyzeShipments(shipments: ShipmentRecord[]): CopilotReport {
  const alerts: ExceptionAlert[] = [];

  for (const s of shipments) {
    const etaDrift = hoursBetween(s.planned_eta, s.actual_eta || s.predicted_eta);
    const dwellExcess = Math.max(0, s.current_dwell_hours - s.free_time_hours);
    const noteRes = classifyNotes(s.tracking_notes);
    const tempExcursion =
      s.temperature_c != null &&
      ((s.target_temp_min_c != null && s.temperature_c < s.target_temp_min_c) ||
        (s.target_temp_max_c != null && s.temperature_c > s.target_temp_max_c));

    const hasAnomaly =
      tempExcursion ||
      !s.docs_complete ||
      Boolean(s.transshipment_missed) ||
      etaDrift >= 18 ||
      dwellExcess > 0 ||
      noteRes.category !== "on_track";

    if (!hasAnomaly) continue;

    let category: ExceptionCategory = noteRes.category;
    if (tempExcursion) category = "temperature_excursion";
    else if (s.transshipment_missed) category = "transshipment_delay";
    else if (!s.docs_complete && category === "on_track") category = "documentation_mismatch";
    else if (dwellExcess >= 24) category = "detention_demurrage_risk";
    else if (category === "on_track" && etaDrift >= 18) category = "eta_drift";

    const excessDays = dwellExcess > 0 ? Math.max(1, dwellExcess / 24) : 0;
    const demurrageCost = excessDays * s.daily_demurrage_rate_usd;
    const slaPenalty = s.cargo_value_usd * Math.min(0.06, 0.0045 * Math.max(0, etaDrift / 24));
    const spoilage = tempExcursion ? s.cargo_value_usd * 0.22 : 0;
    const reroute =
      category === "transshipment_delay" || category === "carrier_capacity_roll"
        ? Math.max(450, s.freight_cost_usd * 0.18)
        : 0;
    const costAtRisk = Number((demurrageCost + slaPenalty + spoilage + reroute).toFixed(2));

    let severity: Severity = "low";
    const valueRatio = s.cargo_value_usd > 0 ? costAtRisk / s.cargo_value_usd : 0;
    if (tempExcursion || etaDrift >= 72 || dwellExcess >= 72 || costAtRisk >= 10000 || valueRatio >= 0.1) {
      severity = "critical";
    } else if (etaDrift >= 36 || dwellExcess >= 24 || costAtRisk >= 3500) {
      severity = "high";
    } else if (etaDrift >= 18 || dwellExcess > 0 || costAtRisk >= 800) {
      severity = "medium";
    }

    const signals = [...noteRes.signals];
    if (etaDrift >= 18) signals.push(`eta_drift:+${etaDrift.toFixed(1)}h`);
    if (dwellExcess > 0) signals.push(`dwell_over_free_time:${dwellExcess.toFixed(1)}h`);

    alerts.push({
      shipment_id: s.shipment_id,
      category,
      severity,
      eta_drift_hours: etaDrift,
      dwell_excess_hours: Number(dwellExcess.toFixed(2)),
      cost_at_risk_usd: costAtRisk,
      confidence: noteRes.confidence,
      scor_attribute: CATEGORY_TO_SCOR[category],
      summary: `${category.replace(/_/g, " ")} on ${s.lane} (${s.carrier}) — est. $${Math.round(costAtRisk).toLocaleString()} cost-at-risk.`,
      signals,
    });
  }

  const rank: Record<Severity, number> = { critical: 4, high: 3, medium: 2, low: 1 };
  alerts.sort((a, b) => rank[b.severity] - rank[a.severity] || b.cost_at_risk_usd - a.cost_at_risk_usd);

  const total = shipments.length;
  const onTimeCount = shipments.filter((s) => hoursBetween(s.planned_eta, s.actual_eta || s.predicted_eta) <= 12).length;
  const docsOkCount = shipments.filter((s) => s.docs_complete).length;
  const pofCount = shipments.filter((s) => {
    const drift = hoursBetween(s.planned_eta, s.actual_eta || s.predicted_eta);
    const alert = alerts.find((a) => a.shipment_id === s.shipment_id);
    return drift <= 12 && s.docs_complete && !s.transshipment_missed && alert?.category !== "temperature_excursion";
  }).length;

  const freightSpend = shipments.reduce((acc, s) => acc + s.freight_cost_usd, 0);
  const totalCostRisk = alerts.reduce((acc, a) => acc + a.cost_at_risk_usd, 0);
  const demurrageExposure = shipments.reduce((acc, s) => {
    const excess = Math.max(0, s.current_dwell_hours - s.free_time_hours);
    return acc + (excess > 0 ? Math.max(1, excess / 24) * s.daily_demurrage_rate_usd : 0);
  }, 0);

  const avgCycle =
    total > 0
      ? shipments.reduce((acc, s) => acc + Math.max(0, hoursBetween(s.planned_etd, s.actual_eta || s.predicted_eta) / 24), 0) /
        total
      : 0;
  const avgDrift =
    total > 0
      ? shipments.reduce((acc, s) => acc + hoursBetween(s.planned_eta, s.actual_eta || s.predicted_eta), 0) / total
      : 0;
  const avgDwell = total > 0 ? shipments.reduce((acc, s) => acc + s.current_dwell_hours, 0) / total : 0;

  const pofPct = total > 0 ? (pofCount / total) * 100 : 100;
  const agilityPenalties = alerts.filter((a) =>
    ["transshipment_delay", "carrier_capacity_roll", "port_congestion"].includes(a.category)
  ).length * 18;
  const agility = Math.max(10, Math.min(100, 100 - (agilityPenalties / Math.max(1, total)) * 1.5));
  const costRatio = freightSpend > 0 ? (totalCostRisk / freightSpend) * 100 : 0;
  const healthIndex =
    0.35 * pofPct +
    0.25 * Math.max(0, 100 - Math.min(100, Math.max(0, avgDrift) * 0.9)) +
    0.2 * agility +
    0.2 * Math.max(0, 100 - Math.min(100, costRatio * 0.8));

  const scor_metrics: SCORMetrics = {
    total_shipments: total,
    on_time_delivery_pct: Number(((onTimeCount / Math.max(1, total)) * 100).toFixed(1)),
    documentation_accuracy_pct: Number(((docsOkCount / Math.max(1, total)) * 100).toFixed(1)),
    perfect_order_fulfillment_pct: Number(pofPct.toFixed(1)),
    avg_order_fulfillment_cycle_days: Number(avgCycle.toFixed(2)),
    avg_eta_drift_hours: Number(avgDrift.toFixed(1)),
    avg_dwell_hours: Number(avgDwell.toFixed(1)),
    reroute_agility_score: Number(agility.toFixed(1)),
    total_freight_spend_usd: Number(freightSpend.toFixed(2)),
    total_cost_at_risk_usd: Number(totalCostRisk.toFixed(2)),
    demurrage_exposure_usd: Number(demurrageExposure.toFixed(2)),
    cost_at_risk_ratio_pct: Number(costRatio.toFixed(1)),
    overall_scor_health_index: Number(healthIndex.toFixed(1)),
  };

  const recommendations: RemediationAction[] = alerts.map((alert, idx) => {
    const playbook = PLAYBOOKS[alert.category === "on_track" ? "eta_drift" : alert.category];
    const sla = alert.severity === "critical" ? Math.max(1, Math.floor(playbook.sla_hours / 2)) : playbook.sla_hours;
    return {
      shipment_id: alert.shipment_id,
      priority: idx + 1,
      title: playbook.title,
      owner_role: playbook.owner_role,
      sla_hours: sla,
      action_steps: playbook.steps,
      estimated_cost_avoided_usd: Number((alert.cost_at_risk_usd * playbook.savings_factor).toFixed(2)),
      scor_impact: playbook.scor_impact,
      rationale: `Detected ${alert.category.replace(/_/g, " ")} (${alert.severity}) impacting SCOR ${alert.scor_attribute}.`,
    };
  });

  const potentialSavings = recommendations.reduce((acc, r) => acc + r.estimated_cost_avoided_usd, 0);
  const executive_summary =
    alerts.length === 0
      ? `All ${total} shipments are operating within SCOR thresholds (POF ${scor_metrics.perfect_order_fulfillment_pct}%).`
      : `Flagged ${alerts.length} exceptions across ${total} shipments with $${Math.round(totalCostRisk).toLocaleString()} cost-at-risk. Executing copilot playbooks can avoid ~$${Math.round(potentialSavings).toLocaleString()}.`;

  return {
    generated_at: new Date().toISOString(),
    scor_metrics,
    alerts,
    recommendations,
    executive_summary,
  };
}
