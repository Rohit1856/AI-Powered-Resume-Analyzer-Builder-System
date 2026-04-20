# Architecture Overview

## High-Level Design
- React frontend provides dashboard, analyzer, and ATS-friendly builder flows.
- Flask backend exposes REST APIs for parsing, scoring, ATS analysis, and profile persistence.
- SQLAlchemy stores historical analysis data and built resume profiles.
- Resume parser supports PDF, DOCX, and TXT files.

## AI / NLP Flow
1. Extract raw text from the uploaded file.
2. Normalize and tokenize text.
3. Detect skills, education, experience years, and common resume sections.
4. Compare against role profiles and job descriptions.
5. Compute weighted scores for overall analysis and ATS compatibility.
6. Return suggestions, missing keywords, and recommended job roles.

## Innovation Highlights
- Dual-mode workflow: analyze existing resume or build one from scratch.
- Role-aware scoring engine for AI, full stack, data science, frontend, and backend roles.
- ATS keyword intelligence with missing keyword surfacing.
- Template-based builder with export-to-PDF support.