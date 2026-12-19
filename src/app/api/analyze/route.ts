import { NextResponse } from "next/server";
import { SAMPLE_SHIPMENTS } from "@/lib/sampleShipments";
import { analyzeShipments } from "@/lib/scorEngine";
import { ShipmentRecord } from "@/lib/types";

export async function GET() {
  const report = analyzeShipments(SAMPLE_SHIPMENTS);
  return NextResponse.json(report);
}

export async function POST(request: Request) {
  try {
    const body = (await request.json()) as { shipments?: ShipmentRecord[] };
    const shipments = Array.isArray(body.shipments) ? body.shipments : SAMPLE_SHIPMENTS;
    const report = analyzeShipments(shipments);
    return NextResponse.json(report);
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Invalid shipment payload" },
      { status: 400 }
    );
  }
}
