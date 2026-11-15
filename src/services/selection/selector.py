from typing import List, Dict, Set
from src.schemas.jd import JobAnalysis
from src.schemas.project import ProjectDraft
from src.schemas.selection import ProjectRelevanceResult
from src.services.selection.deterministic_relevance import DeterministicRelevanceEvaluator
from src.services.matching.normalization import normalize_skill

class ProjectSelector:
    """
    Selects top candidate projects for a job using deterministic scoring
    and diversity rules. Costs exactly 0 tokens per job.
    """
    def __init__(self):
        self.deterministic = DeterministicRelevanceEvaluator()

    def evaluate_projects(self, job: JobAnalysis, projects: List[ProjectDraft]) -> List[ProjectRelevanceResult]:
        if not projects:
            return []

        # 1. Deterministic evaluation for ALL projects (0 LLM tokens per job)
        scored_projects = []
        for p in projects:
            det_res = self.deterministic.evaluate(job, p)
            final_score = det_res["deterministic_score"]
            rec = self._get_recommendation(final_score)

            res_obj = ProjectRelevanceResult(
                project_id=getattr(p, 'id', None),
                project_name=p.name,
                final_relevance_score=final_score,
                deterministic_score=final_score,
                llm_score=None,

                skill_relevance=det_res["skill_relevance"],
                technology_relevance=det_res["technology_relevance"],
                responsibility_relevance=det_res["responsibility_relevance"],
                domain_relevance=det_res["domain_relevance"],
                problem_solution_relevance=det_res["domain_relevance"],
                methodology_relevance=det_res["skill_relevance"],
                evidence_strength="Strong" if det_res["is_flagship"] or final_score >= 70 else "Moderate",

                matched_required_requirements=det_res["matched_required"],
                matched_preferred_requirements=det_res["matched_preferred"],
                uncovered_requirements=det_res["missing_required"],
                contextual_matches=[],

                strengths=det_res["strengths"],
                weaknesses=det_res["weaknesses"],
                explanation=det_res["explanation"],
                confidence="High",
                recommendation=rec
            )
            scored_projects.append((res_obj, p))

        # 2. Sort by final relevance score descending
        scored_projects.sort(key=lambda x: x[0].final_relevance_score, reverse=True)

        # 3. Apply Diversity Rule when picking top projects
        ordered_results = self._apply_diversity_rule(scored_projects)
        return ordered_results

    def _apply_diversity_rule(self, scored_items: List[tuple]) -> List[ProjectRelevanceResult]:
        """
        Ensures the top selections showcase distinct domains and technologies
        without near-duplicate project selections.
        """
        if len(scored_items) <= 1:
            return [item[0] for item in scored_items]

        selected_results = []
        selected_drafts = []
        remaining = list(scored_items)

        # Slot 1: Highest scoring project
        first_res, first_draft = remaining.pop(0)
        selected_results.append(first_res)
        selected_drafts.append(first_draft)

        def is_near_duplicate(p1: ProjectDraft, p2: ProjectDraft) -> bool:
            dom1 = normalize_skill(p1.domain or "")
            dom2 = normalize_skill(p2.domain or "")
            same_domain = bool(dom1 and dom2 and (dom1 == dom2 or dom1 in dom2 or dom2 in dom1))
            
            tech1 = {normalize_skill(t) for t in (p1.tech_stack or [])}
            tech2 = {normalize_skill(t) for t in (p2.tech_stack or [])}
            tech_jaccard = (len(tech1 & tech2) / len(tech1 | tech2)) if (tech1 | tech2) else 0.0

            return same_domain and tech_jaccard > 0.65

        # Greedily pick diverse projects for top slots
        while remaining:
            best_idx = 0
            if len(selected_results) < 3:
                diverse_idx = None
                for idx, (res, draft) in enumerate(remaining):
                    is_dup = any(is_near_duplicate(draft, sel) for sel in selected_drafts)
                    if not is_dup:
                        diverse_idx = idx
                        break

                # If first remaining candidate is a near-duplicate, prefer diverse candidate
                if diverse_idx is not None and diverse_idx > 0:
                    dup_score = remaining[0][0].final_relevance_score
                    div_score = remaining[diverse_idx][0].final_relevance_score
                    if div_score >= (dup_score - 30.0) and div_score >= 35.0:
                        best_idx = diverse_idx

            chosen_res, chosen_draft = remaining.pop(best_idx)
            selected_results.append(chosen_res)
            selected_drafts.append(chosen_draft)

        return selected_results

    def _get_recommendation(self, score: float) -> str:
        if score >= 85: return "Highly Relevant"
        if score >= 70: return "Strong Evidence"
        if score >= 50: return "Moderate Evidence"
        if score >= 35: return "Weak Evidence"
        return "Not Relevant"
