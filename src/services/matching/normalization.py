import re
from typing import List, Optional, Tuple

COUNTRY_REGIONS = {
    "united states": {
        "united states", "usa", "us", "u.s.", "u.s.a.", "america",
        "san francisco", "bay area", "new york", "nyc", "seattle", "austin", "boston",
        "chicago", "los angeles", "la", "california", "texas", "washington", "colorado",
        "denver", "atlanta", "georgia", "miami", "florida", "massachusetts", "illinois"
    },
    "united kingdom": {
        "united kingdom", "uk", "u.k.", "great britain", "britain", "england", "scotland", "wales",
        "london", "manchester", "cambridge", "oxford", "edinburgh", "bristol", "birmingham", "leeds", "glasgow"
    },
    "germany": {
        "germany", "deutschland", "de",
        "berlin", "munich", "münchen", "frankfurt", "hamburg", "cologne", "köln", "stuttgart",
        "düsseldorf", "dusseldorf", "leipzig", "bavaria", "hessen"
    },
    "india": {
        "india", "in", "bengaluru", "bangalore", "hyderabad", "pune", "delhi", "gurgaon", 
        "gurugram", "noida", "mumbai", "chennai", "kolkata", "ahmedabad", "karnataka", 
        "telangana", "maharashtra", "tamil nadu", "tamilnadu", "haryana", "uttar pradesh",
        "delhi ncr", "delhi/ncr", "ncr", "kochi", "cochin", "kerala", "chandigarh",
        "remote - india", "india - remote", "remote india"
    },
    "canada": {
        "canada", "ca", "toronto", "vancouver", "montreal", "ottawa", "waterloo", "calgary", "edmonton",
        "ontario", "british columbia", "quebec", "alberta"
    },
    "australia": {
        "australia", "au", "sydney", "melbourne", "brisbane", "perth", "adelaide", "canberra",
        "new south wales", "victoria", "queensland"
    },
    "singapore": {"singapore", "sg"},
    "netherlands": {"netherlands", "holland", "nl", "amsterdam", "rotterdam", "the hague", "utrecht", "eindhoven"},
    "ireland": {"ireland", "ie", "dublin", "cork", "galway", "limerick"},
    "france": {"france", "fr", "paris", "lyon", "toulouse", "marseille", "nice", "bordeaux"},
    "japan": {"japan", "jp", "tokyo", "osaka", "kyoto", "yokohama", "fukuoka", "nagoya"},
    "spain": {"spain", "españa", "es", "madrid", "barcelona", "valencia", "seville", "bilbao"},
    "poland": {"poland", "polska", "pl", "warsaw", "krakow", "kraków", "wroclaw", "wrocław", "gdansk", "gdańsk"},
    "sweden": {"sweden", "sverige", "se", "stockholm", "gothenburg", "malmö", "malmo"},
    "switzerland": {"switzerland", "schweiz", "ch", "zurich", "zürich", "geneva", "genf", "basel", "lausanne"}
}

COUNTRY_ALIASES = {
    "united states": {"united states", "usa", "us", "u.s.", "u.s.a.", "america"},
    "united kingdom": {"united kingdom", "uk", "u.k.", "great britain", "britain", "england", "scotland", "wales"},
    "germany": {"germany", "deutschland"},
    "india": {"india"},
    "canada": {"canada", "can"},
    "australia": {"australia", "aus"},
    "singapore": {"singapore"},
    "netherlands": {"netherlands", "holland"},
    "ireland": {"ireland"},
    "france": {"france"},
    "japan": {"japan"},
    "spain": {"spain", "españa"},
    "poland": {"poland", "polska"},
    "sweden": {"sweden", "sverige"},
    "switzerland": {"switzerland", "schweiz"}
}

CITY_SYNONYMS = {
    "bangalore": "bengaluru", "bengaluru": "bengaluru",
    "gurgaon": "gurugram", "gurugram": "gurugram",
    "bombay": "mumbai", "mumbai": "mumbai",
    "calcutta": "kolkata", "kolkata": "kolkata",
    "madras": "chennai", "chennai": "chennai",
    "münchen": "munich", "munich": "munich",
    "köln": "cologne", "cologne": "cologne",
    "nyc": "new york", "new york city": "new york",
    "sf": "san francisco", "bay area": "san francisco"
}

# Backward-compatibility mappings
INDIA_TECH_HUBS = COUNTRY_REGIONS["india"]
FOREIGN_REGIONS = {k: v for k, v in COUNTRY_REGIONS.items() if k != "india"}

REMOTE_ALIASES = {
    "remote", "virtual", "anywhere", "worldwide", "work from anywhere", "global", "telecommute", "wfh"
}

def resolve_country_from_target(target_str: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Given a user target location string (e.g. 'Germany', 'Berlin', 'UK', 'London', 'India', 'Hyderabad'),
    resolves:
        (canonical_country, canonical_city_or_hub)
    """
    t = target_str.strip().lower()
    if not t:
        return None, None
        
    # 1. Direct country alias check
    for country, aliases in COUNTRY_ALIASES.items():
        if t in aliases:
            return country, None
            
    # 2. City / regional hub check across all countries
    norm_city = CITY_SYNONYMS.get(t, t)
    for country, hubs in COUNTRY_REGIONS.items():
        if t in hubs or norm_city in hubs:
            return country, norm_city
        if any(re.search(rf'\b{re.escape(h)}\b', t) for h in hubs if len(h) > 2):
            return country, norm_city
            
    return None, norm_city

def resolve_job_location_country(loc_str: str) -> Optional[str]:
    """
    Identifies which country a job location string belongs to.
    e.g. 'San Francisco, CA' -> 'united states'
         'London, UK' -> 'united kingdom'
         'Berlin, Germany' -> 'germany'
         'Bengaluru, Karnataka, India' -> 'india'
    """
    if not loc_str:
        return None
    loc_clean = loc_str.lower().strip()
    
    # 1. Check country names / aliases
    for country, aliases in COUNTRY_ALIASES.items():
        for alias in aliases:
            if re.search(rf'\b{re.escape(alias)}\b', loc_clean):
                return country
                
    # 2. Check cities / regional hubs
    for country, hubs in COUNTRY_REGIONS.items():
        for hub in hubs:
            if len(hub) > 2 and re.search(rf'\b{re.escape(hub)}\b', loc_clean):
                return country
                
    return None

SENIOR_TITLE_PATTERN = re.compile(
    r"\b(senior|sr\.?|staff|lead|principal|architect|director|head\s+of|vp|vice\s+president|manager|tech\s+lead|team\s+lead)\b|"
    r"(?:engineer|developer|sde|swe)\s+(?:ii|iii|iv|v|2|3|4)\b",
    re.IGNORECASE
)

def is_senior_title(title: Optional[str]) -> bool:
    """Checks whether a job title denotes a senior, staff, lead, principal, or higher-level position."""
    if not title:
        return False
    return bool(SENIOR_TITLE_PATTERN.search(title))

def is_experience_eligible(
    candidate_exp: Optional[float],
    jd_exp_min: Optional[float],
    title: Optional[str],
    experience_level: Optional[str] = None,
    target_roles: Optional[List[str]] = None
) -> Tuple[bool, str]:
    """
    Evaluates hard experience eligibility in a profile-driven manner:
    - Checks whether candidate explicitly targeted senior roles.
    - If candidate is in 'internship' or 'fresher' tier (or exp <= 1.0) and did not target senior roles:
      - Strictly reject senior/lead/staff/principal/architect/manager/L2+ titles.
      - Strictly reject JDs requiring 2.0+ years of experience.
      - If 'internship', reject JDs requiring > 1.0 year.
    - If candidate is junior (exp <= 2.0) and did not target senior roles:
      - Reject senior/lead titles.
    - If candidate is mid-level (exp < 5.0):
      - Reject executive/director/VP roles.
    """
    if candidate_exp is None and not experience_level:
        return True, "Experience not specified (eligible by default)"

    clean_title = (title or "").strip()
    is_senior = is_senior_title(clean_title)

    # Check if user explicitly included senior keywords in target roles
    user_wants_senior = False
    if target_roles:
        senior_keywords = {"senior", "sr", "sr.", "staff", "principal", "director", "lead", "head", "vp", "architect"}
        for r in target_roles:
            if any(re.search(rf'\b{re.escape(k)}\b', r.lower()) for k in senior_keywords):
                user_wants_senior = True
                break

    exp = candidate_exp if candidate_exp is not None else (0.0 if experience_level in ["internship", "fresher"] else 3.0)
    tier = (experience_level or "").lower().strip()

    # 1. Internship Tier
    if tier == "internship":
        if is_senior:
            return False, f"Senior/Lead role title ('{clean_title}') exceeds internship profile"
        if jd_exp_min is not None and jd_exp_min > 1.0:
            return False, f"Job requires {jd_exp_min:.1f}+ years experience, exceeding internship profile"
        return True, "Eligible internship/entry role"

    # 2. Fresher / Entry-Level Tier (exp <= 1.0)
    if tier == "fresher" or exp <= 1.0:
        if not user_wants_senior and is_senior:
            return False, f"Senior/Lead role title ('{clean_title}') exceeds entry-level profile ({exp} yrs)"
        if exp == 0.0 and jd_exp_min is not None and jd_exp_min >= 2.0:
            return False, f"Job requires {jd_exp_min:.1f}+ years experience, which exceeds fresher profile ({exp} yrs)"
        if jd_exp_min is not None and jd_exp_min >= 3.0:
            return False, f"Job requires {jd_exp_min:.1f}+ years experience, which exceeds entry-level profile ({exp} yrs)"
        if exp <= 1.0:
            return True, "Eligible entry-level role"

    # 3. Junior (1.0 < exp <= 2.0)
    if exp <= 2.0 and not user_wants_senior:
        if is_senior:
            return False, f"Senior/Lead title ('{clean_title}') exceeds junior profile ({exp} yrs)"
        if jd_exp_min is not None and jd_exp_min >= 4.0:
            return False, f"Job requires {jd_exp_min:.1f}+ years experience, which exceeds junior profile ({exp} yrs)"
        return True, "Eligible junior role"

    # 4. Mid-Level (exp < 5.0)
    if exp < 5.0 and not user_wants_senior:
        if re.search(r'\b(principal|director|head\s+of|vp|vice\s+president)\b', clean_title, re.IGNORECASE):
            return False, f"Executive / Principal title ('{clean_title}') exceeds profile experience ({exp} yrs)"
        if jd_exp_min is not None and jd_exp_min >= 8.0:
            return False, f"Job requires {jd_exp_min:.1f}+ years experience, which exceeds mid-level profile ({exp} yrs)"
        return True, "Eligible mid-level role"

    return True, "Eligible"

SKILL_SYNONYMS = {
    # Databases
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "postgresdb": "postgresql",
    "mongo": "mongodb",
    "mongodb": "mongodb",
    "redis": "redis",
    "mysql": "mysql",
    "sqlite": "sqlite",
    "dynamodb": "dynamodb",
    "cassandra": "cassandra",
    
    # Cloud & DevOps
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "docker": "docker",
    "container": "docker",
    "containers": "docker",
    "containerization": "docker",
    "aws": "amazonwebservices",
    "amazonwebservices": "amazonwebservices",
    "gcp": "googlecloudplatform",
    "googlecloud": "googlecloudplatform",
    "googlecloudplatform": "googlecloudplatform",
    "azure": "microsoftazure",
    "microsoftazure": "microsoftazure",
    "ci/cd": "cicd",
    "cicd": "cicd",
    "githubactions": "githubactions",
    "terraform": "terraform",
    
    # Languages & Frameworks
    "py": "python",
    "python": "python",
    "python3": "python",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "golang": "go",
    "go": "go",
    "cpp": "c++",
    "c++": "c++",
    "csharp": "c#",
    "c#": "c#",
    "react": "reactjs",
    "reactjs": "reactjs",
    "node": "nodejs",
    "nodejs": "nodejs",
    "express": "expressjs",
    "expressjs": "expressjs",
    "vue": "vuejs",
    "vuejs": "vuejs",
    "nextjs": "nextjs",
    "fastapi": "fastapi",
    "flask": "flask",
    "django": "django",
    
    # Architecture & APIs
    "rest": "restfulapi",
    "restapi": "restfulapi",
    "restapis": "restfulapi",
    "restful": "restfulapi",
    "restfulapi": "restfulapi",
    "restfulapis": "restfulapi",
    "graphql": "graphql",
    "grpc": "grpc",
    "microservice": "microservices",
    "microservices": "microservices",
    "distributed": "distributedsystems",
    "distributedsystems": "distributedsystems",
    
    # AI & ML
    "ml": "machinelearning",
    "machinelearning": "machinelearning",
    "ai": "artificialintelligence",
    "artificialintelligence": "artificialintelligence",
    "dl": "deeplearning",
    "deeplearning": "deeplearning",
    "nlp": "naturallanguageprocessing",
    "naturallanguageprocessing": "naturallanguageprocessing",
    "cv": "computervision",
    "computervision": "computervision",
    "llm": "largelanguagemodels",
    "llms": "largelanguagemodels",
    "largelanguagemodel": "largelanguagemodels",
    "largelanguagemodels": "largelanguagemodels",
    "genai": "generativeai",
    "generativeai": "generativeai",
    "rag": "retrievalaugmentedgeneration",
    "retrievalaugmentedgeneration": "retrievalaugmentedgeneration",
    "tf": "tensorflow",
    "tensorflow": "tensorflow",
    "torch": "pytorch",
    "pytorch": "pytorch",
    "sklearn": "scikitlearn",
    "scikitlearn": "scikitlearn",
}

def normalize_skill(skill: str) -> str:
    """
    Normalizes a skill string for deterministic comparison.
    Converts to lowercase, removes common non-alphanumeric characters,
    and maps synonyms/aliases (e.g. k8s -> kubernetes, postgres -> postgresql).
    """
    if not skill:
        return ""
    s = skill.lower().strip()
    s = re.sub(r'[\s\-\/\.]', '', s)
    return SKILL_SYNONYMS.get(s, s)

def extract_skills_from_text(text: str, candidate_skills: list[str]) -> tuple[list[str], list[str]]:
    """
    Fast regex scanning of a raw JD text to detect which user candidate skills are present.
    Returns (matched_skills, missing_skills).
    """
    if not text or not candidate_skills:
        return [], list(candidate_skills or [])
    
    text_lower = text.lower()
    matched = []
    missing = []
    
    for skill in candidate_skills:
        if not skill or not skill.strip():
            continue
        s_clean = skill.strip()
        s_lower = s_clean.lower()
        
        # Build list of patterns: the skill itself plus any synonym variants
        variants = [s_lower]
        norm = normalize_skill(s_clean)
        # Find any alias keys that map to this normalized skill
        for alias, canonical in SKILL_SYNONYMS.items():
            if canonical == norm:
                variants.append(alias)
                
        # Check if any variant exists in text with word boundary
        found = False
        for var in set(variants):
            escaped = re.escape(var)
            if re.search(rf'(?<!\w){escaped}(?!\w)', text_lower):
                found = True
                break
                
        if found:
            matched.append(s_clean)
        else:
            missing.append(s_clean)
            
    return matched, missing

def extract_experience_years_from_text(text: str) -> Optional[float]:
    """
    Extracts the minimum years of experience required from raw JD text.
    Handles 'X+ years of experience', 'X-Y years', 'minimum X years', etc.
    Prioritizes overall / general experience requirements (e.g. '5+ years of software experience')
    over secondary skill-specific mentions (e.g. '1+ year in Python') so that senior/director roles
    are not falsely pegged to 1 year.
    For ranges (e.g. '0-3 years', '0–3 years', '2-5 years'), extracts the lower bound (e.g. 0.0 or 2.0).
    """
    if not text:
        return None
        
    general_patterns = [
        # Explicit ranges: '0-3 years', '0 to 2 years', '2–5 years of ... experience' -> captures lower bound (group 1)
        r'(?<![-–—\d])(?<!to\s)(\d+)\+?\s*(?:to|[-–—])\s*\d+\+?\s*years?(?:\s+of)?(?:\s+[\w\s,/-]{1,60}?)?\s*experience',
        # 'minimum of X years of ... experience' or 'at least X years'
        r'(?:minimum|at least)\s+(?:of\s+)?(\d+)\+?\s*years?(?:\s+of)?(?:\s+[\w\s,/-]{1,60}?)?\s*experience',
        # Standalone 'X+ years of ... experience' (not part of a preceding range)
        r'(?<![-–—\d])(?<!to\s)(\d+)\+?\s*years?(?:\s+of)?(?:\s+[\w\s,/-]{1,60}?)?\s*experience',
        # Standalone 'X years of experience'
        r'(?<![-–—\d])(?<!to\s)(\d+)\+?\s*years?\s+of\s+experience',
        # 'minimum X years'
        r'minimum\s+(?:of\s+)?(\d+)\+?\s*years?',
    ]
    
    general_years = []
    for pat in general_patterns:
        for match in re.finditer(pat, text, re.IGNORECASE):
            try:
                val = float(match.group(1))
                if 0.0 <= val <= 25.0: # Sensible human range, including 0.0 for freshers
                    general_years.append(val)
            except (ValueError, IndexError):
                continue
                
    if general_years:
        # If any requirement explicitly states 0 years (e.g. 0-3 years range), candidate with 0 exp is eligible
        if 0.0 in general_years:
            return 0.0
        return min(general_years)

    # Fallback to secondary skill-specific mentions
    skill_patterns = [
        r'(?<![-–—\d])(?<!to\s)(\d+)\+?\s*years?\s+(?:experience\s+)?in\s+',
        r'(?<![-–—\d])(?<!to\s)(\d+)\+?\s*years?',
    ]
    skill_years = []
    for pat in skill_patterns:
        for match in re.finditer(pat, text, re.IGNORECASE):
            try:
                val = float(match.group(1))
                if 0.0 <= val <= 25.0:
                    skill_years.append(val)
            except (ValueError, IndexError):
                continue

    if skill_years:
        if 0.0 in skill_years:
            return 0.0
        return max(skill_years)

    return None


def extract_jd_skill_tokens(text: str) -> List[str]:
    """
    Scans a raw JD text and returns a deduplicated list of canonical skill names it demands.
    Uses the SKILL_SYNONYMS vocabulary, multi-word phrases, and a broader set of common tech terms.

    Purpose: establish the JD's actual skill footprint so that the scoring denominator
    reflects what the job requires, not how large the user's skill list happens to be.
    Returns an empty list when no recognised skills are found (caller handles this case).
    """
    if not text:
        return []

    text_lower = text.lower()
    found: set = set()

    # Multi-word tech phrases that contain spaces, slashes, or dots
    _MULTI_WORD: dict = {
        "machine learning": "machinelearning",
        "deep learning": "deeplearning",
        "artificial intelligence": "artificialintelligence",
        "natural language processing": "naturallanguageprocessing",
        "computer vision": "computervision",
        "large language model": "largelanguagemodels",
        "large language models": "largelanguagemodels",
        "generative ai": "generativeai",
        "gen ai": "generativeai",
        "retrieval augmented generation": "retrievalaugmentedgeneration",
        "distributed systems": "distributedsystems",
        "data science": "datascience",
        "data engineering": "dataengineering",
        "rest api": "restfulapi",
        "rest apis": "restfulapi",
        "restful api": "restfulapi",
        "restful apis": "restfulapi",
        "github actions": "githubactions",
        "google cloud": "googlecloudplatform",
        "google cloud platform": "googlecloudplatform",
        "amazon web services": "amazonwebservices",
        "microsoft azure": "microsoftazure",
        "ci/cd": "cicd",
        "ci cd": "cicd",
        "react.js": "reactjs",
        "node.js": "nodejs",
        "vue.js": "vuejs",
        "next.js": "nextjs",
        "security": "security",
        "vulnerability management": "security",
        "cybersecurity": "security",
        "microservices": "microservices",
    }
    for phrase, canonical in _MULTI_WORD.items():
        escaped = re.escape(phrase)
        if re.search(rf'(?<!\w){escaped}(?!\w)', text_lower):
            found.add(canonical)

    # Scan all synonym aliases from the shared synonym map
    for alias, canonical in SKILL_SYNONYMS.items():
        escaped = re.escape(alias)
        if re.search(rf'(?<!\w){escaped}(?!\w)', text_lower):
            found.add(canonical)

    # Additional common tech terms not yet in SKILL_SYNONYMS
    _EXTRA: dict = {
        "java": "java", "scala": "scala", "ruby": "ruby",
        "swift": "swift", "kotlin": "kotlin", "rust": "rust",
        "spark": "spark", "hadoop": "hadoop", "kafka": "kafka",
        "elasticsearch": "elasticsearch", "solr": "solr",
        "jenkins": "jenkins", "ansible": "ansible",
        "linux": "linux", "unix": "unix", "bash": "bash",
        "pandas": "pandas", "numpy": "numpy", "scipy": "scipy",
        "huggingface": "huggingface", "transformers": "transformers",
        "langchain": "langchain", "openai": "openai",
        "celery": "celery", "rabbitmq": "rabbitmq",
        "nginx": "nginx", "apache": "apache",
        "spring": "spring", "hibernate": "hibernate",
        "git": "git",
        "snowflake": "snowflake", "bigquery": "bigquery",
        "redshift": "redshift", "databricks": "databricks",
        "airflow": "airflow", "dbt": "dbt",
        "prometheus": "prometheus", "grafana": "grafana",
        "sagemaker": "sagemaker",
        "jira": "jira", "confluence": "confluence",
        "xgboost": "xgboost", "lightgbm": "lightgbm",
        "bert": "bert", "gpt": "gpt",
    }
    for alias, canonical in _EXTRA.items():
        escaped = re.escape(alias)
        if re.search(rf'(?<!\w){escaped}(?!\w)', text_lower):
            found.add(canonical)

    return list(found)

CANONICAL_DISPLAY_NAMES: dict = {
    "artificialintelligence": "Artificial Intelligence",
    "machinelearning": "Machine Learning",
    "deeplearning": "Deep Learning",
    "naturallanguageprocessing": "Natural Language Processing",
    "computervision": "Computer Vision",
    "largelanguagemodels": "Large Language Models",
    "generativeai": "Generative AI",
    "retrievalaugmentedgeneration": "Retrieval Augmented Generation (RAG)",
    "distributedsystems": "Distributed Systems",
    "datascience": "Data Science",
    "dataengineering": "Data Engineering",
    "restfulapi": "REST APIs",
    "githubactions": "GitHub Actions",
    "googlecloudplatform": "Google Cloud (GCP)",
    "amazonwebservices": "AWS",
    "microsoftazure": "Azure",
    "cicd": "CI/CD",
    "reactjs": "React.js",
    "nodejs": "Node.js",
    "vuejs": "Vue.js",
    "nextjs": "Next.js",
    "scikitlearn": "Scikit-Learn",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "sqlite": "SQLite",
    "kubernetes": "Kubernetes",
    "docker": "Docker",
}

def format_skill_display(skill: str) -> str:
    """Returns a clean, human-readable display name for canonical tech/skill tokens."""
    if not skill:
        return ""
    norm = skill.lower().replace(" ", "").replace("-", "").replace(".", "")
    if norm in CANONICAL_DISPLAY_NAMES:
        return CANONICAL_DISPLAY_NAMES[norm]
    return skill.title() if len(skill) > 3 else skill.upper()

def normalize_role(role: str) -> str:
    if not role:
        return ""
    s = role.lower().strip()
    # Basic replacements
    s = re.sub(r'[\s\-\/\.]', '', s)
    return s

def calculate_overlap_score(target_list, user_list, normalize_fn) -> tuple[float, list, list]:
    """
    Calculates overlap percentage.
    Returns (score_out_of_100, matched_items, missing_items)
    """
    if not target_list:
        return 100.0, [], []
        
    normalized_user = {normalize_fn(u) for u in user_list}
    
    matched = []
    missing = []
    
    for t in target_list:
        norm_t = normalize_fn(t)
        if norm_t in normalized_user:
            matched.append(t)
        else:
            missing.append(t)
            
    score = (len(matched) / len(target_list)) * 100.0
    return score, matched, missing

def match_role_priority(job_title: Optional[str], target_roles: List[str]) -> Tuple[float, Optional[int]]:
    """
    Evaluates job title alignment against target roles.
    All configured target roles receive full weight (100.0) upon match without order-based penalty.
    Semantic keyword overlap receives standard partial credit (70.0).
    
    Returns:
        (role_score, matched_index)
        If target_roles is empty or job_title is missing: (100.0, None)
        If matched at index i: (100.0, i)
        If semantic overlap at index i: (70.0, i)
        If no match found: (0.0, None)
    """
    if not job_title or not target_roles:
        return 100.0, None
        
    title_lower = job_title.lower().strip()
    norm_job = normalize_role(job_title)
    
    matched_index = None
    for i, target in enumerate(target_roles):
        if not target or not target.strip():
            continue
            
        t_clean = target.strip()
        t_lower = t_clean.lower()
        norm_target = normalize_role(t_clean)
        
        # 1. Exact normalized match
        if norm_target == norm_job:
            matched_index = i
            break
            
        # 2. Substring normalized match
        if norm_target in norm_job or norm_job in norm_target:
            matched_index = i
            break
            
        # 3. Word boundary and semantic role synonym cluster matching
        SEMANTIC_CLUSTERS = [
            (
                ["ai", "machine learning", "ml", "ai engineer", "ai developer", "artificial intelligence", "genai", "generative ai", "llm", "deep learning", "nlp", "computer vision"],
                r'\b(machine\s+learning|ml\b|ai\s+engineer|ai\s+developer|artificial\s+intelligence|deep\s+learning|generative\s+ai|genai|llm|llms|nlp|computer\s+vision|applied\s+ai)\b'
            ),
            (
                ["software engineer", "swe", "sde", "software developer", "full stack", "fullstack", "full stack engineer", "full stack developer", "application engineer"],
                r'\b(software\s+(?:engineer|developer|development\s+engineer)|swe\b|sde\b|full\s*stack(?:\s+(?:developer|engineer))?|application\s+engineer)\b'
            ),
            (
                ["backend", "backend developer", "backend engineer", "back-end", "systems engineer", "api engineer", "python developer", "python engineer"],
                r'\b(backend|back-end|systems\s+engineer|api\s+(?:engineer|developer)|server\s+engineer|python\s+(?:engineer|developer)|cloud\s+(?:backend|engineer))\b'
            ),
            (
                ["python", "python developer"],
                r'\bpython\b'
            ),
            (
                ["data scientist", "data science", "applied scientist", "decision scientist", "research scientist", "statistician"],
                r'\b(data\s+scientist|data\s+science|applied\s+scientist|decision\s+scientist|research\s+scientist|statistician)\b'
            ),
            (
                ["data analyst", "business analyst", "data analytics", "bi developer", "bi analyst", "business intelligence", "analytics engineer", "reporting analyst", "product analyst"],
                r'\b(data\s+analyst|business\s+analyst|data\s+analytics|bi\s+developer|bi\s+analyst|business\s+intelligence|analytics\s+engineer|reporting\s+analyst|product\s+analyst)\b'
            ),
            (
                ["data engineer", "data engineering", "big data", "etl developer", "data platform", "database engineer", "sql developer"],
                r'\b(data\s+engineer|data\s+engineering|big\s+data|etl\s+developer|data\s+platform|database\s+engineer|sql\s+developer)\b'
            ),
            (
                ["devops", "cloud engineer", "cloud architect", "sre", "site reliability engineer", "platform engineer", "infrastructure engineer", "sysadmin", "systems administrator"],
                r'\b(devops|cloud\s+engineer|cloud\s+architect|sre\b|site\s+reliability|platform\s+engineer|infrastructure\s+engineer|sysadmin|systems\s+admin(?:istrator)?)\b'
            ),
            (
                ["frontend", "front-end", "frontend developer", "frontend engineer", "react developer", "ui engineer", "web developer"],
                r'\b(frontend|front-end|ui\s+engineer|react\s+developer|web\s+developer)\b'
            ),
            (
                ["mobile developer", "mobile engineer", "android developer", "android engineer", "ios developer", "ios engineer", "flutter developer", "react native developer"],
                r'\b(mobile\s+(?:developer|engineer)|android\s+(?:developer|engineer)|ios\s+(?:developer|engineer)|flutter(?:\s+developer)?|react\s+native(?:\s+developer)?)\b'
            ),
            (
                ["qa engineer", "qa analyst", "sdet", "test engineer", "automation engineer", "software test engineer", "quality assurance"],
                r'\b(qa\s+engineer|qa\s+analyst|sdet\b|test\s+engineer|automation\s+engineer|software\s+test|quality\s+assurance)\b'
            ),
            (
                ["cybersecurity", "security engineer", "information security", "appsec", "infosec", "soc analyst", "security analyst"],
                r'\b(cybersecurity|security\s+engineer|information\s+security|appsec\b|infosec\b|soc\s+analyst|security\s+analyst)\b'
            ),
            (
                ["product manager", "technical product manager", "associate product manager", "apm", "solutions engineer", "solutions architect", "technical support engineer"],
                r'\b(product\s+manager|technical\s+product\s+manager|associate\s+product\s+manager|apm\b|solutions\s+engineer|solutions\s+architect|technical\s+support\s+engineer)\b'
            ),
            (
                ["intern", "internship", "trainee", "apprentice", "co-op"],
                r'\b(intern|internship|interns|co-op|apprentice|trainee|early\s+career|graduate\s+engineer\s+trainee|get\b)\b'
            )
        ]

        cluster_matched = False
        for triggers, pattern in SEMANTIC_CLUSTERS:
            if any(trig in t_lower for trig in triggers):
                if re.search(pattern, title_lower):
                    if ("intern" in t_lower) and re.search(r'\b(international|internal)\b', title_lower) and not re.search(r'\b(intern|internship)\b', title_lower):
                        continue
                    matched_index = i
                    cluster_matched = True
                    break
        if cluster_matched:
            break

        # 4. Direct word boundary match
        escaped = re.escape(t_lower)
        if re.search(rf'\b{escaped}\b', title_lower):
            matched_index = i
            break
                
    if matched_index is None:
        # ── SEMANTIC FALLBACK ─────────────────────────────────────────────────────
        # Award partial credit when the title shares meaningful keywords with a
        # target role but was not caught by the explicit regex patterns above.
        # Examples that benefit:
        #   "Software Development Engineer" ↔ "Software Engineer"  (2-word overlap)
        #   "Principal ML Engineer"         ↔ "Machine Learning Engineer" (role-type overlap)
        #   "Applied Scientist"             ↔ "Data Scientist"  (role-type overlap)
        #   "Deep Learning Researcher"      ↔ "Machine Learning Engineer" (role-type overlap)
        # Partial credit is capped at 70 % of the normal priority-weighted score.
        _SPECIFIC_ROLE_WORDS = frozenset({
            "scientist", "researcher", "analyst", "architect",
            "learning",   # "deep learning" / "machine learning" title variants
        })
        _GENERIC_ROLE_WORDS = frozenset({
            "engineer", "developer", "specialist", "consultant",
        })
        _ALL_ROLE_WORDS = _SPECIFIC_ROLE_WORDS | _GENERIC_ROLE_WORDS
        _STOP = frozenset({"and", "or", "the", "an", "of", "in", "for", "with", "to", "at", "by"})
        title_words = set(re.findall(r'\b[a-z][a-z]+\b', title_lower)) - _STOP

        for i, target in enumerate(target_roles):
            if not target or not target.strip():
                continue
            t_words = set(re.findall(r'\b[a-z][a-z]+\b', target.lower().strip())) - _STOP
            overlap = title_words & t_words
            if not overlap:
                continue
            # Require ≥2 shared words, OR 1 shared word that is a SPECIFIC role-type keyword.
            # Generic words like 'engineer' alone are too broad and match across unrelated roles.
            if len(overlap) >= 2 or bool(overlap & _SPECIFIC_ROLE_WORDS):
                return 70.0, i

        return 0.0, None

    # Full weight (100.0) for any configured target role match (equal priority)
    return 100.0, matched_index

def evaluate_location_fit(
    job_location: Optional[str],
    job_remote_status: Optional[str],
    job_title: Optional[str],
    user_locations: List[str],
    user_remote_pref: Optional[str]
) -> Tuple[float, str]:
    """
    Country-agnostic evaluation of how well a job matches user location preferences.
    
    Ranking & Weight Gradient:
    - 100.0%: Direct city match or targeted country match; Worldwide/Global remote; or Remote in targeted country.
    - 85.0%:  Same-country match when user targeted a specific city (e.g. Munich when user prefers Berlin).
    - 25.0%:  Remote opportunity located in a specific foreign jurisdiction outside user targets.
    - 60.0%:  Neutral treatment for unresolved / ambiguous / missing locations.
    - 0.0%:   Confirmed onsite mismatch (onsite job explicitly located in a foreign country outside user targets)
              or remote job with strict foreign restriction when user did not target that country.
    """
    # If user has set no location preferences at all, full fit
    if not user_locations and not user_remote_pref:
        return 100.0, "No location restrictions"
        
    loc_str = (job_location or "").lower().strip()
    title_str = (job_title or "").lower().strip()
    remote_status = (job_remote_status or "").lower().strip()
    
    # Check if this job is remote
    is_remote_job = (
        remote_status == "remote"
        or any(alias in loc_str for alias in REMOTE_ALIASES)
        or any(alias in title_str for alias in REMOTE_ALIASES)
    )
    
    # Check if user accepts remote
    user_wants_remote = (
        user_remote_pref in ["remote", "any", "hybrid", ""]
        or any("remote" in l.lower() for l in user_locations)
    )

    # Check if user explicitly included worldwide / global / anywhere in preferences
    user_wants_worldwide = any(
        term in l.lower() for l in user_locations
        for term in ["worldwide", "global", "anywhere", "work from anywhere", "all locations"]
    )
    
    # Resolve user's target countries and cities
    user_targets = []
    user_target_countries = set()
    user_target_cities = set()
    user_has_country_level_target = set() # countries where user explicitly targeted the entire country
    
    for l in user_locations:
        l_clean = l.strip().lower()
        if not l_clean or l_clean == "remote":
            continue
        c, city = resolve_country_from_target(l_clean)
        user_targets.append((l_clean, c, city))
        if c:
            user_target_countries.add(c)
            if city is None:
                user_has_country_level_target.add(c)
        if city:
            user_target_cities.add(city)
            
    job_country = resolve_job_location_country(loc_str)

    # ── Remote Job Scoring ──
    if is_remote_job and user_wants_remote:
        # 1. If remote job explicitly mentions any targeted country (e.g. Remote - India, or Bangalore, India; Remote, Poland)
        matched_target_country = None
        for c in user_target_countries:
            aliases = COUNTRY_ALIASES.get(c, [c])
            if any(re.search(rf'\b{re.escape(a)}\b', loc_str) or re.search(rf'\b{re.escape(a)}\b', title_str) for a in aliases):
                matched_target_country = c
                break

        if matched_target_country:
            return 100.0, f"Remote job aligns with targeted country ({matched_target_country})"

        if job_country and job_country in user_target_countries:
            return 100.0, f"Remote job aligns with targeted country ({job_country})"

        # 2. Check if remote has strict foreign country restrictions (e.g. 'US Only', 'Remote - US Only')
        has_strict_restriction = any(
            term in loc_str for term in [
                "us only", "usa only", "remote - us only", "remote us only", "americas only",
                "uk only", "canada only", "germany only", "emea only", "europe only", "eu only"
            ]
        )
        if has_strict_restriction and user_target_countries:
            if job_country and job_country not in user_target_countries:
                return 0.0, f"Remote job restricted to {job_country} (outside targeted preferences)"
                
        # 3. Foreign remote restriction: when user targets specific countries, remote jobs legally restricted
        # to a different country (e.g. Remote Spain, Remote Poland for India candidate) are disqualified.
        if job_country and user_target_countries and job_country not in user_target_countries:
            return 0.0, f"Remote job in foreign country ({job_country}) outside targeted country preferences"

        # 4. Worldwide / Global Remote
        is_worldwide = any(term in loc_str or term in title_str for term in ["worldwide", "global", "anywhere", "work from anywhere", "home based - worldwide"])
        if is_worldwide:
            if user_wants_worldwide or not user_target_countries:
                return 100.0, "Worldwide remote aligns with explicit global preference"
            # Candidate is eligible for worldwide remote, but domestic in-country positions are given top priority (75.0 vs 100.0).
            return 75.0, "Worldwide remote role (secondary to domestic in-country positions)"

        # 5. Generic remote (e.g. 'Remote' with no country specified)
        if not loc_str or "remote" in loc_str:
            if user_wants_worldwide or not user_target_countries:
                return 100.0, "Remote job aligns with user remote preference"
            return 70.0, "Generic remote role without verified domestic country alignment"
            
        return 75.0, "Remote job aligns with user remote preference"

    # If location is missing or generic placeholder, apply neutral treatment
    if not loc_str or loc_str in ["n/a", "na", "null", "none", "not specified", "unspecified", "multiple locations", "various"]:
        return 60.0, "Unresolved location (neutral treatment)"
    
    # ── Physical Location Matching ──
    # 1. Direct city or substring match
    for l_clean, c, city in user_targets:
        # Check direct substring
        if l_clean in loc_str or loc_str in l_clean:
            return 100.0, f"Direct location match with '{l_clean}'"
        # Check city synonyms bidirectionally
        target_canonical = CITY_SYNONYMS.get(city or l_clean, city or l_clean)
        synonyms_of_target = {k for k, v in CITY_SYNONYMS.items() if v == target_canonical} | {target_canonical}
        if any(re.search(rf'\b{re.escape(s)}\b', loc_str) for s in synonyms_of_target if len(s) > 2):
            return 100.0, f"City match with '{l_clean}'"

    # 2. Country-level matching
    if job_country and job_country in user_target_countries:
        # If user explicitly targeted the entire country (e.g. "Germany", "India", "United Kingdom", "United States")
        if job_country in user_has_country_level_target:
            return 100.0, f"Country match with '{job_country}'"
        # If user only specified a specific city (e.g. "Berlin", "Hyderabad"), but job is in the same country
        return 85.0, f"Country match with '{job_country}' (secondary to preferred city)"

    # 3. Foreign country onsite mismatch
    if job_country and user_target_countries and job_country not in user_target_countries:
        return 0.0, f"Location mismatch: Job located in {job_country} ('{job_location}')"
        
    # 4. Ambiguous / unconfirmed location fallback
    return 60.0, f"Unresolved location '{job_location}' (neutral treatment)"

