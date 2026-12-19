export type Severity = "low" | "medium" | "high" | "critical";

export type ExceptionCategory =
  | "customs_hold"
  | "port_congestion"
  | "transshipment_delay"
  | "detention_demurrage_risk"
  | "eta_drift"
  | "documentation_mismatch"
  | "temperature_excursion"
  | "carrier_capacity_roll"
  | "on_track";

export interface MilestoneEvent {
  timestamp: string;
  location: string;
  status_code: string;
  description: string;
  dwell_hours: number;
}

export interface ShipmentRecord {
  shipment_id: string;
  lane: string;
  origin_port: string;
  destination_port: string;
  carrier: string;
  mode: "ocean" | "air" | "multimodal";
  planned_etd: string;
  planned_eta: string;
  predicted_eta: string;
  actual_eta?: string | null;
  cargo_value_usd: number;
  freight_cost_usd: number;
  daily_demurrage_rate_usd: number;
  free_time_hours: number;
  current_dwell_hours: number;
  transshipment_missed?: boolean;
  docs_complete: boolean;
  temperature_c?: number | null;
  target_temp_min_c?: number | null;
  target_temp_max_c?: number | null;
  tracking_notes: string[];
  milestones?: MilestoneEvent[];
}

export interface ExceptionAlert {
  shipment_id: string;
  category: ExceptionCategory;
  severity: Severity;
  eta_drift_hours: number;
  dwell_excess_hours: number;
  cost_at_risk_usd: number;
  confidence: number;
  scor_attribute: "Reliability" | "Responsiveness" | "Agility" | "Cost" | "Asset Management";
  summary: string;
  signals: string[];
}

export interface RemediationAction {
  shipment_id: string;
  priority: number;
  title: string;
  owner_role: string;
  sla_hours: number;
  action_steps: string[];
  estimated_cost_avoided_usd: number;
  scor_impact: string;
  rationale: string;
}

export interface SCORMetrics {
  total_shipments: number;
  on_time_delivery_pct: number;
  documentation_accuracy_pct: number;
  perfect_order_fulfillment_pct: number;
  avg_order_fulfillment_cycle_days: number;
  avg_eta_drift_hours: number;
  avg_dwell_hours: number;
  reroute_agility_score: number;
  total_freight_spend_usd: number;
  total_cost_at_risk_usd: number;
  demurrage_exposure_usd: number;
  cost_at_risk_ratio_pct: number;
  overall_scor_health_index: number;
}

export interface CopilotReport {
  generated_at: string;
  scor_metrics: SCORMetrics;
  alerts: ExceptionAlert[];
  recommendations: RemediationAction[];
  executive_summary: string;
}
