import re
from collections import defaultdict

from rapidfuzz import fuzz

from .role_data import ROLE_PROFILES, SECTION_HEADERS
from ..utils.text_utils import (
    clamp,
    count_action_verbs,
    cosine_keyword_overlap,
    estimate_readability,
    normalize_text,
    safe_ratio,
    tokenize,
    unique_tokens,
)

GENERIC_SKILLS = sorted(
    {
        skill
        for profile in ROLE_PROFILES.values()
        for skill in profile["skills"] + profile["keywords"]
    }
    | {
        "c",
        "c++",
        "java",
        "python",
        "sql",
        "mongodb",
        "mysql",
        "postgresql",
        "firebase",
        "github",
        "data structures",
        "algorithms",
        "oop",
        "operating systems",
        "dbms",
        "computer networks",
    }
)

EDUCATION_TIERS = {
    "phd": 100,
    "master": 92,
    "m.tech": 90,
    "mba": 88,
    "b.tech": 85,
    "bachelor": 82,
    "b.e": 82,
    "b.sc": 76,
    "diploma": 70,
    "12th": 45,
}


def resolve_role(target_role):
    normalized = normalize_text(target_role).lower()
    if not normalized:
        return "full stack developer", ROLE_PROFILES["full stack developer"]
    if normalized in ROLE_PROFILES:
        return normalized, ROLE_PROFILES[normalized]

    best_match = max(
        ROLE_PROFILES.keys(),
        key=lambda role: fuzz.partial_ratio(normalized, role),
    )
    return best_match, ROLE_PROFILES[best_match]


def extract_contact_details(text):
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(\+91[- ]?)?[6-9]\d{9}", text)
    first_line_raw = normalize_text(text).split(" ")[0:4]
    first_line = " ".join(first_line_raw).title()
    return {
        "candidate_name": first_line[:60] or "Candidate",
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0) if phone_match else "",
    }


def extract_skills(text):
    lower_text = normalize_text(text).lower()
    found = []
    for skill in GENERIC_SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, lower_text):
            found.append(skill)
    return sorted(set(found))


def find_sections(text):
    lower = normalize_text(text).lower()
    return [header for header in SECTION_HEADERS if header in lower]


def estimate_experience_years(text):
    patterns = [
        r"(\d+)\+?\s+years",
        r"(\d+)\+?\s+yrs",
        r"experience\s+of\s+(\d+)\s+years",
    ]
    years = []
    for pattern in patterns:
        matches = re.findall(pattern, text.lower())
        years.extend(int(match) for match in matches if str(match).isdigit())
    if years:
        return max(years)
    internship_mentions = len(re.findall(r"intern|trainee|apprentice", text.lower()))
    return min(2, internship_mentions)


def education_score(text):
    lower = text.lower()
    best = 40
    matched = "Unspecified"
    for keyword, score in EDUCATION_TIERS.items():
        if keyword in lower and score > best:
            best = score
            matched = keyword.upper()
    return best, matched


def formatting_score(text):
    sections = find_sections(text)
    bullets = len(re.findall(r"[-*•]", text))
    words = len(tokenize(text))
    readability = estimate_readability(text)
    section_score = safe_ratio(len(sections), 6) * 45
    bullet_score = min(20, bullets * 2.5)
    length_score = 25 if 250 <= words <= 900 else 12
    return round(clamp(section_score + bullet_score + length_score + readability * 0.1), 2)


def keyword_match_score(text, role_profile, job_description=""):
    resume_tokens = unique_tokens(text)
    role_tokens = set(tokenize(" ".join(role_profile["skills"] + role_profile["keywords"])))
    jd_tokens = unique_tokens(job_description) if job_description else set()
    target_tokens = role_tokens | jd_tokens
    if not target_tokens:
        return 0, [], 0.0
    matched = sorted(token for token in target_tokens if token in resume_tokens)
    missing = sorted(token for token in target_tokens if token not in resume_tokens and len(token) > 2)
    semantic_overlap = cosine_keyword_overlap(resume_tokens, target_tokens)
    coverage = safe_ratio(len(matched), len(target_tokens))
    return round(clamp(coverage * 85 + semantic_overlap * 15), 2), missing[:20], semantic_overlap


def skills_relevance_score(found_skills, role_profile):
    target_skills = set(role_profile["skills"])
    coverage = safe_ratio(len(set(found_skills) & target_skills), len(target_skills))
    bonus = min(15, len(found_skills) * 0.8)
    return round(clamp(coverage * 85 + bonus), 2)


def experience_quality_score(text, found_skills):
    years = estimate_experience_years(text)
    projects = len(re.findall(r"\bproject\b", text.lower()))
    verbs = count_action_verbs(text)
    metrics = len(re.findall(r"\b\d+%|\b\d+\+|\b\d+\s*(users|clients|requests|models|apis|features)", text.lower()))
    skill_depth = min(20, len(found_skills) * 1.4)
    score = years * 10 + projects * 6 + verbs * 1.5 + metrics * 4 + skill_depth
    return round(clamp(score), 2), years


def smart_suggestions(text, found_skills, missing_keywords, role_profile):
    suggestions = []
    if len(found_skills) < 7:
        suggestions.append("Add a dedicated technical skills section with grouped tools, frameworks, and platforms.")
    if missing_keywords:
        suggestions.append(
            f"Include ATS-friendly keywords aligned to the role such as: {', '.join(missing_keywords[:8])}."
        )
    if count_action_verbs(text) < 8:
        suggestions.append("Rewrite experience bullets using stronger action verbs like built, optimized, led, and automated.")
    if "github" not in text.lower():
        suggestions.append("Add project links, GitHub, or portfolio URLs to strengthen credibility.")
    if "summary" not in text.lower() and "objective" not in text.lower():
        suggestions.append("Start the resume with a 2-3 line professional summary tailored to the target role.")
    if not suggestions:
        suggestions.append("Your resume is already strong. Focus on tailoring every application to the specific job description.")
    return suggestions


def role_recommendations(found_skills):
    scored_roles = []
    skill_set = set(found_skills)
    for role, profile in ROLE_PROFILES.items():
        overlap = len(skill_set & set(profile["skills"]))
        scored_roles.append((role, overlap, profile["recommended_titles"]))
    scored_roles.sort(key=lambda item: item[1], reverse=True)
    top = scored_roles[:3]
    return [
        {
            "role": role.title(),
            "match_strength": min(100, overlap * 12 + 35),
            "suggested_titles": titles,
        }
        for role, overlap, titles in top
        if overlap > 0
    ]


def analyze_resume(text, target_role, job_description=""):
    role_key, profile = resolve_role(target_role)
    normalized_text = normalize_text(text)
    found_skills = extract_skills(normalized_text)
    contact = extract_contact_details(normalized_text)
    skills_score = skills_relevance_score(found_skills, profile)
    experience_score, years = experience_quality_score(normalized_text, found_skills)
    edu_score, highest_education = education_score(normalized_text)
    keyword_score, missing_keywords, semantic_overlap = keyword_match_score(
        normalized_text, profile, job_description
    )
    format_score = formatting_score(normalized_text)
    overall = round(
        skills_score * 0.28
        + experience_score * 0.24
        + edu_score * 0.14
        + keyword_score * 0.22
        + format_score * 0.12,
        2,
    )

    categories = {
        "skills_relevance": skills_score,
        "experience_quality": experience_score,
        "education": edu_score,
        "keyword_matching": keyword_score,
        "formatting": format_score,
    }

    section_presence = defaultdict(bool)
    for section in find_sections(normalized_text):
        section_presence[section] = True

    return {
        "candidate": contact,
        "target_role": role_key.title(),
        "overall_score": overall,
        "category_scores": categories,
        "skills_found": found_skills,
        "highest_education": highest_education,
        "experience_years": years,
        "sections_detected": sorted(section_presence.keys()),
        "semantic_overlap": round(semantic_overlap * 100, 2),
        "missing_keywords": missing_keywords,
        "smart_suggestions": smart_suggestions(normalized_text, found_skills, missing_keywords, profile),
        "job_matches": role_recommendations(found_skills),
        "insights": {
            "strengths": build_strengths(categories, found_skills, years),
            "risks": build_risks(categories, missing_keywords),
        },
    }


def build_strengths(categories, found_skills, years):
    strengths = []
    if categories["skills_relevance"] >= 75:
        strengths.append("Skill stack is well aligned to the target role.")
    if categories["experience_quality"] >= 70:
        strengths.append("Experience bullets show solid project or professional impact.")
    if years >= 2:
        strengths.append("Experience depth suggests readiness for internships or entry-level industry roles.")
    if len(found_skills) >= 10:
        strengths.append("Resume includes a broad technical toolset across multiple domains.")
    return strengths or ["Resume has a solid baseline and can improve further with stronger tailoring."]


def build_risks(categories, missing_keywords):
    risks = []
    if categories["keyword_matching"] < 60:
        risks.append("ATS keyword alignment is below the ideal range for automated shortlisting.")
    if categories["formatting"] < 65:
        risks.append("Formatting and section structure may confuse ATS parsers.")
    if missing_keywords[:5]:
        risks.append(f"Important role keywords are still missing: {', '.join(missing_keywords[:5])}.")
    return risks or ["No major structural issues detected."]


def ats_check(resume_text, job_description, target_role):
    analysis = analyze_resume(resume_text, target_role, job_description)
    jd_tokens = unique_tokens(job_description)
    resume_tokens = unique_tokens(resume_text)
    hard_match = safe_ratio(len(jd_tokens & resume_tokens), len(jd_tokens))
    section_bonus = 0.1 if len(analysis["sections_detected"]) >= 5 else 0
    ats_score = round(clamp(hard_match * 75 + analysis["semantic_overlap"] * 0.15 + section_bonus * 100), 2)
    recommendations = analysis["smart_suggestions"] + [
        "Mirror the exact job-description phrasing for critical tools and responsibilities where truthful.",
        "Use standard section names such as Skills, Experience, Projects, and Education.",
    ]
    return {
        "ats_score": ats_score,
        "matched_keywords": sorted(list(jd_tokens & resume_tokens))[:30],
        "missing_keywords": analysis["missing_keywords"],
        "recommendations": recommendations[:6],
        "analysis_snapshot": analysis,
    }


def builder_suggestions(role):
    role_key, profile = resolve_role(role)
    return {
        "role": role_key.title(),
        "recommended_skills": profile["skills"][:10],
        "summary_hint": profile["summary"],
        "achievement_tips": [
            "Quantify impact with percentages, time savings, revenue, or user growth.",
            "Prefer action-driven bullet points over responsibility-only statements.",
            "Highlight tech stack, ownership, and measurable outcomes in each project.",
        ],
    }


def extract_named_section(text, section_names, stop_names=None):
    stop_names = stop_names or SECTION_HEADERS
    lines = [line.strip() for line in (text or "").splitlines()]
    collected = []
    active = False
    normalized_names = {name.lower() for name in section_names}
    normalized_stops = {name.lower() for name in stop_names}

    for raw_line in lines:
        line = raw_line.strip()
        lower = line.lower()
        if lower in normalized_names:
            active = True
            continue
        if active and lower in normalized_stops:
            break
        if active and line:
            collected.append(line)

    return collected


def clean_bullet_line(line):
    return re.sub(r"^[-*•\d.\s]+", "", line).strip()


def infer_city(text):
    city_match = re.search(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\s*,\s*(India|IN)\b", text)
    return city_match.group(1) if city_match else ""


def generate_ats_summary(text, target_role, found_skills):
    role_key, profile = resolve_role(target_role)
    skills = found_skills[:6] if found_skills else profile["skills"][:6]
    experience_years = estimate_experience_years(text)
    experience_phrase = (
        f"with {experience_years}+ years of project and internship experience"
        if experience_years
        else "with strong academic and project experience"
    )
    return (
        f"{role_key.title()} candidate {experience_phrase}, skilled in "
        f"{', '.join(skills)}. Focused on building scalable, ATS-friendly, "
        "impact-driven solutions with measurable outcomes and clear technical ownership."
    )


def build_experience_items(text):
    experience_lines = extract_named_section(
        text,
        ["experience", "work experience", "internships"],
    )
    project_lines = extract_named_section(text, ["projects"])
    merged_lines = experience_lines[:4] + project_lines[:3]
    highlights = [clean_bullet_line(line) for line in merged_lines if clean_bullet_line(line)]

    if not highlights:
        highlights = [
            "Built end-to-end technical projects with measurable outcomes and modern tools."
        ]

    primary = highlights[:3]
    return [
        {
            "title": "Project / Internship Experience",
            "company": "Imported from uploaded resume",
            "duration": "Customize duration",
            "highlights": " ".join(primary),
        }
    ]


def build_education_items(text):
    education_lines = extract_named_section(text, ["education"])
    combined = " ".join(education_lines) if education_lines else text
    score, matched = education_score(combined)
    degree = "B.Tech / Bachelor Degree" if score >= 80 else "Academic Qualification"
    year_match = re.search(r"\b(20\d{2})\b", combined)
    return [
        {
            "degree": degree if matched == "Unspecified" else matched.title(),
            "institution": education_lines[0] if education_lines else "Add institution name",
            "year": year_match.group(1) if year_match else "Add year",
        }
    ]


def extract_name_from_resume(text, email):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:5]:
        if email and email in line:
            continue
        if len(line.split()) >= 2 and len(line) < 40 and not re.search(r"[@+0-9]", line):
            return line.title()
    return extract_contact_details(text)["candidate_name"]


def build_project_summary(text):
    project_lines = extract_named_section(text, ["projects", "achievements"])
    cleaned = [clean_bullet_line(line) for line in project_lines if clean_bullet_line(line)]
    return " ".join(cleaned[:4]) or "Add key projects, achievements, and quantified outcomes."


def generate_builder_prefill(text, target_role):
    normalized_text = text or ""
    found_skills = extract_skills(normalized_text)
    contact = extract_contact_details(normalized_text)
    email = contact["email"]

    return {
        "fullName": extract_name_from_resume(normalized_text, email),
        "email": email,
        "phone": contact["phone"],
        "city": infer_city(normalized_text),
        "targetRole": resolve_role(target_role)[0].title(),
        "summary": generate_ats_summary(normalized_text, target_role, found_skills),
        "projects": build_project_summary(normalized_text),
        "skills": found_skills[:12] or builder_suggestions(target_role)["recommended_skills"][:8],
        "experience": build_experience_items(normalized_text),
        "education": build_education_items(normalized_text),
        "template": "minimal",
    }
