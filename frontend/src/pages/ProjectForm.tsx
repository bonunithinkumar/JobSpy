import { useEffect, useState } from 'react';
import { useNavigate, useParams, Link } from 'react-router-dom';
import { api } from '../api/client';
import { 
  ArrowLeft, 
  Save, 
  Loader2, 
  Star, 
  CheckCircle2, 
  AlertCircle, 
  Eye, 
  EyeOff, 
  Plus, 
  X, 
  Sparkles, 
  Layers, 
  Code2, 
  Terminal, 
  Globe, 
  GitBranch, 
  Database, 
  TrendingUp,
  Cpu,
  FolderGit2,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { Button } from '../components/ui/Button';

const POPULAR_TECH_SUGGESTIONS = [
  'Python', 'PyTorch', 'TensorFlow', 'Scikit-learn', 'FastAPI', 'React', 
  'TypeScript', 'Docker', 'PostgreSQL', 'AWS', 'Pandas', 'NumPy', 
  'XGBoost', 'FAISS', 'RAG', 'Streamlit', 'Redis', 'Kubernetes'
];

const POPULAR_ROLE_SUGGESTIONS = [
  'Data Scientist', 'Machine Learning Engineer', 'AI Engineer', 
  'Backend Developer', 'Full Stack Developer', 'Python Developer', 
  'Data Engineer', 'Software Engineer'
];

const POPULAR_DOMAINS = [
  'FinTech', 'NLP / RAG', 'Computer Vision', 'Healthcare', 
  'E-Commerce', 'Telecommunications', 'Data Platform', 'DevOps & Cloud'
];

export default function ProjectForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const isEditing = Boolean(id);

  const [loading, setLoading] = useState(isEditing);
  const [saving, setSaving] = useState(false);
  const [showLivePreview, setShowLivePreview] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Form State
  const [name, setName] = useState('');
  const [problemStatement, setProblemStatement] = useState('');
  const [solution, setSolution] = useState('');
  const [procedure, setProcedure] = useState('');
  const [results, setResults] = useState('');
  const [domain, setDomain] = useState('');
  const [role, setRole] = useState('');
  const [isFlagship, setIsFlagship] = useState(false);
  const [dataset, setDataset] = useState('');
  const [architecture, setArchitecture] = useState('');
  const [deployment, setDeployment] = useState('');
  const [githubUrl, setGithubUrl] = useState('');
  const [liveUrl, setLiveUrl] = useState('');

  // Chip tags state
  const [techStack, setTechStack] = useState<string[]>([]);
  const [techInput, setTechInput] = useState('');

  const [suitedRoles, setSuitedRoles] = useState<string[]>([]);
  const [suitedRoleInput, setSuitedRoleInput] = useState('');

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  useEffect(() => {
    if (isEditing) {
      api.get(`/projects/${id}`)
        .then((data) => {
          setName(data.name || '');
          setProblemStatement(data.problem_statement || '');
          setSolution(data.solution || '');
          setProcedure(data.procedure || '');
          setResults(data.results || '');
          setDomain(data.domain || '');
          setRole(data.role || '');
          setIsFlagship(Boolean(data.is_flagship));
          setDataset(data.dataset || '');
          setArchitecture(data.architecture || '');
          setDeployment(data.deployment || '');

          // Tech stack tags
          if (Array.isArray(data.tech_stack)) {
            setTechStack(data.tech_stack);
          } else if (typeof data.tech_stack === 'string') {
            setTechStack(data.tech_stack.split(',').map((s: string) => s.trim()).filter(Boolean));
          }

          // Suited roles
          if (Array.isArray(data.suited_roles)) {
            setSuitedRoles(data.suited_roles);
          }

          // Extract URLs from links if present
          if (Array.isArray(data.links)) {
            const gh = data.links.find((l: string) => l.toLowerCase().includes('github'));
            const live = data.links.find((l: string) => !l.toLowerCase().includes('github'));
            if (gh) setGithubUrl(gh);
            if (live) setLiveUrl(live);
          }

          setLoading(false);
        })
        .catch((err) => {
          alert(`Failed to load project: ${err}`);
          navigate('/projects');
        });
    }
  }, [id, isEditing, navigate]);

  // Handlers for Tech Stack
  const addTechTag = (tag: string) => {
    const trimmed = tag.trim();
    if (!trimmed) return;
    if (!techStack.some((t) => t.toLowerCase() === trimmed.toLowerCase())) {
      setTechStack([...techStack, trimmed]);
    }
    setTechInput('');
  };

  const removeTechTag = (tagToRemove: string) => {
    setTechStack(techStack.filter((t) => t !== tagToRemove));
  };

  const handleTechKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addTechTag(techInput);
    } else if (e.key === 'Backspace' && !techInput && techStack.length > 0) {
      setTechStack(techStack.slice(0, -1));
    }
  };

  // Handlers for Suited Roles
  const addSuitedRoleTag = (r: string) => {
    const trimmed = r.trim();
    if (!trimmed) return;
    if (!suitedRoles.some((item) => item.toLowerCase() === trimmed.toLowerCase())) {
      setSuitedRoles([...suitedRoles, trimmed]);
    }
    setSuitedRoleInput('');
  };

  const removeSuitedRoleTag = (rToRemove: string) => {
    setSuitedRoles(suitedRoles.filter((r) => r !== rToRemove));
  };

  const handleSuitedRoleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addSuitedRoleTag(suitedRoleInput);
    } else if (e.key === 'Backspace' && !suitedRoleInput && suitedRoles.length > 0) {
      setSuitedRoles(suitedRoles.slice(0, -1));
    }
  };

  // Save handler
  const handleSave = async () => {
    setErrorMessage(null);

    // Validation
    if (!name.trim()) {
      setErrorMessage('Please provide a Project Name.');
      return;
    }
    if (!problemStatement.trim()) {
      setErrorMessage('Please provide a Problem Statement.');
      return;
    }
    if (!solution.trim()) {
      setErrorMessage('Please provide a Solution description.');
      return;
    }
    if (!procedure.trim()) {
      setErrorMessage('Please provide the Procedure / Methodology used.');
      return;
    }
    if (!results.trim()) {
      setErrorMessage('Please describe the Results or Outcomes achieved.');
      return;
    }

    setSaving(true);

    const linksList: string[] = [];
    if (githubUrl.trim()) linksList.push(githubUrl.trim());
    if (liveUrl.trim()) linksList.push(liveUrl.trim());

    const payload = {
      name: name.trim(),
      problem_statement: problemStatement.trim(),
      solution: solution.trim(),
      procedure: procedure.trim(),
      results: results.trim(),
      domain: domain.trim() || undefined,
      role: role.trim() || undefined,
      tech_stack: techStack.length > 0 ? techStack : ['General'],
      skills: techStack,
      suited_roles: suitedRoles,
      is_flagship: isFlagship,
      dataset: dataset.trim() || undefined,
      architecture: architecture.trim() || undefined,
      deployment: deployment.trim() || undefined,
      links: linksList.length > 0 ? linksList : undefined
    };

    try {
      if (isEditing) {
        await api.put(`/projects/${id}`, payload);
        showToast('Project updated successfully!');
      } else {
        await api.post('/projects', payload);
        showToast('Project created successfully!');
      }
      setTimeout(() => {
        navigate('/projects');
      }, 700);
    } catch (e: any) {
      setErrorMessage(`Error saving project: ${e?.message || e}`);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="py-20 text-center space-y-4">
        <Loader2 className="w-8 h-8 animate-spin mx-auto text-accent" />
        <p className="text-sm text-text-muted font-medium">Loading project details...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-24">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-[#1F5C4C] text-white px-5 py-3 rounded-xl shadow-xl flex items-center space-x-3 text-sm font-medium animate-in fade-in slide-in-from-bottom-4 duration-200">
          <CheckCircle2 className="w-5 h-5 text-emerald-300" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Top Breadcrumb & Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-border/60">
        <div className="flex items-center space-x-3">
          <Link to="/projects" className="no-underline">
            <button 
              type="button"
              className="p-2 rounded-xl border border-border bg-surface text-text hover:bg-surface-alt transition-colors duration-200"
              title="Back to Projects"
            >
              <ArrowLeft className="w-4 h-4" />
            </button>
          </Link>
          <div>
            <div className="flex items-center space-x-2 text-xs text-text-muted">
              <Link to="/projects" className="hover:text-accent transition-colors">
                Projects
              </Link>
              <span>/</span>
              <span className="text-text font-medium">
                {isEditing ? (name || 'Edit Project') : 'New Project'}
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-text font-heading mt-0.5">
              {isEditing ? 'Edit Authoritative Project' : 'Create Master Project'}
            </h1>
          </div>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          <button
            type="button"
            onClick={() => setShowLivePreview(!showLivePreview)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border flex items-center space-x-2 transition-all duration-200 ${
              showLivePreview 
                ? 'bg-accent/10 border-accent/40 text-accent shadow-2xs' 
                : 'bg-surface border-border text-text-muted hover:text-text hover:bg-surface-alt'
            }`}
          >
            {showLivePreview ? <EyeOff className="w-4 h-4 mr-1" /> : <Eye className="w-4 h-4 mr-1" />}
            <span>{showLivePreview ? 'Hide Preview' : 'Live Card Preview'}</span>
          </button>

          <Button 
            onClick={handleSave} 
            disabled={saving} 
            className="rounded-xl bg-[#1F5C4C] hover:bg-[#18493c] text-white px-5 py-2 text-xs font-semibold shadow-xs hover:shadow-md transition-all duration-200 flex items-center"
          >
            {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
            {saving ? 'Saving...' : isEditing ? 'Save Changes' : 'Create Project'}
          </Button>
        </div>
      </div>

      {/* Error Banner */}
      {errorMessage && (
        <div className="p-4 rounded-xl bg-danger/10 border border-danger/20 text-danger text-xs font-medium flex items-center space-x-3 animate-in fade-in duration-200">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Main Grid: Form + Optional Live Preview */}
      <div className={`grid gap-6 ${showLivePreview ? 'lg:grid-cols-12' : 'grid-cols-1'}`}>
        
        {/* Form Container */}
        <div className={`space-y-6 ${showLivePreview ? 'lg:col-span-7' : 'col-span-1'}`}>
          
          {/* Card 1: Core Details & Flagship Status */}
          <div className="bg-surface rounded-2xl border border-border/80 shadow-2xs p-6 space-y-5">
            <div className="flex items-center space-x-2.5 pb-3 border-b border-border/50 text-text font-bold text-sm font-heading">
              <FolderGit2 className="w-4 h-4 text-accent" />
              <span>Project Identity & Hierarchy</span>
            </div>

            {/* Project Name */}
            <div className="space-y-1.5">
              <label className="block text-xs font-bold uppercase tracking-wider text-text">
                Project Name <span className="text-danger">*</span>
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. CredSense: Interpretable Credit Risk System"
                className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-4 py-2.5 text-sm font-semibold text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
              />
            </div>

            {/* Flagship Toggle Box */}
            <div 
              onClick={() => setIsFlagship(!isFlagship)}
              className={`p-4 rounded-xl border transition-all duration-200 cursor-pointer flex items-center justify-between ${
                isFlagship 
                  ? 'bg-amber-500/8 border-amber-500/40 shadow-2xs' 
                  : 'bg-[#FAF8F4]/60 border-border hover:border-border'
              }`}
            >
              <div className="flex items-center space-x-3">
                <div className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${
                  isFlagship ? 'bg-amber-500/20 text-amber-600' : 'bg-surface border border-border text-text-muted'
                }`}>
                  <Star className={`w-4.5 h-4.5 ${isFlagship ? 'fill-amber-500 text-amber-600' : ''}`} />
                </div>
                <div>
                  <div className="text-xs font-bold text-text flex items-center space-x-2">
                    <span>Flagship Priority Project</span>
                    {isFlagship && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/20 text-amber-800">
                        Active
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-text-muted mt-0.5 leading-relaxed">
                    Flagship projects receive higher deterministic score weighting and priority resume placement.
                  </p>
                </div>
              </div>

              {/* Toggle Switch */}
              <div className={`w-11 h-6 rounded-full transition-colors duration-200 p-0.5 shrink-0 ${
                isFlagship ? 'bg-amber-500' : 'bg-border'
              }`}>
                <div className={`w-5 h-5 rounded-full bg-white shadow-sm transition-transform duration-200 ${
                  isFlagship ? 'translate-x-5' : 'translate-x-0'
                }`} />
              </div>
            </div>

            {/* Domain & Contributed Role */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="block text-xs font-bold uppercase tracking-wider text-text">
                  Specialized Domain
                </label>
                <input
                  type="text"
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  placeholder="e.g. FinTech, NLP / RAG, Healthcare"
                  className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
                />
                {/* Domain Quick Suggestions */}
                <div className="flex flex-wrap gap-1 pt-1">
                  {POPULAR_DOMAINS.slice(0, 4).map((d) => (
                    <button
                      key={d}
                      type="button"
                      onClick={() => setDomain(d)}
                      className="text-[10px] px-2 py-0.5 rounded-md bg-surface-alt/70 text-text-muted hover:text-text hover:bg-surface-alt transition-colors"
                    >
                      +{d}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-bold uppercase tracking-wider text-text">
                  Your Role / Contribution
                </label>
                <input
                  type="text"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  placeholder="e.g. Lead ML Engineer, Data Scientist"
                  className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
                />
              </div>
            </div>
          </div>

          {/* Card 2: The Core Pitch (Problem, Solution, Procedure, Results) */}
          <div className="bg-surface rounded-2xl border border-border/80 shadow-2xs p-6 space-y-5">
            <div className="flex items-center space-x-2.5 pb-3 border-b border-border/50 text-text font-bold text-sm font-heading">
              <Sparkles className="w-4 h-4 text-accent" />
              <span>The Factual Narrative (ATS Resume Bullets Foundation)</span>
            </div>

            {/* Problem Statement */}
            <div className="space-y-1.5">
              <label className="block text-xs font-bold uppercase tracking-wider text-text">
                Problem Statement <span className="text-danger">*</span>
              </label>
              <textarea
                rows={2}
                value={problemStatement}
                onChange={(e) => setProblemStatement(e.target.value)}
                placeholder="What bottleneck, business inefficiency, or technical limitation did this solve?"
                className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2.5 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150 resize-y"
              />
            </div>

            {/* Solution */}
            <div className="space-y-1.5">
              <label className="block text-xs font-bold uppercase tracking-wider text-text">
                Solution Implemented <span className="text-danger">*</span>
              </label>
              <textarea
                rows={2}
                value={solution}
                onChange={(e) => setSolution(e.target.value)}
                placeholder="What architecture, pipeline, or system did you engineer to solve the problem?"
                className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2.5 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150 resize-y"
              />
            </div>

            {/* Procedure */}
            <div className="space-y-1.5">
              <label className="block text-xs font-bold uppercase tracking-wider text-text">
                Procedure / Methodology <span className="text-danger">*</span>
              </label>
              <textarea
                rows={2}
                value={procedure}
                onChange={(e) => setProcedure(e.target.value)}
                placeholder="Step-by-step technical approach: Data Collection → Feature Engineering → Model Training → Cross Validation → Deployment"
                className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2.5 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150 resize-y"
              />
            </div>

            {/* Results */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="block text-xs font-bold uppercase tracking-wider text-text">
                  Measurable Results & Impact <span className="text-danger">*</span>
                </label>
                <span className="text-[11px] text-emerald-700 font-semibold flex items-center">
                  <TrendingUp className="w-3 h-3 mr-1" /> Highly recommended for ATS
                </span>
              </div>
              <textarea
                rows={2}
                value={results}
                onChange={(e) => setResults(e.target.value)}
                placeholder="Quantified metrics: e.g. 'Achieved 84% CV accuracy, reduced latency by 45%, handled 10k daily requests'"
                className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2.5 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150 resize-y"
              />
            </div>
          </div>

          {/* Card 3: Interactive Tech Stack & Skills Tag Manager */}
          <div className="bg-surface rounded-2xl border border-border/80 shadow-2xs p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <div className="flex items-center space-x-2.5 text-text font-bold text-sm font-heading">
                <Code2 className="w-4 h-4 text-accent" />
                <span>Technologies & Frameworks ({techStack.length})</span>
              </div>
              <span className="text-[11px] text-text-muted">Press Enter or comma to add</span>
            </div>

            {/* Tag Input Box */}
            <div className="bg-[#FAF8F4]/70 border border-border rounded-xl p-2.5 focus-within:ring-2 focus-within:ring-accent/20 focus-within:border-accent transition-all duration-150">
              <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                {techStack.map((tech) => (
                  <span
                    key={tech}
                    className="inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-semibold bg-surface border border-border/80 text-text shadow-2xs group"
                  >
                    <span>{tech}</span>
                    <button
                      type="button"
                      onClick={() => removeTechTag(tech)}
                      className="ml-1.5 text-text-muted hover:text-danger p-0.5 rounded-full hover:bg-danger/10 transition-colors"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))}
              </div>

              <div className="flex items-center">
                <input
                  type="text"
                  value={techInput}
                  onChange={(e) => setTechInput(e.target.value)}
                  onKeyDown={handleTechKeyDown}
                  placeholder={techStack.length === 0 ? "Type tech name (e.g. Python, Docker, PyTorch) and press Enter..." : "Add another technology..."}
                  className="w-full bg-transparent border-0 py-1 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none"
                />
                {techInput && (
                  <button
                    type="button"
                    onClick={() => addTechTag(techInput)}
                    className="px-2.5 py-1 rounded-lg bg-accent text-white text-xs font-semibold shrink-0"
                  >
                    Add
                  </button>
                )}
              </div>
            </div>

            {/* Suggestions Chips */}
            <div className="space-y-1.5 pt-1">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted/80 block">
                Quick Add Suggestions:
              </span>
              <div className="flex flex-wrap gap-1.5">
                {POPULAR_TECH_SUGGESTIONS.map((sug) => {
                  const isAdded = techStack.some((t) => t.toLowerCase() === sug.toLowerCase());
                  if (isAdded) return null;
                  return (
                    <button
                      key={sug}
                      type="button"
                      onClick={() => addTechTag(sug)}
                      className="text-[11px] px-2.5 py-1 rounded-lg bg-[#FAF8F4] border border-border/70 text-text-muted hover:text-accent hover:border-accent/40 hover:bg-accent/5 transition-all duration-150 flex items-center space-x-1"
                    >
                      <Plus className="w-2.5 h-2.5" />
                      <span>{sug}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Card 4: Suited Roles for Deterministic Matching */}
          <div className="bg-surface rounded-2xl border border-border/80 shadow-2xs p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <div className="flex items-center space-x-2.5 text-text font-bold text-sm font-heading">
                <Layers className="w-4 h-4 text-accent" />
                <span>Suited Job Roles ({suitedRoles.length})</span>
              </div>
              <span className="text-[11px] text-text-muted">Used for automatic resume matching</span>
            </div>

            {/* Suited Roles Tag Input */}
            <div className="bg-[#FAF8F4]/70 border border-border rounded-xl p-2.5 focus-within:ring-2 focus-within:ring-accent/20 focus-within:border-accent transition-all duration-150">
              <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                {suitedRoles.map((r) => (
                  <span
                    key={r}
                    className="inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-semibold bg-accent/10 border border-accent/20 text-accent shadow-2xs"
                  >
                    <span>{r}</span>
                    <button
                      type="button"
                      onClick={() => removeSuitedRoleTag(r)}
                      className="ml-1.5 text-accent/70 hover:text-danger p-0.5 rounded-full hover:bg-danger/10 transition-colors"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))}
              </div>

              <div className="flex items-center">
                <input
                  type="text"
                  value={suitedRoleInput}
                  onChange={(e) => setSuitedRoleInput(e.target.value)}
                  onKeyDown={handleSuitedRoleKeyDown}
                  placeholder={suitedRoles.length === 0 ? "Type job title (e.g. Machine Learning Engineer) and press Enter..." : "Add another suited role..."}
                  className="w-full bg-transparent border-0 py-1 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none"
                />
                {suitedRoleInput && (
                  <button
                    type="button"
                    onClick={() => addSuitedRoleTag(suitedRoleInput)}
                    className="px-2.5 py-1 rounded-lg bg-accent text-white text-xs font-semibold shrink-0"
                  >
                    Add
                  </button>
                )}
              </div>
            </div>

            {/* Suggestions Chips */}
            <div className="space-y-1.5 pt-1">
              <div className="flex flex-wrap gap-1.5">
                {POPULAR_ROLE_SUGGESTIONS.map((roleSug) => {
                  const isAdded = suitedRoles.some((r) => r.toLowerCase() === roleSug.toLowerCase());
                  if (isAdded) return null;
                  return (
                    <button
                      key={roleSug}
                      type="button"
                      onClick={() => addSuitedRoleTag(roleSug)}
                      className="text-[11px] px-2.5 py-1 rounded-lg bg-[#FAF8F4] border border-border/70 text-text-muted hover:text-accent hover:border-accent/40 hover:bg-accent/5 transition-all duration-150 flex items-center space-x-1"
                    >
                      <Plus className="w-2.5 h-2.5" />
                      <span>{roleSug}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Card 5: Optional Deep Dive (Collapsible) */}
          <div className="bg-surface rounded-2xl border border-border/80 shadow-2xs overflow-hidden">
            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="w-full p-5 flex items-center justify-between text-left hover:bg-surface-alt/40 transition-colors"
            >
              <div className="flex items-center space-x-2.5 text-text font-bold text-sm font-heading">
                <Terminal className="w-4 h-4 text-accent" />
                <span>Technical Specifications & Project Links (Optional)</span>
              </div>
              <div className="flex items-center space-x-2 text-xs text-text-muted">
                <span>{showAdvanced ? 'Hide' : 'Expand'}</span>
                {showAdvanced ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </div>
            </button>

            {showAdvanced && (
              <div className="p-6 pt-0 space-y-4 border-t border-border/60 animate-in fade-in duration-200">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-4">
                  <div className="space-y-1.5">
                    <label className="block text-xs font-bold uppercase tracking-wider text-text flex items-center space-x-1.5">
                      <Database className="w-3.5 h-3.5 text-text-muted" />
                      <span>Dataset / Corpus</span>
                    </label>
                    <input
                      type="text"
                      value={dataset}
                      onChange={(e) => setDataset(e.target.value)}
                      placeholder="e.g. IBM Telco dataset (7k records, 19 features)"
                      className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-bold uppercase tracking-wider text-text flex items-center space-x-1.5">
                      <Cpu className="w-3.5 h-3.5 text-text-muted" />
                      <span>Deployment / Environment</span>
                    </label>
                    <input
                      type="text"
                      value={deployment}
                      onChange={(e) => setDeployment(e.target.value)}
                      placeholder="e.g. Streamlit Cloud / Docker container on AWS"
                      className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="block text-xs font-bold uppercase tracking-wider text-text">
                    Architecture & Pipeline Overview
                  </label>
                  <textarea
                    rows={2}
                    value={architecture}
                    onChange={(e) => setArchitecture(e.target.value)}
                    placeholder="e.g. Microservices architecture with FastAPI backend, FAISS vector index, Redis cache, React frontend"
                    className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150 resize-y"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="block text-xs font-bold uppercase tracking-wider text-text flex items-center space-x-1.5">
                      <GitBranch className="w-3.5 h-3.5 text-text-muted" />
                      <span>GitHub Repository URL</span>
                    </label>
                    <input
                      type="text"
                      value={githubUrl}
                      onChange={(e) => setGithubUrl(e.target.value)}
                      placeholder="https://github.com/..."
                      className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-bold uppercase tracking-wider text-text flex items-center space-x-1.5">
                      <Globe className="w-3.5 h-3.5 text-text-muted" />
                      <span>Live Site / Demo URL</span>
                    </label>
                    <input
                      type="text"
                      value={liveUrl}
                      onChange={(e) => setLiveUrl(e.target.value)}
                      placeholder="https://myproject.com"
                      className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
                    />
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Bottom Save Bar */}
          <div className="pt-2 flex items-center justify-between">
            <Link to="/projects" className="no-underline">
              <Button variant="outline" className="rounded-xl px-4 text-xs font-semibold">
                Discard Changes
              </Button>
            </Link>

            <Button 
              onClick={handleSave} 
              disabled={saving} 
              className="rounded-xl bg-[#1F5C4C] hover:bg-[#18493c] text-white px-6 py-2.5 text-xs font-semibold shadow-xs hover:shadow-md transition-all duration-200 flex items-center"
            >
              {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
              {saving ? 'Saving Project...' : isEditing ? 'Save Changes' : 'Create Project'}
            </Button>
          </div>
        </div>

        {/* Live Card Preview Column */}
        {showLivePreview && (
          <div className="lg:col-span-5 space-y-4">
            <div className="sticky top-6 space-y-3">
              <div className="flex items-center justify-between text-xs font-bold text-text-muted uppercase tracking-wider px-1">
                <span className="flex items-center space-x-1.5">
                  <Eye className="w-3.5 h-3.5 text-accent" />
                  <span>Real-time Card Preview</span>
                </span>
                <span className="text-[10px] text-accent font-semibold">Live Updating</span>
              </div>

              {/* Rendered Card */}
              <div className="bg-surface rounded-2xl border border-border/90 shadow-lg flex flex-col justify-between overflow-hidden">
                {/* Top Accent Stripe */}
                <div 
                  className={`h-1.5 w-full ${
                    isFlagship 
                      ? 'bg-gradient-to-r from-amber-400 via-amber-500 to-amber-600' 
                      : 'bg-gradient-to-r from-accent/40 via-accent to-accent/80'
                  }`}
                />

                <div className="p-6 space-y-4">
                  {/* Badges */}
                  <div className="flex flex-wrap items-center gap-2">
                    {isFlagship && (
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-500/15 text-amber-700 border border-amber-500/30">
                        <Star className="w-3 h-3 mr-1 fill-amber-500 text-amber-600" />
                        Flagship
                      </span>
                    )}

                    {domain && (
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-surface-alt text-text-muted border border-border/70">
                        {domain}
                      </span>
                    )}

                    {role && (
                      <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-medium text-accent bg-accent/8 border border-accent/20">
                        {role}
                      </span>
                    )}
                  </div>

                  {/* Title */}
                  <h3 className="text-lg font-bold text-text font-heading">
                    {name || 'Untitled Project'}
                  </h3>

                  {/* Narrative Preview */}
                  <div className="space-y-3 text-xs">
                    {problemStatement && (
                      <div className="space-y-0.5">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted block">
                          Problem
                        </span>
                        <p className="text-text/80 line-clamp-2">
                          {problemStatement}
                        </p>
                      </div>
                    )}

                    {solution && (
                      <div className="space-y-0.5">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted block">
                          Solution Overview
                        </span>
                        <p className="text-text/80 line-clamp-2">
                          {solution}
                        </p>
                      </div>
                    )}

                    {results && (
                      <div className="p-2.5 rounded-xl bg-emerald-500/8 border border-emerald-500/20 text-xs text-emerald-900 flex items-start space-x-2">
                        <TrendingUp className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                        <div className="leading-relaxed font-medium line-clamp-2">
                          {results}
                        </div>
                      </div>
                    )}

                    {suitedRoles.length > 0 && (
                      <div className="pt-1 flex flex-wrap items-center gap-1.5">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted/70 mr-1">
                          Suited For:
                        </span>
                        {suitedRoles.slice(0, 3).map((r, idx) => (
                          <span 
                            key={idx}
                            className="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-medium bg-[#FAF8F4] text-text-muted border border-border"
                          >
                            {r}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Tech Stack Preview */}
                  <div className="pt-3 border-t border-border/60">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted block mb-1.5">
                      Tech Stack ({techStack.length})
                    </span>
                    <div className="flex flex-wrap gap-1">
                      {techStack.length > 0 ? (
                        techStack.slice(0, 6).map((t, idx) => (
                          <span 
                            key={idx}
                            className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-surface-alt text-text/80 border border-border/50"
                          >
                            {t}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-text-muted italic">None added yet</span>
                      )}
                      {techStack.length > 6 && (
                        <span className="text-[10px] text-text-muted font-medium self-center">
                          +{techStack.length - 6} more
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="px-6 py-2.5 bg-[#FAF8F4]/80 border-t border-border/60 text-[10px] text-text-muted">
                  Interactive preview matches portfolio styling exactly
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
