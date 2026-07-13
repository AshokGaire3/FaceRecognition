import { NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./face-recog/pages/Dashboard";
import Enroll from "./face-recog/pages/Enroll";
import Unlock from "./face-recog/pages/Unlock";
import LiveMode from "./emotion-recog/pages/LiveMode";

export default function App() {
  return (
    <div className="app">
      <header className="app-bar">
        <span className="app-brand">
          <span className="brand-mark" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <rect x="3" y="3" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="2" />
              <rect x="15" y="3" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="2" />
              <rect x="3" y="15" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="2" />
              <rect x="15" y="15" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="2" />
              <circle cx="12" cy="12" r="2.5" fill="currentColor" />
            </svg>
          </span>
          Face Unlock
        </span>
        <nav>
          <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
            Enroll
          </NavLink>
          <NavLink to="/unlock" className={({ isActive }) => (isActive ? "active" : "")}>
            Unlock
          </NavLink>
          <NavLink to="/live" className={({ isActive }) => (isActive ? "active" : "")}>
            Live mode
          </NavLink>
          <NavLink to="/dashboard" className={({ isActive }) => (isActive ? "active" : "")}>
            People
          </NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<Enroll />} />
        <Route path="/unlock" element={<Unlock />} />
        <Route path="/live" element={<LiveMode />} />
        <Route path="/dashboard" element={<Dashboard />} />
      </Routes>
    </div>
  );
}
