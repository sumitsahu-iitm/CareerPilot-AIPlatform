import json
import re


def _terms(value: str) -> set[str]:
    return {item.casefold() for item in re.findall(r"[A-Za-z0-9+#.]+", value) if len(item) > 1}


def _score(required: set[str], available: set[str]) -> int:
    if not required:
        return 50
    return round(100 * len(required & available) / len(required))


def _list_terms(values: object) -> set[str]:
    if not isinstance(values, list):
        return set()
    return _terms(" ".join(str(value) for value in values))


def score_job(job: dict, profile_criteria: dict) -> dict:
    """Deterministic baseline score; surface dimensions and explicit hard-constraint flags."""
    text = f"{job['title']} {job['company']} {job['location']} {job['description']}"
    available = _terms(text)
    job_terms = _terms(text)
    required_skills = _list_terms(profile_criteria.get("required_skills"))
    preferred_skills = _list_terms(profile_criteria.get("preferred_skills"))
    candidate_skills = _list_terms(profile_criteria.get("candidate_skills"))
    target_titles = _list_terms(profile_criteria.get("target_titles"))
    target_locations = _list_terms(profile_criteria.get("locations"))
    target_skill_hit_rate = _score(required_skills | preferred_skills, job_terms)
    candidate_skill_match = _score(candidate_skills, job_terms)
    skill = min(candidate_skill_match, target_skill_hit_rate) if candidate_skills else target_skill_hit_rate
    role = _score(target_titles, _terms(job["title"]))
    location = _score(target_locations, _terms(job["location"])) if target_locations else 70
    experience_terms = _list_terms(profile_criteria.get("candidate_experience"))
    experience = _score(experience_terms, job_terms) if experience_terms else 50
    domain_terms = _list_terms(profile_criteria.get("candidate_domains"))
    domain = _score(domain_terms, job_terms) if domain_terms else 50
    leadership_terms = _list_terms(profile_criteria.get("architecture_leadership"))
    architecture_leadership = _score(leadership_terms, job_terms) if leadership_terms else 50
    dimensions = {"technical_skills": skill, "relevant_experience": experience, "role_seniority": role,
                  "domain_expertise": domain, "architecture_leadership": architecture_leadership,
                  "location_compensation": location}
    overall = round(skill * .25 + experience * .20 + role * .15 + domain * .15 + architecture_leadership * .15 + location * .10)
    excluded = _list_terms(profile_criteria.get("excluded_companies"))
    mandatory_missing = sorted(required_skills - job_terms)
    candidate_gaps = sorted(required_skills - candidate_skills) if candidate_skills else []
    hard_failures = []
    if _terms(job["company"]) & excluded:
        hard_failures.append("Company is on the excluded list")
    if profile_criteria.get("enforce_required_skills") and mandatory_missing:
        hard_failures.append("One or more mandatory skills are missing")
    return {"overall": overall, "dimensions": dimensions, "matching_skills": sorted((required_skills | preferred_skills) & job_terms),
            "missing_skills": mandatory_missing, "candidate_skill_gaps": candidate_gaps,
            "hard_constraint_failures": hard_failures,
            "recommendation": "deprioritize" if hard_failures else "review" if overall >= 60 else "low_match"}


def encoded_score(result: dict) -> str:
    return json.dumps(result, sort_keys=True)
