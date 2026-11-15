from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile, MatchResult
from src.services.matching.deterministic_matcher import DeterministicMatcher
from src.services.matching.llm_matcher import LLMMatcher

class HybridMatcher:
    def __init__(self):
        self.deterministic = DeterministicMatcher()
        self.llm = LLMMatcher()

    def evaluate_job(self, job: JobAnalysis, user: UserProfile) -> MatchResult:
        # 1. Deterministic Evaluation
        det_result = self.deterministic.evaluate(job, user)
        det_score = det_result["deterministic_score"]
        
        # 2. LLM Evaluation
        llm_result = self.llm.evaluate(job, user)
        
        # 3. Combine Scores
        if llm_result is not None:
            # Hybrid Weighting: 60% Deterministic, 40% LLM
            final_score = (det_score * 0.6) + (llm_result.llm_score * 0.4)
            confidence = llm_result.confidence
            explanation = f"Deterministic Score: {det_score:.1f}%. LLM Contextual Score: {llm_result.llm_score:.1f}%.\nReasoning: {llm_result.reasoning}"
            strengths = llm_result.strengths
            gaps = llm_result.gaps
            c_matches = llm_result.contextual_matches
            c_gaps = llm_result.contextual_gaps
        else:
            final_score = det_score
            confidence = "Low" # Downgraded because LLM failed
            explanation = f"Fallback Mode: LLM Evaluation failed. Relying solely on deterministic objective score: {det_score:.1f}%."
            strengths = ["Objective required skills matched"] if det_result["matched_required"] else []
            gaps = ["Objective required skills missing"] if det_result["missing_required"] else []
            c_matches = []
            c_gaps = []

        # Ensure bounds
        final_score = max(0.0, min(100.0, final_score))

        # 4. Recommendation Mapping
        if final_score >= 90:
            rec = "Excellent Match"
        elif final_score >= 75:
            rec = "Strong Match"
        elif final_score >= 60:
            rec = "Good / Moderate Match"
        elif final_score >= 50:
            rec = "Weak Match"
        else:
            rec = "Poor Match"

        # 5. Construct MatchResult
        return MatchResult(
            overall_match_score=final_score,
            deterministic_score=det_score,
            llm_score=llm_result.llm_score if llm_result else None,
            
            role_fit=det_result["role_score"],
            skill_match=det_result["skill_score"],
            experience_fit=det_result["exp_score"],
            location_fit=det_result["loc_score"],
            preference_fit=100.0, # Baseline
            
            matched_required_skills=det_result["matched_required"],
            missing_required_skills=det_result["missing_required"],
            matched_preferred_skills=det_result["matched_preferred"],
            missing_preferred_skills=det_result["missing_preferred"],
            
            strengths=strengths,
            gaps=gaps,
            contextual_matches=c_matches,
            contextual_gaps=c_gaps,
            
            recommendation=rec,
            explanation=explanation,
            confidence=confidence
        )
