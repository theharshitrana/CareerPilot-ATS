import {useState} from "react";
import "./ResumeReview.css";
import Header from "./Header";
import {API, analyzeResume, splitList} from "../api";
export default function ResumeReview({onBack,jobs,employer=false}){
 const [file,setFile]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(""),[result,setResult]=useState(null),[match,setMatch]=useState(null),[optional,setOptional]=useState(employer);
 const [role,setRole]=useState({title:"",description:"",skills:"",education:"",experience:0});
 async function run(jobSpecific=false){setError("");setBusy(true);try{
 if(jobSpecific){setMatch(await analyzeResume({file,jobTitle:role.title,jobDescription:role.description,required:splitList(role.skills),education:splitList(role.education),expMin:Number(role.experience)}));}
 else {setResult(null);setMatch(null);const body=new FormData();body.append("file",file);const response=await fetch(API+"/api/resume/upload",{method:"POST",body});const data=await response.json();if(!response.ok)throw Error(data.detail||"Unable to analyze resume.");setResult(data.analysis);}
 }catch(e){setError(e.message);}finally{setBusy(false);}}
 const quality=result?.general_quality;
 const content=<div className="resume-review">
 <section className="panel panel-body"><h2>{employer?"Screen a resume":"General resume analysis"}</h2><p>Upload a PDF or DOCX to assess resume quality out of 100. No job description or required skills needed.</p>
 <label className="form-field">Resume (up to 10 MB)<input type="file" accept=".pdf,.docx" onChange={e=>{setFile(e.target.files[0]);setResult(null);setMatch(null);setError("");}} disabled={busy}/></label>
 <button className="btn btn-primary" disabled={!file||busy} onClick={()=>run()}>{busy?"Analyzing…":"Analyze resume"}</button></section>
 {error&&<p role="alert" className="form-error">{error}</p>}
 {quality&&<section className="panel panel-body"><div className="quality-summary"><div><h2>Resume quality score</h2><p>{quality.method}</p></div><strong>{quality.score}<small> / 100</small></strong></div>
 {quality.categories.map(c=><div className="quality-row" key={c.label}><div><strong>{c.label}</strong><span>{c.score} / {c.maximum}</span></div><progress value={c.score} max={c.maximum}/>{c.suggestions.map(s=><p key={s}>{s}</p>)}</div>)}
 <h3>Skills detected</h3><div className="skill-list">{(result.skills_detected||[]).map(s=><span key={s}>{s}</span>)}</div>{!result.skills_detected?.length&&<p>No skills recognized by the local dictionary. Check the original resume.</p>}
 <h3>Education evidence</h3><ul>{(result.education_evidence||[]).map(s=><li key={s}>{s}</li>)}</ul><p>Estimated experience: {result.experience?.total_years??0} years (verify against original dates).</p></section>}
 <section className="panel panel-body"><button className="btn btn-secondary" onClick={()=>setOptional(!optional)}>{optional?"Hide":"Open"} job-specific matching</button>
 {optional&&<form onSubmit={e=>{e.preventDefault();run(true);}}><h3>Match against a role</h3>{employer&&<label>Published role<select className="input" defaultValue="" onChange={e=>{const j=jobs?.find(j=>String(j.id)===e.target.value);if(j)setRole({title:j.title,description:j.description,skills:j.skills,education:j.education,experience:j.experience});setMatch(null);}}><option value="">Enter requirements manually</option>{jobs?.map(j=><option key={j.id} value={j.id}>{j.title}</option>)}</select></label>}
 {Object.entries(role).map(([k,v])=><label className="form-field" key={k}>{({title:"Job title",description:"Job description",skills:"Required skills (comma separated)",education:"Education requirements",experience:"Minimum experience (years)"})[k]}{k==="description"?<textarea className="input" required value={v} onChange={e=>setRole({...role,[k]:e.target.value})}/>:<input className="input" required={k==="title"} type={k==="experience"?"number":"text"} min={0} value={v} onChange={e=>setRole({...role,[k]:e.target.value})}/>}</label>)}<button className="btn btn-primary" disabled={!file||busy}>Compare resume to role</button></form>}
 {optional&&match&&<div><h3>Role alignment: {match.match_score}%</h3><p>Local matching estimate for human review, not a hiring decision.</p>{Object.entries(match.matching_factors||{}).map(([k,v])=><p key={k}>{k.replaceAll("_"," ")}: {v}</p>)}<p>Missing required skills: {(match.required_keywords?.missing||[]).join(", ")||"None detected"}</p>{(match.improvement_recommendations||[]).map((s,i)=><p key={i}>{typeof s==="string"?s:JSON.stringify(s)}</p>)}</div>}</section></div>;
 return employer?content:<div className="cand-shell"><Header variant="candidate" title="Resume checker" onBack={onBack}/><main className="cand-content">{content}</main></div>;
}
