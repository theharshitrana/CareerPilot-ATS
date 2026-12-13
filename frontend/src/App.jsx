import { useState } from "react";
import "./App.css";
import RecruitmentWorkspace from "./components/RecruitmentWorkspace";
import LandingPage from "./components/LandingPage";
import ResumeReview from "./components/ResumeReview";


function App() {
  const [mode, setMode] = useState("landing");

  if (mode === "landing") {
    return <LandingPage onSelect={setMode} />;
  }

  if (mode === "recruiter" || mode === "seeker") return <RecruitmentWorkspace employer={mode === "recruiter"} onBack={() => setMode("landing")} />;

  if (mode === "employer") {
    return <RecruitmentWorkspace employer initialScreening onBack={() => setMode("landing")} />;
  }

  return <ResumeReview onBack={() => setMode("landing")} />;
}

export default App;
