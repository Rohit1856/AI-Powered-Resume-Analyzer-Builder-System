from app.services.analysis_engine import analyze_resume, ats_check


RESUME_TEXT = """
Rohit Sharma
rohit@example.com
+91 9876543210

Summary
AI engineer and full stack developer with 2 years of internship and project experience.

Skills
Python, Flask, React, Node.js, MongoDB, SQL, Docker, AWS, NLP, Transformers, REST API, Git

Experience
- Built an AI chatbot that improved response quality by 35%
- Developed a resume screening platform for 500+ student profiles

Projects
- Created a full stack hiring portal with analytics dashboard

Education
B.Tech in Computer Science
"""

JOB_DESCRIPTION = """
We are hiring an AI Engineer with strong Python, Flask, NLP, Transformers, AWS, Docker,
REST API development, prompt engineering, and deployment experience.
"""


def test_resume_analysis_scores():
    result = analyze_resume(RESUME_TEXT, "AI Engineer", JOB_DESCRIPTION)
    assert result["overall_score"] > 60
    assert "python" in result["skills_found"]


def test_ats_score_available():
    result = ats_check(RESUME_TEXT, JOB_DESCRIPTION, "AI Engineer")
    assert result["ats_score"] > 50