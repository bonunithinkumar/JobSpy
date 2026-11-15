from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile
from src.services.matching.normalization import (
    normalize_skill, 
    normalize_role, 
    calculate_overlap_score,
    match_role_priority,
    evaluate_location_fit,
    format_skill_display,
    is_experience_eligible,
    is_senior_title,
    extract_experience_years_from_text
)

class DeterministicMatcher:
    def __init__(self):
        # Balanced Deterministic Weights (Sum = 1.00)
        # Skill: 35% - strong technical alignment
        # Role: 30% - career direction & target titles
        # Experience: 20% - level appropriateness with hard gates
        # Location: 15% - country / city / verified remote alignment
        self.SKILL_WEIGHT = 0.35
        self.ROLE_WEIGHT = 0.30
        self.EXPERIENCE_WEIGHT = 0.20
        self.LOCATION_WEIGHT = 0.15

    def evaluate(self, job: JobAnalysis, user: UserProfile) -> dict:
        """
        Evaluates the objective fit of the job against the user profile.
        Returns a dictionary of raw deterministic metrics.
        """
        # Aggregate user skills from profile and projects
        user_skills = set(user.skills)
        for p in user.projects:
            for tech in p.tech_stack:
                user_skills.add(tech)
        
        # Skill Match
        req_score, req_matched, req_missing = calculate_overlap_score(
            job.required_skills, user_skills, normalize_skill
        )
        pref_score, pref_matched, pref_missing = calculate_overlap_score(
            job.preferred_skills, user_skills, normalize_skill
        )
        
        if not job.required_skills and job.preferred_skills:
            skill_score = pref_score
        else:
            # Required is 80% of the skill score, preferred is 20% bonus (capped at 100)
            skill_score = min(100.0, req_score * 0.8 + pref_score * 0.2)
        
        if not job.required_skills and not job.preferred_skills:
            skill_score = 100.0 # No skills required -> 100% fit
            
        # Role Fit with Priority Weighting
        role_score, matched_role_index = match_role_priority(job.job_title, user.target_roles)
        
        # Location Fit with Country/Region Normalization and Neutral Fallback
        loc_score, loc_reason = evaluate_location_fit(
            job.location,
            job.remote_status,
            job.job_title,
            user.locations,
            user.remote_preference
        )

        # Experience Fit with Profile-Driven Eligibility Gating
        is_eligible, elig_reason = is_experience_eligible(
            user.experience_years,
            job.experience_min_years,
            job.job_title,
            experience_level=getattr(user, "experience_level", None),
            target_roles=user.target_roles
        )
        if loc_score == 0.0:
            is_eligible = False
            elig_reason = loc_reason

        exp_score = 100.0
        if not is_eligible and (is_senior_title(job.job_title) or (job.experience_min_years and user.experience_years and job.experience_min_years >= 2.0 and user.experience_years <= 1.0)):
            exp_score = 0.0
        elif user.experience_years is not None:
            if job.experience_min_years is not None and user.experience_years < job.experience_min_years:
                diff = job.experience_min_years - user.experience_years
                exp_score = max(25.0, 100.0 - (diff * 20.0))
            elif job.experience_max_years is not None and user.experience_years > job.experience_max_years:
                diff = user.experience_years - job.experience_max_years
                exp_score = max(50.0, 100.0 - (diff * 10.0))
            
        # Calculate Final Deterministic Score
        final_score = (
            (skill_score * self.SKILL_WEIGHT) +
            (role_score * self.ROLE_WEIGHT) +
            (exp_score * self.EXPERIENCE_WEIGHT) +
            (loc_score * self.LOCATION_WEIGHT)
        )
        if not is_eligible:
            final_score = min(35.0, final_score * 0.35)
        
        return {
            "deterministic_score": final_score,
            "skill_score": skill_score,
            "role_score": role_score,
            "exp_score": exp_score,
            "loc_score": loc_score,
            "is_eligible": is_eligible,
            "eligibility_reason": elig_reason,
            "matched_required": req_matched,
            "missing_required": req_missing,
            "matched_preferred": pref_matched,
            "missing_preferred": pref_missing,
            "matched_role_index": matched_role_index,
            "location_reason": loc_reason
        }

    def evaluate_raw_job(self, title: str, complete_jd: str, location: str, remote_status: str, user: UserProfile) -> dict:
        """
        Evaluates a raw job posting directly from JD text, title, and location
        WITHOUT requiring prior LLM JD analysis. Enables fast screening of hundreds of jobs.
        """
        from src.services.matching.normalization import (
            extract_skills_from_text,
            extract_jd_skill_tokens,
            extract_experience_years_from_text
        )

        # 1. Aggregate user skills (profile skills + all project tech stacks)
        user_skills = set(user.skills)
        for p in user.projects:
            for tech in p.tech_stack:
                user_skills.add(tech)

        norm_user_skills = {normalize_skill(s) for s in user_skills}

        # 2. Skill scoring — benchmarked against the JD's own skill demand
        jd_skills = extract_jd_skill_tokens(complete_jd)
        matched_jd_skills = [s for s in jd_skills if s in norm_user_skills]

        if not user_skills:
            skill_score = 100.0
        elif not jd_skills:
            skill_score = 70.0
        else:
            benchmark = max(4, min(len(jd_skills), 12))
            skill_score = min(100.0, (len(matched_jd_skills) / benchmark) * 100.0)

        matched_your_skills, _ = extract_skills_from_text(complete_jd, list(user_skills))
        missing_from_jd = [s for s in jd_skills if s not in norm_user_skills]
        formatted_missing = [format_skill_display(s) for s in missing_from_jd]

        # 3. Role Fit with Priority Weighting
        role_score, matched_role_index = match_role_priority(title, user.target_roles)

        # 4. Location Fit
        loc_score, loc_reason = evaluate_location_fit(
            location,
            remote_status,
            title,
            user.locations,
            user.remote_preference
        )

        # 5. Experience Fit from JD text with Profile-Driven Eligibility Gating
        req_exp = extract_experience_years_from_text(complete_jd)
        is_eligible, elig_reason = is_experience_eligible(
            user.experience_years,
            req_exp,
            title,
            experience_level=getattr(user, "experience_level", None),
            target_roles=user.target_roles
        )
        if loc_score == 0.0:
            is_eligible = False
            elig_reason = loc_reason

        exp_score = 100.0
        if not is_eligible and (is_senior_title(title) or (req_exp and user.experience_years and req_exp >= 2.0 and user.experience_years <= 1.0)):
            exp_score = 0.0
        elif user.experience_years is not None and req_exp is not None:
            if user.experience_years < req_exp:
                diff = req_exp - user.experience_years
                exp_score = max(25.0, 100.0 - (diff * 20.0))

        # 6. Final Deterministic Score
        final_score = (
            (skill_score * self.SKILL_WEIGHT) +
            (role_score * self.ROLE_WEIGHT) +
            (exp_score * self.EXPERIENCE_WEIGHT) +
            (loc_score * self.LOCATION_WEIGHT)
        )
        if not is_eligible:
            final_score = min(35.0, final_score * 0.35)

        return {
            "deterministic_score": final_score,
            "skill_score": skill_score,
            "role_score": role_score,
            "exp_score": exp_score,
            "loc_score": loc_score,
            "is_eligible": is_eligible,
            "eligibility_reason": elig_reason,
            "matched_required": matched_your_skills,
            "missing_required": formatted_missing,
            "matched_preferred": [],
            "missing_preferred": [],
            "matched_role_index": matched_role_index,
            "location_reason": loc_reason
        }


