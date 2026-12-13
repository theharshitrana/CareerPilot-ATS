"""Transparent, job-independent resume quality heuristics."""
import re

def assess_resume(text, analysis):
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    words = len(text.split())
    sections = analysis.get("sections_detected", {})
    skills = analysis.get("skills_detected", [])
    def has(pattern):
        return bool(re.search(pattern, text, re.I | re.M))
    contact = analysis.get("contact_information", {})
    verbs = len(re.findall(r"\b(?:built|developed|implemented|designed|created|managed|improved|led|analyzed|automated|tested|delivered|optimized|trained|deployed|researched)\b", text, re.I))
    metrics = len(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|users\b|records\b|hours\b|clients\b|projects\b|requests\b|seconds\b|x\b)", text, re.I))
    experience = sections.get("experience") or sections.get("projects") or has(r"\binternship\b")
    rows = []
    def add(label, maximum, checks):
        score = sum(points for passed, points, _ in checks if passed)
        rows.append({"label":label,"score":score,"maximum":maximum,"suggestions":[tip for passed, _, tip in checks if not passed]})
    add("Structure",20,[(bool(contact.get("email")),5,"Include a professional email address."),(sum(bool(sections.get(k)) for k in ("education","skills","experience","projects"))>=3,10,"Use clear headings for education, skills and experience or projects."),(len(lines)>=8,5,"Separate content into readable lines.")])
    add("Skills presentation",20,[(bool(sections.get("skills")),8,"Add a dedicated skills section."),(bool(skills) or has(r"(?im)^\s*(?:technical |core )?skills\s*[:\n]\s*\S"),6,"List specific relevant abilities."),(bool(experience) and verbs>=2,6,"Show how skills were used in projects or experience.")])
    add("Education",15,[(bool(sections.get("education")),7,"Add an education heading."),(bool(analysis.get("education_evidence")),4,"Include qualification and institution."),(has(r"\b(?:19|20)\d{2}\b"),4,"Include graduation or study dates.")])
    add("Experience and projects",20,[(bool(experience),8,"Include work, internships, volunteering or projects."),(verbs>=2,6,"Describe your contributions using action verbs."),(verbs>=4,6,"Explain additional responsibilities or project outcomes.")])
    add("Achievements and impact",15,[(verbs>=3,5,"Describe concrete contributions."),(metrics>=1,5,"Quantify an outcome where accurate."),(metrics>=2 or bool(sections.get("achievements")),5,"Add another measurable result or achievement.")])
    add("Text readability",10,[(words>=80,4,"Provide enough detail for meaningful analysis."),(words<=1200,3,"Keep the resume concise."),("\ufffd" not in text and len(lines)>=5,3,"Use selectable, readable document text.")])
    return {"score":sum(r["score"] for r in rows),"maximum":100,"categories":rows,"word_count":words,"method":"Text-based quality estimate; not a job match or guaranteed ATS compatibility."}
