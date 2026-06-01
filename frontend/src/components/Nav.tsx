import { NavLink } from "react-router-dom";

export default function Nav() {
  return (
    <nav className="nav">
      <NavLink to="/" className="brand">
        <span className="dot" /> HelloGPU
      </NavLink>
      <NavLink to="/dashboard">Dashboard</NavLink>
      <NavLink to="/alerts">Alerts</NavLink>
      <NavLink to="/reports">Reports</NavLink>
    </nav>
  );
}
