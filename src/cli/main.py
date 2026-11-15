import argparse
import sys
import json
from pydantic import ValidationError
from typing import List

from src.database.session import init_db, get_db
from src.schemas.project import ProjectDraft
from src.services.project import ProjectService
from src.services.extraction import extract_text_from_file, extract_projects_from_resume
from src.services.jd_analyzer import analyze_jd
from src.schemas.jd import JobAnalysis
from src.schemas.matching import UserProfile
from src.services.matching.matcher import HybridMatcher
from src.services.selection.selector import ProjectSelector
from src.services.tailoring.tailor import ResumeTailor
from src.schemas.tailoring import TailoringResult
from src.services.validation.fact_checker import FactChecker
from src.services.profile_builder import build_user_profile

def print_project(p, is_draft=False):
    prefix = "[DRAFT] " if is_draft else ""
    print(f"\n{'-'*40}")
    print(f"{prefix}Project: {p.name}")
    print(f"Problem Statement: {p.problem_statement}")
    print(f"Solution: {p.solution}")
    print(f"Tech Stack: {', '.join(p.tech_stack) if isinstance(p.tech_stack, list) else p.tech_stack}")
    print(f"Procedure: {p.procedure}")
    print(f"Results: {p.results}")
    
    # print optional fields if present
    if p.description: print(f"Description: {p.description}")
    if p.role: print(f"Role: {p.role}")
    if p.architecture: print(f"Architecture: {p.architecture}")
    if p.dataset: print(f"Dataset: {p.dataset}")
    if p.algorithms: print(f"Algorithms: {', '.join(p.algorithms)}")
    if p.metrics: print(f"Metrics: {', '.join(p.metrics)}")
    if p.challenges: print(f"Challenges: {p.challenges}")
    if p.deployment: print(f"Deployment: {p.deployment}")
    if p.links: print(f"Links: {', '.join(p.links)}")
    if p.keywords: print(f"Keywords: {', '.join(p.keywords)}")
    if p.domain: print(f"Domain: {p.domain}")
    if hasattr(p, 'id'):
        print(f"ID: {p.id}")
    print(f"{'-'*40}\n")

def cmd_add(args):
    print("--- Manual Project Creation ---")
    print("Please fill in the 6 required fields:")
    name = input("Project name: ").strip()
    problem_statement = input("Problem statement: ").strip()
    solution = input("Solution: ").strip()
    tech_stack_input = input("Complete tech stack (comma-separated): ").strip()
    procedure = input("Procedure / approach: ").strip()
    results = input("End results / outcomes: ").strip()

    if not all([name, problem_statement, solution, tech_stack_input, procedure, results]):
        print("Error: All 6 mandatory fields are required. Missing required fields.")
        sys.exit(1)

    print("\nOptional fields (press Enter to skip):")
    description = input("Description: ").strip() or None
    role = input("My role/contribution: ").strip() or None
    architecture = input("Architecture: ").strip() or None
    dataset = input("Dataset/data source: ").strip() or None
    algorithms_input = input("Algorithms/models (comma-separated): ").strip()
    metrics_input = input("Metrics (comma-separated): ").strip()
    challenges = input("Challenges and how they were solved: ").strip() or None
    deployment = input("Deployment: ").strip() or None
    links_input = input("Links (comma-separated): ").strip()
    keywords_input = input("Keywords (comma-separated): ").strip()
    domain = input("Domain: ").strip() or None

    tech_stack = [t.strip() for t in tech_stack_input.split(",")] if tech_stack_input else []
    algorithms = [a.strip() for a in algorithms_input.split(",")] if algorithms_input else None
    metrics = [m.strip() for m in metrics_input.split(",")] if metrics_input else None
    links = [l.strip() for l in links_input.split(",")] if links_input else None
    keywords = [k.strip() for k in keywords_input.split(",")] if keywords_input else None

    try:
        draft = ProjectDraft(
            name=name,
            problem_statement=problem_statement,
            solution=solution,
            tech_stack=tech_stack,
            procedure=procedure,
            results=results,
            description=description,
            role=role,
            architecture=architecture,
            dataset=dataset,
            algorithms=algorithms,
            metrics=metrics,
            challenges=challenges,
            deployment=deployment,
            links=links,
            keywords=keywords,
            domain=domain
        )
    except ValidationError as e:
        print("\nValidation Error:")
        print(e)
        sys.exit(1)

    db = next(get_db())
    project = ProjectService.create_project(db, draft)
    print(f"\nSuccess! Project '{project.name}' saved with ID {project.id}")

def edit_draft(draft: ProjectDraft) -> ProjectDraft:
    print("\nEditing Draft (press Enter to keep current value):")
    data = draft.model_dump()
    for key, value in data.items():
        if isinstance(value, list):
            current = ", ".join(value)
            new_val = input(f"{key} [{current}]: ").strip()
            if new_val:
                data[key] = [v.strip() for v in new_val.split(",")]
        else:
            current = value if value is not None else ""
            new_val = input(f"{key} [{current}]: ").strip()
            if new_val:
                data[key] = new_val

    try:
        return ProjectDraft(**data)
    except ValidationError as e:
        print(f"Invalid edits: {e}")
        return draft

def cmd_extract(args):
    print(f"Reading file: {args.file}")
    try:
        text = extract_text_from_file(args.file)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
        
    print("Extracting projects via AI... This may take a moment.")
    try:
        drafts = extract_projects_from_resume(text)
    except Exception as e:
        print(f"AI Extraction failed: {e}")
        sys.exit(1)
        
    if not drafts:
        print("No projects found in the resume.")
        return

    db = next(get_db())
    
    print(f"\nFound {len(drafts)} distinct projects.")
    for draft in drafts:
        current_draft = draft
        while True:
            print_project(current_draft, is_draft=True)
            choice = input("[A]pprove, [E]dit, or [R]eject this draft? (A/E/R): ").strip().upper()
            
            if choice == 'A':
                try:
                    project = ProjectService.create_project(db, current_draft)
                    print(f"Saved project '{project.name}' with ID {project.id}")
                except Exception as e:
                    print(f"Failed to save project: {e}")
                break
            elif choice == 'E':
                current_draft = edit_draft(current_draft)
            elif choice == 'R':
                print(f"Discarded draft '{current_draft.name}'")
                break
            else:
                print("Invalid choice. Please enter A, E, or R.")

def cmd_list(args):
    db = next(get_db())
    projects = ProjectService.list_projects(db)
    if not projects:
        print("No projects found.")
    else:
        for p in projects:
            print_project(p)

def cmd_view(args):
    db = next(get_db())
    project = ProjectService.get_project(db, args.id)
    if not project:
        print(f"Project with ID {args.id} not found.")
    else:
        print_project(project)

def cmd_edit(args):
    db = next(get_db())
    project = ProjectService.get_project(db, args.id)
    if not project:
        print(f"Project with ID {args.id} not found.")
        return
        
    print(f"Editing Project ID {args.id}: {project.name}")
    print("Press Enter to keep current value.")
    
    # We will build a dictionary of edits
    edits = {}
    
    # We map current values to prompt the user
    name = input(f"Project name [{project.name}]: ").strip()
    if name: edits['name'] = name
    
    ps = input(f"Problem statement [{project.problem_statement}]: ").strip()
    if ps: edits['problem_statement'] = ps
    
    sol = input(f"Solution [{project.solution}]: ").strip()
    if sol: edits['solution'] = sol
    
    ts = input(f"Complete tech stack [{', '.join(project.tech_stack)}]: ").strip()
    if ts: edits['tech_stack'] = [t.strip() for t in ts.split(",")]
    
    proc = input(f"Procedure [{project.procedure}]: ").strip()
    if proc: edits['procedure'] = proc
    
    res = input(f"Results [{project.results}]: ").strip()
    if res: edits['results'] = res
    
    try:
        # Create a new draft with merged values for validation
        dump = {
            "name": edits.get('name', project.name),
            "problem_statement": edits.get('problem_statement', project.problem_statement),
            "solution": edits.get('solution', project.solution),
            "tech_stack": edits.get('tech_stack', project.tech_stack),
            "procedure": edits.get('procedure', project.procedure),
            "results": edits.get('results', project.results),
            "description": project.description,
            "role": project.role,
            "architecture": project.architecture,
            "dataset": project.dataset,
            "algorithms": project.algorithms,
            "metrics": project.metrics,
            "challenges": project.challenges,
            "deployment": project.deployment,
            "links": project.links,
            "keywords": project.keywords,
            "domain": project.domain,
        }
        draft = ProjectDraft(**dump)
        updated = ProjectService.update_project(db, args.id, draft)
        print(f"Project {args.id} updated successfully.")
    except ValidationError as e:
        print(f"Validation Error during update: {e}")

def cmd_delete(args):
    db = next(get_db())
    success = ProjectService.delete_project(db, args.id)
    if success:
        print(f"Project {args.id} deleted.")
    else:
        print(f"Project with ID {args.id} not found.")

def print_jd_analysis(jd):
    print("\nJOB TITLE:")
    print(jd.job_title if jd.job_title else "N/A")
    
    print("\nCOMPANY:")
    print(jd.company_name if jd.company_name else "N/A")
    
    print("\nLOCATION:")
    print(jd.location if jd.location else "N/A")
    
    print("\nREMOTE:")
    print(jd.remote_status if jd.remote_status else "N/A")
    
    print("\nEXPERIENCE:")
    if jd.experience_min_years is not None and jd.experience_max_years is not None:
        print(f"{jd.experience_min_years}-{jd.experience_max_years} years")
    elif jd.experience_min_years is not None:
        print(f"{jd.experience_min_years}+ years")
    elif jd.experience_max_years is not None:
        print(f"Up to {jd.experience_max_years} years")
    else:
        print("N/A")
        
    print("\nREQUIRED SKILLS:")
    if jd.required_skills:
        for s in jd.required_skills: print(f"- {s}")
    else:
        print("N/A")
        
    print("\nPREFERRED SKILLS:")
    if jd.preferred_skills:
        for s in jd.preferred_skills: print(f"- {s}")
    else:
        print("N/A")
        
    print("\nRESPONSIBILITIES:")
    if jd.responsibilities:
        for r in jd.responsibilities: print(f"- {r}")
    else:
        print("N/A")
        
    print("\nQUALIFICATIONS:")
    if jd.qualifications:
        for q in jd.qualifications: print(f"- {q}")
    else:
        print("N/A")
        
    print("\nKEYWORDS:")
    if jd.keywords:
        for k in jd.keywords: print(f"- {k}")
    else:
        print("N/A")

def cmd_analyze_jd(args):
    print(f"Reading JD file: {args.file}")
    try:
        text = extract_text_from_file(args.file)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
        
    print("Analyzing Job Description via AI... This may take a moment.")
    try:
        analysis = analyze_jd(text)
    except Exception as e:
        print(f"AI JD Analysis failed: {e}")
        sys.exit(1)
        
    if args.json:
        print(analysis.model_dump_json(indent=2))
    else:
        print_jd_analysis(analysis)

def print_match_result(r, job_title):
    print(f"\nJOB:\n{job_title or 'Unknown Role'}")
    print(f"\nHYBRID MATCH:\n{r.overall_match_score:.1f}%")
    print(f"\nDETERMINISTIC SCORE:\n{r.deterministic_score:.1f}%")
    if r.llm_score is not None:
        print(f"\nLLM SCORE:\n{r.llm_score:.1f}%")
    else:
        print("\nLLM SCORE:\nUnavailable")
        
    print(f"\nROLE FIT:\n{r.role_fit:.1f}%")
    print(f"\nSKILL MATCH:\n{r.skill_match:.1f}%")
    print(f"\nEXPERIENCE FIT:\n{r.experience_fit:.1f}%")
    print(f"\nLOCATION FIT:\n{r.location_fit:.1f}%")
    print(f"\nPREFERENCE FIT:\n{r.preference_fit:.1f}%")
    
    print("\nMATCHED REQUIRED SKILLS:")
    for s in r.matched_required_skills: print(f"- {s}")
    if not r.matched_required_skills: print("- None")
        
    print("\nMISSING REQUIRED SKILLS:")
    for s in r.missing_required_skills: print(f"- {s}")
    if not r.missing_required_skills: print("- None")
        
    print("\nMATCHED PREFERRED SKILLS:")
    for s in r.matched_preferred_skills: print(f"- {s}")
    if not r.matched_preferred_skills: print("- None")
        
    print("\nMISSING PREFERRED SKILLS:")
    for s in r.missing_preferred_skills: print(f"- {s}")
    if not r.missing_preferred_skills: print("- None")
        
    print("\nCONTEXTUAL MATCHES:")
    for m in r.contextual_matches: print(f"- {m}")
    if not r.contextual_matches: print("- None")
        
    print("\nSTRENGTHS:")
    for s in r.strengths: print(f"- {s}")
    if not r.strengths: print("- None")
        
    print("\nGAPS:")
    for g in r.gaps: print(f"- {g}")
    if not r.gaps: print("- None")
        
    print(f"\nCONFIDENCE:\n{r.confidence}")
    print(f"\nRECOMMENDATION:\n{r.recommendation}")
    print(f"\nEXPLANATION:\n{r.explanation}\n")

def cmd_match_job(args):
    # Load JobAnalysis from JSON
    try:
        with open(args.file, 'r') as f:
            data = json.load(f)
            job = JobAnalysis(**data)
    except Exception as e:
        print(f"Error loading JobAnalysis JSON: {e}")
        sys.exit(1)
        
    # Build UserProfile from Phase 1 DB
    db = next(get_db())
    user = build_user_profile(db)
    
    print("Running Hybrid Matcher... This may take a moment.")
    matcher = HybridMatcher()
    result = matcher.evaluate_job(job, user)
    
    if getattr(args, 'json', False):
        print(result.model_dump_json(indent=2))
    else:
        print_match_result(result, job.job_title)

def cmd_rank_projects(args):
    try:
        with open(args.file, 'r') as f:
            data = json.load(f)
            job = JobAnalysis(**data)
    except Exception as e:
        print(f"Error loading JobAnalysis JSON: {e}")
        sys.exit(1)
        
    db = next(get_db())
    user = build_user_profile(db)
    drafts = user.projects
        
    print("Ranking projects... This may take a moment per project.")
    selector = ProjectSelector()
    results = selector.evaluate_projects(job, drafts)
    
    if getattr(args, 'json', False):
        import json as j
        # Pydantic v2 dump
        print(j.dumps([r.model_dump() for r in results], indent=2))
        return
        
    print(f"\nPROJECT RANKING for: {job.job_title}")
    print("─" * 40)
    for i, r in enumerate(results, 1):
        print(f"\n{i}. {r.project_name}")
        print(f"   Final relevance: {r.final_relevance_score:.1f}%")
        print(f"   Deterministic: {r.deterministic_score:.1f}%")
        llm = f"{r.llm_score:.1f}%" if r.llm_score is not None else "Unavailable"
        print(f"   LLM: {llm}")
        print(f"   Confidence: {r.confidence}")
        
        print("\n   Required evidence:")
        for s in r.matched_required_requirements: print(f"   - {s}")
        if not r.matched_required_requirements: print("   - None")
            
        print("\n   Preferred evidence:")
        for s in r.matched_preferred_requirements: print(f"   - {s}")
        if not r.matched_preferred_requirements: print("   - None")
            
        print("\n   Contextual matches:")
        for s in r.contextual_matches: print(f"   - {s}")
        if not r.contextual_matches: print("   - None")
            
        print("\n   Gaps:")
        for s in r.uncovered_requirements: print(f"   - {s}")
        if not r.uncovered_requirements: print("   - None")
            
        print("\n   Explanation:")
        print(f"   {r.explanation}")
        print("─" * 40)

def cmd_tailor_resume(args):
    try:
        with open(args.file, 'r') as f:
            data = json.load(f)
            job = JobAnalysis(**data)
    except Exception as e:
        print(f"Error loading JobAnalysis JSON: {e}")
        sys.exit(1)
        
    db = next(get_db())
    user = build_user_profile(db)
    drafts = user.projects
    
    print("Running Phase 3 Matcher...")
    matcher = HybridMatcher()
    match_result = matcher.evaluate_job(job, user)
    
    print("Running Phase 4 Selector...")
    selector = ProjectSelector()
    ranked_projects = selector.evaluate_projects(job, drafts)
    
    # We take the top 3 projects to feed the tailor
    top_drafts = []
    # Match ranked projects back to drafts
    for rp in ranked_projects[:3]:
        for d in drafts:
            if d.name == rp.project_name:
                top_drafts.append(d)
                break
                
    print("Running Phase 5 Tailoring Engine... This will take a moment.")
    tailor = ResumeTailor()
    tailoring_result = tailor.tailor_resume(
        job=job,
        user=user,
        match_result=match_result,
        top_projects=top_drafts
    )
    
    if getattr(args, 'json', False):
        print(tailoring_result.model_dump_json(indent=2))
        return
        
    print(f"\nTAILORED RESUME CONTENT for: {job.job_title}")
    print("═" * 60)
    print("SUMMARY:")
    print(tailoring_result.resume_content.summary.text)
    
    print("\nSKILLS:")
    for cat, skills in tailoring_result.resume_content.skills.items():
        print(f"{cat}: {', '.join(skills)}")
        
    print("\nPROJECTS:")
    for p in tailoring_result.resume_content.projects:
        print(f"- {p.project_name}")
        for b in p.bullets:
            print(f"  * {b.text}")
            
    print("\n═" * 60)
    print("ATS OPTIMIZATION ANALYSIS:")
    ats = tailoring_result.ats_analysis
    print(f"Required Skill Coverage: {ats.required_skill_coverage}%")
    print(f"Preferred Skill Coverage: {ats.preferred_skill_coverage}%")
    
    if ats.supported_terms_used:
        print("\nSupported Terms Used:")
        for t in ats.supported_terms_used: print(f" - {t}")
        
    if ats.supported_terms_not_used:
        print("\nSupported Terms Not Used (Omitted for brevity):")
        for t in ats.supported_terms_not_used: print(f" - {t}")
        
    if ats.unsupported_terms_excluded:
        print("\nUnsupported Terms Safely Excluded (Prevented Hallucination):")
        for t in ats.unsupported_terms_excluded: print(f" - {t}")
        
    if ats.unsupported_claims_detected:
        print("\n[WARNING] Unsupported Claims Detected (Hallucinations):")
        for t in ats.unsupported_claims_detected: print(f" - {t}")
        
    if ats.keyword_overuse_flags:
        print("\n[WARNING] Keyword Overuse Detected:")
        for f in ats.keyword_overuse_flags: print(f" - {f}")

def cmd_fact_check(args):
    try:
        with open(args.file, 'r') as f:
            data = json.load(f)
            tailoring_result = TailoringResult(**data)
    except Exception as e:
        print(f"Error loading TailoringResult JSON: {e}")
        sys.exit(1)
        
    db = next(get_db())
    user = build_user_profile(db)
    
    checker = FactChecker()
    val_result = checker.validate(tailoring_result, user)
    
    print("\nFACT CHECK")
    print("────────────────────────")
    print(f"STATUS: {val_result.status.value}\n")
    print(f"Checked items: {val_result.checked_items}\n")
    
    if val_result.unsupported_technologies:
        print("Unsupported technologies:")
        for i in val_result.unsupported_technologies: print(f"- {i}")
    else:
        print("Unsupported technologies: None")
        
    if val_result.unsupported_numbers:
        print("Unsupported numbers:")
        for i in val_result.unsupported_numbers: print(f"- {i}")
    else:
        print("Unsupported numbers: None")
        
    if val_result.unsupported_experience:
        print("Unsupported experience:")
        for i in val_result.unsupported_experience: print(f"- {i}")
    else:
        print("Unsupported experience: None")
        
    if val_result.unsupported_certifications:
        print("Unsupported certifications:")
        for i in val_result.unsupported_certifications: print(f"- {i}")
    else:
        print("Unsupported certifications: None")
        
    if val_result.unsupported_project_claims:
        print("Unsupported project claims:")
        for i in val_result.unsupported_project_claims: print(f"- {i}")
    else:
        print("Unsupported project claims: None")
        
    if val_result.issues:
        print("\nIssues:")
        for i in val_result.issues: print(f"- {i}")
        
    if val_result.uncertain_claims:
        print("\nUncertain claims (Needs Review):")
        for i in val_result.uncertain_claims: print(f"- {i}")
        
    print(f"\nRecommendation:\n{val_result.recommendation}")

def cmd_discover_jobs(args):
    db = next(get_db())
    user = build_user_profile(db)
    
    if not user.target_roles:
        print("Error: Profile target_roles is empty. Cannot filter jobs.")
        sys.exit(1)
        
    print(f"Starting Job Discovery... Filtering by roles: {user.target_roles}")
    from src.services.discovery.service import JobDiscoveryService
    service = JobDiscoveryService()
    
    try:
        result = service.discover_jobs(db, user)
        print("\n--- Discovery Complete ---")
        print(f"Source: {result['source']}")
        print(f"Fetched Total: {result['fetched']}")
        print(f"New Jobs Added: {result['new_jobs']}")
        print(f"Jobs Updated: {result['updated_jobs']}")
        print(f"Duplicates Ignored: {result['duplicates_removed']}")
    except Exception as e:
        print(f"Error during job discovery: {e}")
        sys.exit(1)

def main():
    init_db()
    
    parser = argparse.ArgumentParser(description="JobSPY Phase 1 CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    add_parser = subparsers.add_parser("add", help="Manually add a project")
    add_parser.set_defaults(func=cmd_add)
    
    extract_parser = subparsers.add_parser("extract", help="Extract projects from a resume")
    extract_parser.add_argument("file", help="Path to PDF or TXT resume file")
    extract_parser.set_defaults(func=cmd_extract)
    
    list_parser = subparsers.add_parser("list", help="List all projects")
    list_parser.set_defaults(func=cmd_list)
    
    view_parser = subparsers.add_parser("view", help="View a specific project")
    view_parser.add_argument("id", type=int, help="Project ID")
    view_parser.set_defaults(func=cmd_view)
    
    edit_parser = subparsers.add_parser("edit", help="Edit a specific project")
    edit_parser.add_argument("id", type=int, help="Project ID")
    edit_parser.set_defaults(func=cmd_edit)
    
    delete_parser = subparsers.add_parser("delete", help="Delete a specific project")
    delete_parser.add_argument("id", type=int, help="Project ID")
    delete_parser.set_defaults(func=cmd_delete)
    
    analyze_jd_parser = subparsers.add_parser("analyze-jd", help="Analyze a Job Description")
    analyze_jd_parser.add_argument("--file", required=True, help="Path to the JD text file")
    analyze_jd_parser.add_argument("--json", action="store_true", help="Output raw JSON instead of formatted text")
    analyze_jd_parser.set_defaults(func=cmd_analyze_jd)
    
    match_job_parser = subparsers.add_parser("match-job", help="Match a job analysis against your profile")
    match_job_parser.add_argument("--file", required=True, help="Path to the JobAnalysis JSON file")
    match_job_parser.add_argument("--json", action="store_true", help="Output raw JSON instead of formatted text")
    match_job_parser.set_defaults(func=cmd_match_job)
    
    rank_projects_parser = subparsers.add_parser("rank-projects", help="Rank your projects against a JD")
    rank_projects_parser.add_argument("--file", required=True, help="Path to the JobAnalysis JSON file")
    rank_projects_parser.add_argument("--json", action="store_true", help="Output raw JSON instead of formatted text")
    rank_projects_parser.set_defaults(func=cmd_rank_projects)
    
    tailor_resume_parser = subparsers.add_parser("tailor-resume", help="Tailor a resume for a specific JobAnalysis")
    tailor_resume_parser.add_argument("--file", required=True, help="Path to the JobAnalysis JSON file")
    tailor_resume_parser.add_argument("--json", action="store_true", help="Output raw JSON instead of formatted text")
    tailor_resume_parser.set_defaults(func=cmd_tailor_resume)
    
    fact_check_parser = subparsers.add_parser("fact-check", help="Fact check a TailoringResult")
    fact_check_parser.add_argument("--file", required=True, help="Path to the TailoringResult JSON file")
    fact_check_parser.set_defaults(func=cmd_fact_check)

    discover_jobs_parser = subparsers.add_parser("discover-jobs", help="Fetch new jobs from ATS sources")
    discover_jobs_parser.set_defaults(func=cmd_discover_jobs)
    
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
