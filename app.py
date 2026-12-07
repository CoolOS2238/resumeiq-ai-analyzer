import os
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

st.set_page_config(page_title="ResumeIQ • AI ATS & Resume Analyzer", page_icon="🎯", layout="wide")

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; max-width: 1200px; }
    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #2563eb 100%);
        padding: 1.8rem 2rem; border-radius: 16px; color: white; margin-bottom: 1.5rem;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.25);
    }
    .hero-banner h1 { margin: 0; font-size: 2rem; font-weight: 700; }
    .hero-banner p { margin: 0.4rem 0 0 0; opacity: 0.9; }
    .profile-card {
        background-color: #f8fafc; border: 1px solid #e2e8f0; border-left: 5px solid #2563eb;
        padding: 1.2rem 1.4rem; border-radius: 12px; margin-bottom: 1rem;
    }
    .skill-pill {
        display: inline-block; background-color: #dbeafe; color: #1e40af;
        padding: 0.25rem 0.75rem; border-radius: 999px; font-size: 0.85rem; font-weight: 600; margin: 0.2rem;
    }
    .missing-pill {
        display: inline-block; background-color: #fee2e2; color: #991b1b;
        padding: 0.25rem 0.75rem; border-radius: 999px; font-size: 0.85rem; font-weight: 600; margin: 0.2rem;
    }
    @media (prefers-color-scheme: dark) {
        .profile-card { background-color: #1e293b; border-color: #334155; color: #f8fafc; }
        .skill-pill { background-color: #1e3a8a; color: #93c5fd; }
        .missing-pill { background-color: #7f1d1d; color: #fca5a5; }
    }
</style>
""", unsafe_allow_html=True)

class ResumeEvaluation(BaseModel):
    candidate_name: str = Field(description="Full name of the candidate")
    current_role_or_title: str = Field(description="Most recent job title or degree")
    experience_years: str = Field(description="Estimated total years of experience, e.g., '2 Years' or 'Fresher'")
    ats_match_score: int = Field(description="ATS compatibility score from 0 to 100")
    overall_verdict: str = Field(description="Strong Match, Moderate Match, or Needs Improvement")
    executive_summary: str = Field(description="3-sentence recruiter summary of candidate fit")
    matched_skills: list[str] = Field(description="Key skills found in the resume")
    missing_skills: list[str] = Field(description="Important keywords missing for the target role")
    resume_strengths: list[str] = Field(description="3 to 4 standout achievements")
    improvement_tips: list[str] = Field(description="4 actionable bullet-point improvements")

def get_default_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "")

with st.sidebar:
    st.markdown("## ⚙️ Recruiter Engine")
    api_key = st.text_input("🔑 Gemini API Key", value=get_default_api_key(), type="password")
    model_choice = st.selectbox("🧠 AI Model", ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.8-flash"], index=0)
    st.divider()
    st.caption("ATS Scoring • Skill Gap Detection • Recruiter Report")

st.markdown("""
<div class="hero-banner">
    <h1>🎯 ResumeIQ • AI ATS & Resume Analyzer</h1>
    <p>Upload a candidate resume (PDF/TXT) and compare it against a target role or Job Description for instant ATS scoring and skill-gap diagnostics.</p>
</div>
""", unsafe_allow_html=True)

left_col, right_col = st.columns([1, 1.4], gap="large")

with left_col:
    st.markdown("### 1️⃣ Candidate Resume")
    resume_file = st.file_uploader("Upload Resume (PDF or TXT)", type=["pdf", "txt"])

    st.markdown("### 2️⃣ Target Job Details")
    target_role = st.text_input("Target Job Title", value="Software Engineer / Python Developer")
    job_description = st.text_area("Paste Job Description (Optional)", height=140, placeholder="Paste required skills & qualifications...")
    analyze_btn = st.button("🚀 Evaluate Resume", type="primary", use_container_width=True)

with right_col:
    st.markdown("### 3️⃣ ATS Diagnostic Report")

    if analyze_btn:
        if not api_key:
            st.error("⚠️ Please enter your Gemini API Key in the left sidebar.")
        elif not resume_file:
            st.warning("⚠️ Please upload a PDF or TXT resume first.")
        else:
            client = genai.Client(api_key=api_key)
            doc_bytes = resume_file.getvalue()
            mime = "application/pdf" if resume_file.name.lower().endswith(".pdf") else "text/plain"
            jd_text = job_description.strip() or "Standard industry requirements for this role."
            prompt = f"Act as an expert Technical Recruiter & ATS. Evaluate this resume for '{target_role}'. Job Description:\n{jd_text}"

            with st.spinner(f"🔍 Scanning resume with {model_choice}..."):
                try:
                    response = client.models.generate_content(
                        model=model_choice,
                        contents=[types.Part.from_bytes(data=doc_bytes, mime_type=mime), prompt],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=ResumeEvaluation,
                        ),
                    )
                    res: ResumeEvaluation = response.parsed

                    st.markdown(f"""
                    <div class="profile-card">
                        <h3 style="margin:0;">👤 {res.candidate_name}</h3>
                        <p style="margin:0.2rem 0 0.6rem 0; opacity:0.85;"><strong>{res.current_role_or_title}</strong> • Experience: {res.experience_years}</p>
                        <p style="margin:0;">{res.executive_summary}</p>
                    </div>
                    """, unsafe_allow_html=True)

                    m1, m2, m3 = st.columns(3)
                    m1.metric("ATS Match Score", f"{res.ats_match_score} / 100")
                    m2.metric("Hiring Verdict", res.overall_verdict)
                    m3.metric("Skills Matched", f"{len(res.matched_skills)} Skills")
                    st.progress(min(max(res.ats_match_score, 0), 100) / 100)

                    st.markdown("#### ✅ Matched Skills")
                    matched_html = "".join(f'<span class="skill-pill">{s}</span>' for s in res.matched_skills)
                    st.markdown(matched_html or "_No specific skills detected._", unsafe_allow_html=True)

                    st.markdown("#### ⚠️ Missing / Recommended Keywords")
                    missing_html = "".join(f'<span class="missing-pill">{s}</span>' for s in res.missing_skills)
                    st.markdown(missing_html or "_Great coverage! No major gaps._", unsafe_allow_html=True)

                    st.write("")
                    tab_str, tab_imp = st.tabs(["🌟 Key Strengths", "🛠️ Actionable Resume Fixes"])
                    with tab_str:
                        for item in res.resume_strengths:
                            st.markdown(f"- {item}")
                    with tab_imp:
                        for tip in res.improvement_tips:
                            st.markdown(f"- {tip}")

                    lines = [
                        "AI RESUME EVALUATION REPORT",
                        f"Candidate: {res.candidate_name} | Role: {target_role}",
                        f"ATS Score: {res.ats_match_score}/100 ({res.overall_verdict})",
                        f"\nSUMMARY:\n{res.executive_summary}",
                        f"\nMATCHED SKILLS: {', '.join(res.matched_skills)}",
                        f"MISSING KEYWORDS: {', '.join(res.missing_skills)}",
                        "\nSTRENGTHS:\n" + "\n".join(f"- {s}" for s in res.resume_strengths),
                        "\nIMPROVEMENTS:\n" + "\n".join(f"- {t}" for t in res.improvement_tips),
                    ]
                    st.download_button(
                        label="📥 Download ATS Report (.txt)",
                        data="\n".join(lines),
                        file_name=f"{res.candidate_name.replace(' ', '_')}_ATS_Report.txt",
                        mime="text/plain",
                    )
                except Exception as e:
                    st.error(f"❌ Error analyzing resume: {e}")
    else:
        st.info("👈 Upload a resume (PDF or TXT), enter a target role, and click **Evaluate Resume**.")
