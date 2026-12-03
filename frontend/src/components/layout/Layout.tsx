import { useEffect, useRef, useState, type ReactNode } from "react";
import { NavLink, Link, useLocation } from "react-router-dom";
import { ChevronsLeft, ChevronsRight, Menu, Plus, X } from "lucide-react";
import { useAnalysisStore } from "../../state/analysisStore";
import { navigation } from "./navigation";
import { Status } from "../ui/Primitives";

export function Layout({ children }: { children: ReactNode }) {
  const sidebarRef = useRef<HTMLElement>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { systemStatus, healthError, refreshSystem } = useAnalysisStore();
  const location = useLocation();

  useEffect(() => {
    void refreshSystem();
  }, [refreshSystem]);

  useEffect(() => {
    if (!mobileOpen) return;
    const previous = document.activeElement as HTMLElement | null;
    sidebarRef.current
      ?.querySelector<HTMLButtonElement>(".mobile-close")
      ?.focus();
    function key(event: KeyboardEvent) {
      if (event.key === "Escape") setMobileOpen(false);
    }
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("keydown", key);
      previous?.focus();
    };
  }, [mobileOpen]);

  const current =
    navigation.find((n) => n.path === location.pathname)?.label ||
    "Analysis Report";

  return (
    <div className={`app-shell ${collapsed ? "is-collapsed" : ""}`}>
      <a href="#main-content" className="skip-link">
        Skip to workspace
      </a>
      {mobileOpen && (
        <button
          className="mobile-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}
      <aside
        className={`sidebar ${mobileOpen ? "mobile-open" : ""}`}
        aria-label="Main navigation"
        ref={sidebarRef}
        role={mobileOpen ? "dialog" : undefined}
        aria-modal={mobileOpen || undefined}
      >
        <Link to="/" className="brand" onClick={() => setMobileOpen(false)}>
          <span className="brand-mark" aria-hidden="true">
            D<span />
          </span>
          <span className="brand-text">
            DELPHI<small>Forecast Engine</small>
          </span>
        </Link>
        <button
          className="icon-button mobile-close"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        >
          <X size={18} />
        </button>
        <nav>
          <div className="nav-group">
            {navigation.map(({ path, label, icon: Icon }) => (
              <NavLink
                key={path}
                to={path}
                end
                title={collapsed ? label : undefined}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `nav-item ${isActive ? "active" : ""}`
                }
              >
                <Icon size={17} strokeWidth={1.6} />
                <span>{label}</span>
              </NavLink>
            ))}
          </div>
        </nav>
        <div className="sidebar-footer">
          <Link to="/status" className="sidebar-health">
            <Status
              value={healthError ? "Disconnected" : systemStatus?.status}
            />
            <small>
              {systemStatus
                ? `API ${systemStatus.api_version}`
                : "Checking status"}
            </small>
          </Link>
          <button
            className="icon-button collapse-button"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed ? (
              <ChevronsRight size={16} />
            ) : (
              <ChevronsLeft size={16} />
            )}
          </button>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <button
            className="icon-button mobile-menu"
            aria-label="Open navigation"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={20} />
          </button>
          <div className="breadcrumb">
            DELPHI <span>/</span> <strong>{current}</strong>
          </div>
          <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: "0.75rem" }}>
            <Link
              to="/status"
              className={`connection-dot ${healthError ? "negative" : systemStatus?.status === "ok" ? "positive" : ""}`}
              aria-label={
                healthError ? "API disconnected" : "API connection status"
              }
              title={healthError || systemStatus?.status || "Checking connection"}
            />
            <Link to="/analysis/new" className="button primary small">
              <Plus size={14} />
              New Analysis
            </Link>
          </div>
        </header>
        <main id="main-content" tabIndex={-1} key={location.pathname}>
          <div className="workspace">{children}</div>
        </main>
      </div>
    </div>
  );
}
