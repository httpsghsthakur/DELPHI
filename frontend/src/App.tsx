import { BrowserRouter, Routes, Route, Link, Navigate } from "react-router-dom";
import { Dashboard } from "./pages/Dashboard";
import { Layout } from "./components/layout/Layout";
import { NewAnalysis, AnalysisResults } from "./pages/Analysis";
import { Research } from "./pages/Research";
import { Historical } from "./pages/Historical";
import { Operations } from "./pages/Operations";
import { Backtests } from "./pages/Backtests";
import { EmptyState } from "./components/ui/Primitives";

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/analysis/new" element={<NewAnalysis />} />
          <Route path="/analysis/results" element={<AnalysisResults />} />
          <Route path="/research" element={<Research />} />
          <Route path="/historical" element={<Historical />} />
          <Route path="/backtests" element={<Backtests />} />
          <Route path="/status" element={<Operations />} />
          <Route path="/models" element={<Navigate to="/status" replace />} />
          <Route path="/sources" element={<Navigate to="/status" replace />} />
          <Route path="/settings" element={<Navigate to="/status" replace />} />
          <Route path="/search" element={<Navigate to="/" replace />} />
          <Route path="/graph" element={<Navigate to="/analysis/results" replace />} />
          <Route path="/scenarios" element={<Navigate to="/analysis/results" replace />} />
          <Route path="/indicators" element={<Navigate to="/analysis/results" replace />} />
          <Route path="/evidence" element={<Navigate to="/analysis/results" replace />} />
          <Route
            path="*"
            element={
              <EmptyState
                title="Page not found"
                description="This page does not exist in DELPHI."
                action={
                  <Link to="/" className="button secondary">
                    Return to overview
                  </Link>
                }
              />
            }
          />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
export default App;
