import type { Metadata } from "next";
import { Planner } from "@/components/Planner";

export const metadata: Metadata = { title: "Gezi planı – Seyyah" };

export default function PlanPage() {
  return <Planner />;
}
