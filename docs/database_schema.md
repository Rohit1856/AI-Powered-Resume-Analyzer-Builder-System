# Database Schema

## `resume_analysis`
- `id` INTEGER PRIMARY KEY
- `candidate_name` VARCHAR(120)
- `email` VARCHAR(255)
- `target_role` VARCHAR(120)
- `overall_score` FLOAT
- `ats_score` FLOAT
- `extracted_skills` TEXT
- `missing_keywords` TEXT
- `created_at` DATETIME

## `resume_profile`
- `id` INTEGER PRIMARY KEY
- `full_name` VARCHAR(120)
- `email` VARCHAR(255)
- `phone` VARCHAR(40)
- `city` VARCHAR(80)
- `summary` TEXT
- `skills` TEXT
- `experience` TEXT
- `education` TEXT
- `template_name` VARCHAR(60)
- `created_at` DATETIME

## Notes
- SQLite is used by default for easy academic setup.
- MongoDB or MySQL can be integrated by swapping the SQLAlchemy URI.
- Skills, experience, and education are stored as serialized JSON for fast prototyping.