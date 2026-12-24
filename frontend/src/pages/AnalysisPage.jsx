import { FileText, LoaderCircle, Sparkles, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import ProgressBar from "../components/ProgressBar";
import { request } from "../services/api";

export default function AnalysisPage() {
  const [text, setText] = useState(""); const [level, setLevel] = useState("intermediate"); const [file, setFile] = useState(null);
  const [result, setResult] = useState(null); const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const fileInput = useRef();
  const submit = async (event) => { event.preventDefault(); setError(""); setBusy(true); try {
    let data;
    if (file) { const form = new FormData(); form.append("file", file); form.append("level", level); data = await request("post", "/analyze", form, { headers: { "Content-Type": "multipart/form-data" } }); }
    else data = await request("post", "/analyze", { text, level, name: "Manual academic note" });
    setResult(data);
  } catch (err) { setError(err.message); } finally { setBusy(false); } };
  const detection = result?.detection;
  return <section className="page-wrap"><header className="page-heading"><div><p className="eyebrow">AI ACADEMIC WORKSPACE</p><h1>Understand the material, not just the words.</h1><p>Upload a document or paste your text. EduMind will summarize, explain, and create a study path.</p></div></header>
    <div className="analysis-flow"><span>1 · Add material</span><span>2 · Analyze</span><span>3 · Review concepts</span><span>4 · Practise</span><span>5 · Learn with support</span></div>
    <div className="tool-layout"><form className="panel tool-form" onSubmit={submit}><div className="panel-head"><div><p className="eyebrow">INPUT</p><h2>Analyze academic text</h2></div><span className="word-count">{text.trim() ? text.trim().split(/\s+/).length : 0} words</span></div>
      <textarea value={text} onChange={(e) => { setText(e.target.value); setFile(null); }} placeholder="Paste lecture notes, a research excerpt, or a study chapter here…" aria-label="Academic text" />
      <input ref={fileInput} className="hidden" type="file" accept=".pdf,.docx,.txt" onChange={(e) => { setFile(e.target.files?.[0]); setText(""); }} />
      <button type="button" className="upload-field" onClick={() => fileInput.current.click()}><UploadCloud size={21} /><span>{file ? file.name : "Upload PDF, DOCX, or TXT"}</span><small>40 MB max</small></button>
      <div><label className="field-label">Explanation depth</label><div className="segmented">{["beginner", "intermediate", "advanced"].map((item) => <button type="button" className={level === item ? "selected" : ""} onClick={() => setLevel(item)} key={item}>{item}</button>)}</div></div>
      {error && <div className="notice error">{error}</div>}
      <button className="primary-action w-full justify-center" disabled={busy || (!text.trim() && !file)}>{busy ? <><LoaderCircle className="spin" size={19} />Analyzing your material…</> : <><Sparkles size={19} />Create study report</>}</button>
    </form>
    <section className="panel report-panel">{!result ? <div className="empty-state"><div className="empty-icon"><FileText /></div><h2>Your academic report will appear here</h2><p>Get a summary, AI-writing estimate, key concepts, adapted explanation, and practice questions in one connected flow.</p></div> : <>
      <div className="panel-head"><div><p className="eyebrow">ANALYSIS COMPLETE</p><h2>{result.document.filename}</h2></div><span className="success-badge">Ready to study</span></div>
      <div className="detection-card"><div><span>AI-writing estimate</span><strong>{detection.ai_probability}%</strong></div><ProgressBar label={detection.label.replaceAll("_", " ")} value={detection.ai_probability} caption={`${detection.confidence}% confidence`} tone="lavender" /><p>{detection.explanation}</p></div>
      <article className="report-section"><h3>Concise summary</h3><p>{result.analysis.summary}</p></article>
      <article className="report-section"><h3>Key ideas to remember</h3><ul>{result.analysis.key_points.map((point) => <li key={point}>{point}</li>)}</ul></article><article className="report-section"><h3>Detected topics</h3><div className="topic-chips">{result.analysis.keywords.map((item) => <span key={item.term}>{item.term}<small>{item.count}</small></span>)}</div></article>
      <article className="report-section soft"><h3>Explanation for your selected level</h3><p>{result.analysis.explanation}</p></article>
      <div className="report-footer"><span>{result.analysis.study_questions.length} practice questions generated</span><Link to={`/study?document=${result.document.id}`} className="secondary-action">Practise now</Link></div>
    </>}</section></div>
  </section>;
}


