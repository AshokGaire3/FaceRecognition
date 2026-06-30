import { NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Enroll from "./pages/Enroll";
import StateMode from "./pages/StateMode";
import Unlock from "./pages/Unlock";

export default function App() {
  return (
    <div className="app">
      <header className="app-bar">
        <span className="app-brand">Face Unlock</span>
        <nav>
          <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
            Enroll
          </NavLink>
          <NavLink to="/unlock" className={({ isActive }) => (isActive ? "active" : "")}>
            Unlock
          </NavLink>
          <NavLink to="/state" className={({ isActive }) => (isActive ? "active" : "")}>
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
        <Route path="/state" element={<StateMode />} />
        <Route path="/dashboard" element={<Dashboard />} />
      </Routes>
    </div>
  );
}
