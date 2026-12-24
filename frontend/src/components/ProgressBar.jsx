export default function ProgressBar({ label, value, caption, tone = "indigo" }) {
  return <div className="progress-row">
    <div className="flex justify-between gap-4 text-sm"><span>{label}</span><strong>{caption || `${Math.round(value)}%`}</strong></div>
    <div className="progress-track"><span className={`progress-fill ${tone}`} style={{ width: `${Math.max(4, Math.min(100, value))}%` }} /></div>
  </div>;
}


