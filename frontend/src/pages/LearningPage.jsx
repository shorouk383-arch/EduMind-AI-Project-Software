import { BarChart3, BookOpenCheck, BrainCircuit, ChevronRight, CircleAlert, Sparkles, Target, Trophy } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ProgressBar from "../components/ProgressBar";
import { fetchProtectedMedia, request } from "../services/api";

const isArabic = (value) => /[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]/.test(value || "");

function ProtectedVideo({ src, title }) {
  const [videoUrl, setVideoUrl] = useState("");
  useEffect(() => {
    let active = true; let objectUrl = "";
    const loadVideo = async () => { try { objectUrl = await fetchProtectedMedia(src); if (active) setVideoUrl(objectUrl); } catch { if (active) setVideoUrl(""); } };
    void loadVideo();
    return () => { active = false; if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [src]);
  return videoUrl ? <video controls preload="metadata" src={videoUrl} aria-label={`${title} video`} /> : <div className="video-placeholder"><Sparkles /><strong>Video not available yet</strong><small>MP4, WebM, or MOV · 200 MiB max</small></div>;
}

export function RecommendationsPage() {
  const [items, setItems] = useState([]); const [error, setError] = useState(""); const [notice, setNotice] = useState("");
  const load = () => request("get", "/recommendations").then((recommendationData) => setItems(recommendationData.recommendations)).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);
  const complete = async (id) => { try { await request("post", `/explanations/${id}/complete`, { completion_percentage: 100 }); setNotice("This explanation is now in your learning history."); } catch (err) { setError(err.message); } };
  return <section className="page-wrap"><header className="page-heading"><div><p className="eyebrow">PERSONALISED HUMAN SUPPORT</p><h1>Recommended for you.</h1><p>These are not popular videos. Each explanation is selected from your current understanding and performance.</p></div></header>{error && <div className="notice error">{error}</div>}{notice && <div className="notice success">{notice}</div>}
    <section className="recommendation-list">{items.map((item) => <article className="recommendation-card" key={`${item.profile.id}-${item.explanation.id}`}><div className="recommendation-media">{item.explanation.media_url && item.explanation.content_type === "video" ? <ProtectedVideo src={item.explanation.media_url} title={item.explanation.title} /> : <div className="video-placeholder"><Sparkles /><strong>Video not available yet</strong><small>MP4, WebM, or MOV · 200 MiB max</small></div>}</div><div className="recommendation-copy"><span className="match-badge">{item.recommendation_score}% match</span><h2>{item.explanation.title}</h2><p className="teacher-line">{item.teacher.name} · {item.explanation.duration_minutes} min · {item.explanation.difficulty_level}</p><p>{item.explanation.description}</p><div className="why-box"><strong>Why this was selected</strong><p>{item.recommendation_reason}</p></div><button className="primary-action" onClick={() => complete(item.explanation.id)}>Start explanation <ChevronRight size={17} /></button></div></article>)}</section>
    {!items.length && <div className="panel empty-state"><BrainCircuit /><h2>Personal recommendations are on their way</h2><p>Analyze material and answer its generated questions to build the profile that powers this page.</p></div>}
  </section>;
}

export function LearningPage() {
  const [profiles, setProfiles] = useState([]); const [statistics, setStatistics] = useState(null); const [error, setError] = useState(""); const navigate = useNavigate();
  useEffect(() => { request("get", "/learning-profile").then(({ profiles: items, statistics: stats }) => { setProfiles(items); setStatistics(stats); }).catch((err) => setError(err.message)); }, []);
  const weakest = profiles[0]; const needsPractice = profiles.filter((item) => item.performance_score < 70).slice(0, 3); const pageDirection = profiles.some((item) => isArabic(`${item.topic} ${item.subject}`)) ? "rtl" : "ltr";
  if (error) return <section className="page-wrap"><header className="page-heading"><div><p className="eyebrow">MY LEARNING WEAKNESSES</p><h1>Track your learning progress.</h1></div></header><div className="notice error">{error}</div></section>;
  if (!statistics || !statistics.total_answers) return <section className="page-wrap learning-dashboard"><header className="page-heading"><div><p className="eyebrow">MY LEARNING WEAKNESSES</p><h1>Track your learning progress.</h1><p>Complete a quiz to see your real performance and personalised next steps.</p></div></header><section className="panel learning-empty"><BookOpenCheck size={42} /><h2>Your learning insights will appear here</h2><p>No quiz history exists yet. Choose uploaded material and answer questions to build your dashboard.</p><button className="primary-action" onClick={() => navigate("/study")}>Go to Study <ChevronRight size={17} /></button></section></section>;
  return <section className="page-wrap learning-dashboard" dir={pageDirection}><header className="page-heading"><div><p className="eyebrow">MY LEARNING WEAKNESSES</p><h1>See the pattern behind your progress.</h1><p>Real quiz results identify the topics where practice will help most.</p></div></header>
    <section className="learning-overview"><article className="learning-score-card"><div className="learning-section-title"><Trophy size={20} /><h2>Overall performance</h2></div><div className="score-ring" style={{ "--score": `${statistics.average_score}%` }}><strong>{Math.round(statistics.average_score)}%</strong><span>Average score</span></div><div className="learning-stat-list"><div><span>Correct answers</span><strong>{statistics.correct_answers}</strong></div><div><span>Total answers</span><strong>{statistics.total_answers}</strong></div><div><span>Quizzes completed</span><strong>{statistics.quizzes_completed}</strong></div></div></article><article className="learning-summary-card"><div className="learning-section-title"><BarChart3 size={20} /><h2>Learning snapshot</h2></div><p>Your results across {profiles.length} studied topic{profiles.length === 1 ? "" : "s"} are based only on submitted quiz answers.</p><div className="summary-score"><strong>{Math.round(statistics.average_score)}%</strong><span>Current average</span></div><div className="summary-rule" /><p className="summary-caption">Keep practising the topics below to strengthen your understanding.</p></article></section>
    <section className="learning-content-grid"><article className="panel topic-performance"><div className="learning-section-title"><BarChart3 size={20} /><div><p className="eyebrow">TOPIC PERFORMANCE</p><h2>How you are doing by topic</h2></div></div>{profiles.map((item) => <div className="topic-progress" key={item.id}><div className="topic-progress-label"><div><strong dir="auto">{item.topic}</strong><small dir="auto">{item.subject} · {item.attempts} answer{item.attempts === 1 ? "" : "s"}</small></div><b>{Math.round(item.performance_score)}%</b></div><div className="topic-track"><i style={{ width: `${Math.max(0, Math.min(100, item.performance_score))}%` }} /></div></div>)}</article><article className="panel improve-card"><div className="learning-section-title"><CircleAlert size={20} /><div><p className="eyebrow">AREAS TO IMPROVE</p><h2>Focus your next practice</h2></div></div>{needsPractice.length ? needsPractice.map((item) => <div className="improve-row" key={item.id}><div><strong dir="auto">{item.topic}</strong><p>{Math.round(item.performance_score)}% · {item.attempts} submitted answers</p></div><button className="secondary-action" onClick={() => navigate("/study")}>Practice now <ChevronRight size={15} /></button></div>) : <p className="learning-positive">Great work — all studied topics are at 70% or above.</p>}</article></section>
    {weakest && <section className="learning-next-step"><span><Target size={25} /></span><div><p className="eyebrow">LEARNING RECOMMENDATION</p><h2>Your next learning step: <span dir="auto">{weakest.topic}</span></h2><p>Based on your {Math.round(weakest.performance_score)}% result in {weakest.attempts} submitted answer{weakest.attempts === 1 ? "" : "s"}, revisit this topic and practise with your saved material.</p></div><button className="primary-action" onClick={() => navigate("/study")}>Start practising <ChevronRight size={17} /></button></section>}
  </section>;
}


