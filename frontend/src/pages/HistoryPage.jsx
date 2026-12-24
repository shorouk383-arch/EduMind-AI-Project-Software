import { Clock3, PlayCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { request } from "../services/api";

export default function HistoryPage() {
  const [items, setItems] = useState([]); const [error, setError] = useState("");
  useEffect(() => { request("get", "/history").then(({ history }) => setItems(history)).catch((err) => setError(err.message)); }, []);
  return <section className="page-wrap"><header className="page-heading"><div><p className="eyebrow">LEARNING HISTORY</p><h1>Your recent learning activity.</h1><p>See the human-created explanations you have worked through.</p></div></header>{error && <div className="notice error">{error}</div>}<section className="panel"><div className="history-list">{items.map((item) => <article className="history-row" key={item.id}><div className="file-icon"><PlayCircle /></div><div><strong>{item.explanation?.title || "Learning activity"}</strong><p>{item.explanation?.teacher_name || "EduMind"} · {item.completion_percentage}% complete</p></div><time><Clock3 size={15} />{new Date(item.viewed_at).toLocaleDateString()}</time></article>)}</div>{!items.length && <div className="empty-state compact"><Clock3 /><h2>No activity recorded yet</h2><p>When you start a recommended explanation, it will appear here.</p></div>}</section></section>;
}


