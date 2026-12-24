import { BookOpen, BrainCircuit, FileText, GraduationCap, History, House, Lightbulb, LogOut, Menu, Moon, Sparkles, Sun, UsersRound, WandSparkles } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";

const studentLinks = [
  ["/dashboard", "Home", House], ["/analyze", "AI Tools", BrainCircuit], ["/writing-tools", "Writing tools", WandSparkles], ["/documents", "Documents", FileText],
  ["/study", "Study", BookOpen], ["/teachers", "Teachers", UsersRound], ["/recommendations", "Recommendations", Sparkles],
  ["/learning", "My Learning", Lightbulb], ["/history", "History", History],
];

export default function AppShell({ user, onLogout, children }) {
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem("edumind_theme") || "light");
  const navigate = useNavigate();
  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem("edumind_theme", theme); }, [theme]);
  useEffect(() => {
    const closeOnEscape = (event) => { if (event.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, []);
  const initials = user.name.split(" ").map((part) => part[0]).slice(0, 2).join("");
  const closeMenu = () => setOpen(false);
  const leave = () => { closeMenu(); onLogout(); navigate("/"); };
  const links = user.role === "student" ? studentLinks : user.role === "teacher"
    ? [["/dashboard", "Dashboard & content", House], ["/teachers", "Teacher directory", UsersRound], ["/profile", "Teacher profile", GraduationCap]]
    : [["/dashboard", "Dashboard & approvals", House], ["/teachers", "Teacher directory", UsersRound], ["/profile", "Profile", GraduationCap]];
  return <div className="app-shell">
    <aside className={`sidebar ${open ? "open" : ""}`}>
      <button className="brand" onClick={() => { closeMenu(); navigate("/dashboard"); }}><span className="brand-mark">e</span><span className="brand-copy">EduMind <i>AI</i><small>AI-Powered Academic Text Analysis and Human Learning Assistant</small></span></button>
      <div className="sidebar-caption">LEARNING SPACE</div>
      <nav>{links.map(([to, label, Icon]) => <NavLink key={to} to={to} onClick={closeMenu}><Icon size={19} />{label}</NavLink>)}</nav>
      <div className="sidebar-bottom">
        <button className="theme-toggle" type="button" onClick={() => setTheme((current) => current === "dark" ? "light" : "dark")} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}><span>{theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}</span>{theme === "dark" ? "Light mode" : "Dark mode"}</button>
        <button className="account-chip" onClick={() => navigate("/profile")}><span>{initials}</span><div><strong>{user.name}</strong><small>{user.academic_level}</small></div></button>
        <button className="logout" onClick={leave}><LogOut size={18} />Sign out</button>
      </div>
    </aside>
    {open && <button className="mobile-nav-backdrop" type="button" aria-label="Close navigation menu" onClick={closeMenu} />}
    <main className="app-main">
      <header className="mobile-header"><button type="button" onClick={() => setOpen((current) => !current)} aria-label={open ? "Close navigation menu" : "Open navigation menu"} aria-expanded={open}><Menu /></button><span className="font-semibold">EduMind AI</span><button className="mobile-theme-toggle" type="button" onClick={() => setTheme((current) => current === "dark" ? "light" : "dark")} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}>{theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}</button></header>
      {children}
    </main>
  </div>;
}


