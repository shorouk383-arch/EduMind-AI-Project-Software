import { ArrowUpRight } from "lucide-react";

export default function MetricCard({ label, value, note, accent = "mint" }) {
  return <article className={`metric-card metric-${accent}`}>
    <div className="flex items-start justify-between gap-2"><span>{label}</span><ArrowUpRight size={18} /></div>
    <strong>{value ?? "—"}</strong>
    {note && <p>{note}</p>}
  </article>;
}


