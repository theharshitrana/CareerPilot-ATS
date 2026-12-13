import { useState } from "react";
import "./App.css";
import RecruitmentWorkspace from "./components/RecruitmentWorkspace";
import LandingPage from "./components/LandingPage";
import EmployerDashboard from "./components/EmployerDashboard";
import CandidateDashboard from "./components/CandidateDashboard";

function App() {
  const [mode, setMode] = useState("landing");

  if (mode === "landing") {
    return <LandingPage onSelect={setMode} />;
  }

  if (mode === "recruiter" || mode === "seeker") return <RecruitmentWorkspace employer={mode === "recruiter"} onBack={() => setMode("landing")} />;

  if (mode === "employer") {
    return <EmployerDashboard onBack={() => setMode("landing")} />;
  }

  return <CandidateDashboard onBack={() => setMode("landing")} />;
}

export default App;