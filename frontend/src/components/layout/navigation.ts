import {
  LayoutDashboard,
  Plus,
  Search,
  History,
  FlaskConical,
  HeartPulse,
} from "lucide-react";

export const navigation = [
  { label: "Overview", path: "/", icon: LayoutDashboard },
  { label: "New Analysis", path: "/analysis/new", icon: Plus },
  { label: "Live Research", path: "/research", icon: Search },
  { label: "Historical Search", path: "/historical", icon: History },
  { label: "Backtests", path: "/backtests", icon: FlaskConical },
  { label: "System Status", path: "/status", icon: HeartPulse },
];
