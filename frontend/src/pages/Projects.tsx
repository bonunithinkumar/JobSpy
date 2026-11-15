import { useEffect, useState, useMemo } from 'react';
import { api } from '../api/client';
import { Link, useNavigate } from 'react-router-dom';
import { 
  PlusCircle, 
  FileUp, 
  Trash2, 
  Edit3, 
  Star, 
  Search, 
  FolderGit2, 
  Layers, 
  Code2, 
  TrendingUp, 
  X, 
  AlertCircle,
  CheckCircle2,
  Filter,
  ArrowRight
} from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { Skeleton } from '../components/ui/Skeleton';

interface Project {
  id: number;
  name: string;
  problem_statement: string;
  solution: string;
  procedure?: string;
  results?: string;
  tech_stack: string[];
  skills?: string[];
  suited_roles?: string[];
  domain?: string;
  role?: string;
  is_flagship?: boolean;
  links?: string[];
  dataset?: string;
  algorithms?: string[];
  metrics?: string[];
  challenges?: string;
  deployment?: string;
  created_at?: string;
  updated_at?: string;
}

const PROJECTS_FILTER_KEY = 'jobspy_projects_filter_state';

interface StoredProjectsFilterState {
  searchQuery?: string;
  selectedDomain?: string;
  flagshipOnly?: boolean;
}

const getStoredProjectsFilters = (): StoredProjectsFilterState | null => {
  try {
    const raw = sessionStorage.getItem(PROJECTS_FILTER_KEY);
    if (raw) return JSON.parse(raw);
  } catch (err) {
    console.error('Failed to parse projects filter state:', err);
  }
  return null;
};

export default function Projects() {
  const navigate = useNavigate();
  const storedFilters = useMemo(() => getStoredProjectsFilters(), []);

  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState(storedFilters?.searchQuery || '');
  const [selectedDomain, setSelectedDomain] = useState<string>(storedFilters?.selectedDomain || 'ALL');
  const [flagshipOnly, setFlagshipOnly] = useState<boolean>(Boolean(storedFilters?.flagshipOnly));
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [confirmDeleteProject, setConfirmDeleteProject] = useState<Project | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // Persist filter state across navigation
  useEffect(() => {
    try {
      const stateToSave: StoredProjectsFilterState = {
        searchQuery,
        selectedDomain,
        flagshipOnly,
      };
      sessionStorage.setItem(PROJECTS_FILTER_KEY, JSON.stringify(stateToSave));
    } catch (err) {
      console.error('Failed to save projects filter state:', err);
    }
  }, [searchQuery, selectedDomain, flagshipOnly]);

  const loadProjects = async () => {
    try {
      const data = await api.get('/projects');
      setProjects(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  // Extract all unique domains from projects
  const uniqueDomains = useMemo(() => {
    const domains = new Set<string>();
    projects.forEach((p) => {
      if (p.domain && p.domain.trim()) {
        domains.add(p.domain.trim());
      }
    });
    return Array.from(domains).sort();
  }, [projects]);

  // Extract unique total skills
  const totalUniqueSkills = useMemo(() => {
    const skills = new Set<string>();
    projects.forEach((p) => {
      p.tech_stack?.forEach((t) => skills.add(t.toLowerCase()));
      p.skills?.forEach((s) => skills.add(s.toLowerCase()));
    });
    return skills.size;
  }, [projects]);

  const flagshipCount = useMemo(() => {
    return projects.filter((p) => Boolean(p.is_flagship)).length;
  }, [projects]);

  // Filtered projects based on search query, domain, and flagship
  const filteredProjects = useMemo(() => {
    return projects.filter((project) => {
      if (flagshipOnly && !project.is_flagship) {
        return false;
      }

      if (selectedDomain !== 'ALL') {
        if (!project.domain || project.domain.trim().toLowerCase() !== selectedDomain.toLowerCase()) {
          return false;
        }
      }

      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchesName = project.name?.toLowerCase().includes(q);
        const matchesProblem = project.problem_statement?.toLowerCase().includes(q);
        const matchesSolution = project.solution?.toLowerCase().includes(q);
        const matchesDomain = project.domain?.toLowerCase().includes(q);
        const matchesRole = project.role?.toLowerCase().includes(q);
        const matchesTech = project.tech_stack?.some((t) => t.toLowerCase().includes(q));
        const matchesSkills = project.skills?.some((s) => s.toLowerCase().includes(q));
        const matchesSuited = project.suited_roles?.some((r) => r.toLowerCase().includes(q));

        if (!matchesName && !matchesProblem && !matchesSolution && !matchesDomain && !matchesRole && !matchesTech && !matchesSkills && !matchesSuited) {
          return false;
        }
      }

      return true;
    });
  }, [projects, searchQuery, selectedDomain, flagshipOnly]);

  const handleDeleteExecute = async () => {
    if (!confirmDeleteProject) return;
    const targetId = confirmDeleteProject.id;
    setDeletingId(targetId);
    setConfirmDeleteProject(null);

    try {
      await api.delete(`/projects/${targetId}`);
      // Animate and remove from state
      setTimeout(() => {
        setProjects((prev) => prev.filter((p) => p.id !== targetId));
        setDeletingId(null);
        showToast('Project deleted successfully');
      }, 350);
    } catch (e) {
      setDeletingId(null);
      alert('Failed to delete project: ' + e);
    }
  };

  if (loading) {
    return (
      <div className="space-y-8 animate-in fade-in duration-300">
        <div className="flex justify-between items-center">
          <div className="space-y-2">
            <Skeleton className="h-8 w-64" />
            <Skeleton className="h-4 w-96" />
          </div>
          <div className="flex gap-3">
            <Skeleton className="h-10 w-44" />
            <Skeleton className="h-10 w-36" />
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24 rounded-2xl" />
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-80 rounded-2xl" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-[#1F5C4C] text-white px-5 py-3 rounded-xl shadow-xl flex items-center space-x-3 text-sm font-medium animate-in fade-in slide-in-from-bottom-4 duration-200">
          <CheckCircle2 className="w-5 h-5 text-emerald-300" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {confirmDeleteProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 animate-in fade-in duration-200">
          <div className="bg-surface rounded-2xl border border-border p-6 max-w-md w-full shadow-2xl space-y-4 animate-in zoom-in-95 duration-200">
            <div className="flex items-center space-x-3 text-danger">
              <div className="p-3 bg-danger/10 rounded-xl">
                <AlertCircle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-text">Delete Project?</h3>
                <p className="text-xs text-text-muted">This action cannot be undone.</p>
              </div>
            </div>
            
            <p className="text-sm text-text-muted leading-relaxed">
              Are you sure you want to permanently remove <strong className="text-text font-semibold">"{confirmDeleteProject.name}"</strong> from your authoritative portfolio?
            </p>

            <div className="flex justify-end space-x-3 pt-3 border-t border-border/60">
              <Button 
                variant="outline" 
                onClick={() => setConfirmDeleteProject(null)}
                className="rounded-xl px-4 text-xs font-semibold"
              >
                Cancel
              </Button>
              <Button 
                variant="danger" 
                onClick={handleDeleteExecute}
                className="rounded-xl px-4 text-xs font-semibold shadow-sm"
              >
                <Trash2 className="w-3.5 h-3.5 mr-1.5" />
                Delete Project
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Header Section */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-border/60">
        <div>
          <div className="flex items-center space-x-3 mb-1">
            <div className="w-9 h-9 rounded-xl bg-accent/10 border border-accent/20 flex items-center justify-center text-accent">
              <FolderGit2 className="w-5 h-5" />
            </div>
            <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-text font-heading">
              Authoritative Projects
            </h1>
          </div>
          <p className="text-sm text-text-muted max-w-2xl leading-relaxed">
            Your master portfolio of verified projects. The tailoring engine deterministically matches, ranks, and injects these exact factual achievements into your tailored resumes.
          </p>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          <Link to="/projects/extract" className="no-underline">
            <Button 
              variant="outline"
              className="rounded-xl border-border hover:border-accent/40 bg-surface text-text hover:bg-surface-alt transition-all duration-200 shadow-2xs hover:shadow-xs px-4 py-2.5 text-xs font-semibold"
            >
              <FileUp className="w-4 h-4 mr-2 text-accent" />
              Extract from Resume
            </Button>
          </Link>
          <Link to="/projects/new" className="no-underline">
            <Button 
              className="rounded-xl bg-[#1F5C4C] hover:bg-[#18493c] text-white transition-all duration-200 shadow-xs hover:shadow-md hover:-translate-y-0.5 px-4.5 py-2.5 text-xs font-semibold flex items-center"
            >
              <PlusCircle className="w-4 h-4 mr-2" />
              New Project
            </Button>
          </Link>
        </div>
      </div>

      {/* Portfolio Metric Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5 md:gap-4">
        {/* Metric 1 */}
        <div className="bg-surface rounded-2xl p-4.5 border border-border/80 shadow-2xs hover:shadow-sm hover:border-accent/30 transition-all duration-200 flex items-center space-x-4">
          <div className="w-11 h-11 rounded-xl bg-accent/10 flex items-center justify-center text-accent shrink-0">
            <FolderGit2 className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-text font-heading leading-tight">
              {projects.length}
            </div>
            <div className="text-xs text-text-muted font-medium mt-0.5">
              Total Projects
            </div>
          </div>
        </div>

        {/* Metric 2 */}
        <div className="bg-surface rounded-2xl p-4.5 border border-border/80 shadow-2xs hover:shadow-sm hover:border-amber-400/30 transition-all duration-200 flex items-center space-x-4">
          <div className="w-11 h-11 rounded-xl bg-amber-500/10 flex items-center justify-center text-amber-600 shrink-0">
            <Star className="w-5 h-5 fill-amber-500/20" />
          </div>
          <div>
            <div className="text-2xl font-bold text-text font-heading leading-tight">
              {flagshipCount}
            </div>
            <div className="text-xs text-text-muted font-medium mt-0.5">
              Flagship Projects
            </div>
          </div>
        </div>

        {/* Metric 3 */}
        <div className="bg-surface rounded-2xl p-4.5 border border-border/80 shadow-2xs hover:shadow-sm hover:border-blue-400/30 transition-all duration-200 flex items-center space-x-4">
          <div className="w-11 h-11 rounded-xl bg-blue-500/10 flex items-center justify-center text-blue-600 shrink-0">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-text font-heading leading-tight">
              {uniqueDomains.length}
            </div>
            <div className="text-xs text-text-muted font-medium mt-0.5">
              Specialized Domains
            </div>
          </div>
        </div>

        {/* Metric 4 */}
        <div className="bg-surface rounded-2xl p-4.5 border border-border/80 shadow-2xs hover:shadow-sm hover:border-emerald-400/30 transition-all duration-200 flex items-center space-x-4">
          <div className="w-11 h-11 rounded-xl bg-emerald-500/10 flex items-center justify-center text-emerald-600 shrink-0">
            <Code2 className="w-5 h-5" />
          </div>
          <div>
            <div className="text-2xl font-bold text-text font-heading leading-tight">
              {totalUniqueSkills}
            </div>
            <div className="text-xs text-text-muted font-medium mt-0.5">
              Technical Skills
            </div>
          </div>
        </div>
      </div>

      {/* Search & Domain Filter Bar */}
      <div className="bg-surface rounded-2xl p-4 border border-border/80 shadow-2xs space-y-3.5">
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
          {/* Search Input */}
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-text-muted absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input 
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search projects by name, technologies, domain, problem, or role..."
              className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl pl-9.5 pr-8 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/70 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
            />
            {searchQuery && (
              <button 
                onClick={() => setSearchQuery('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text p-0.5 rounded-full hover:bg-border/60 transition-colors"
                title="Clear search"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Flagship Toggle Filter */}
          <button
            onClick={() => setFlagshipOnly(!flagshipOnly)}
            className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-all duration-200 shrink-0 ${
              flagshipOnly 
                ? 'bg-amber-500/10 border-amber-500/40 text-amber-700 shadow-2xs' 
                : 'bg-[#FAF8F4]/70 border-border text-text-muted hover:text-text hover:border-border'
            }`}
          >
            <Star className={`w-3.5 h-3.5 ${flagshipOnly ? 'fill-amber-500 text-amber-600' : 'text-text-muted'}`} />
            <span>Flagship Only</span>
            {flagshipOnly && (
              <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
            )}
          </button>
        </div>

        {/* Domain Filter Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 pt-0.5 text-xs no-scrollbar">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted/80 mr-1.5 flex items-center">
            <Filter className="w-3 h-3 mr-1" /> Domain:
          </span>
          <button
            onClick={() => setSelectedDomain('ALL')}
            className={`px-3 py-1 rounded-lg font-medium transition-all duration-150 shrink-0 ${
              selectedDomain === 'ALL'
                ? 'bg-accent text-white shadow-2xs'
                : 'bg-surface-alt/70 text-text-muted hover:text-text hover:bg-surface-alt'
            }`}
          >
            All ({projects.length})
          </button>
          {uniqueDomains.map((domain) => {
            const count = projects.filter((p) => p.domain?.trim().toLowerCase() === domain.toLowerCase()).length;
            const isSelected = selectedDomain.toLowerCase() === domain.toLowerCase();
            return (
              <button
                key={domain}
                onClick={() => setSelectedDomain(domain)}
                className={`px-3 py-1 rounded-lg font-medium transition-all duration-150 shrink-0 ${
                  isSelected
                    ? 'bg-accent text-white shadow-2xs'
                    : 'bg-surface-alt/70 text-text-muted hover:text-text hover:bg-surface-alt'
                }`}
              >
                {domain} ({count})
              </button>
            );
          })}
        </div>
      </div>

      {/* Projects List / Grid */}
      {filteredProjects.length === 0 ? (
        <Card className="p-12 text-center rounded-2xl border-dashed border-2 border-border/80 bg-surface/50 space-y-4">
          <div className="w-14 h-14 rounded-2xl bg-accent/10 border border-accent/20 flex items-center justify-center mx-auto text-accent">
            <FolderGit2 className="w-7 h-7" />
          </div>
          <div className="max-w-md mx-auto space-y-1.5">
            <h3 className="text-lg font-bold text-text">No matching projects found</h3>
            <p className="text-xs text-text-muted leading-relaxed">
              {searchQuery || selectedDomain !== 'ALL' || flagshipOnly
                ? "No projects match your current search and filter settings. Try relaxing your filters or resetting the search bar."
                : "You don't have any projects in your repository yet. Extract some from an existing resume or add one manually to get started!"}
            </p>
          </div>
          <div className="pt-2 flex justify-center gap-3">
            {searchQuery || selectedDomain !== 'ALL' || flagshipOnly ? (
              <Button 
                variant="outline" 
                onClick={() => {
                  setSearchQuery('');
                  setSelectedDomain('ALL');
                  setFlagshipOnly(false);
                }}
                className="rounded-xl text-xs font-semibold"
              >
                Reset All Filters
              </Button>
            ) : (
              <div className="flex gap-3">
                <Link to="/projects/extract" className="no-underline">
                  <Button variant="outline" className="rounded-xl text-xs font-semibold">
                    <FileUp className="w-4 h-4 mr-2" />
                    Extract from Resume
                  </Button>
                </Link>
                <Link to="/projects/new" className="no-underline">
                  <Button className="rounded-xl bg-[#1F5C4C] text-xs font-semibold">
                    <PlusCircle className="w-4 h-4 mr-2" />
                    Create New Project
                  </Button>
                </Link>
              </div>
            )}
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {filteredProjects.map((project) => {
            const isDeleting = deletingId === project.id;
            const techList = project.tech_stack || [];
            const displayTech = techList.slice(0, 7);
            const remainingTech = techList.length - displayTech.length;

            return (
              <div
                key={project.id}
                className={`group relative bg-surface rounded-2xl border border-border/90 shadow-2xs hover:shadow-xl hover:border-accent/40 hover:-translate-y-1 transition-all duration-300 flex flex-col justify-between overflow-hidden ${
                  isDeleting ? 'animate-vanish pointer-events-none' : ''
                }`}
              >
                {/* Top Colored Accent Stripe */}
                <div 
                  className={`h-1.5 w-full transition-colors duration-300 ${
                    project.is_flagship 
                      ? 'bg-gradient-to-r from-amber-400 via-amber-500 to-amber-600' 
                      : 'bg-gradient-to-r from-accent/40 via-accent to-accent/80'
                  }`}
                />

                <div className="p-6 flex-1 flex flex-col space-y-4">
                  {/* Card Header */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-2">
                      {project.is_flagship && (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-500/15 text-amber-700 border border-amber-500/30">
                          <Star className="w-3 h-3 mr-1 fill-amber-500 text-amber-600" />
                          Flagship
                        </span>
                      )}

                      {project.domain && (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-surface-alt text-text-muted border border-border/70">
                          {project.domain}
                        </span>
                      )}

                      {project.role && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-medium text-accent bg-accent/8 border border-accent/20">
                          {project.role}
                        </span>
                      )}
                    </div>

                    {/* Actions Menu */}
                    <div className="flex items-center space-x-1 shrink-0 -mr-1 -mt-1">
                      <button
                        onClick={(e) => {
                          e.preventDefault();
                          navigate(`/projects/${project.id}`);
                        }}
                        className="p-1.5 rounded-lg text-text-muted hover:text-accent hover:bg-accent/10 transition-colors"
                        title="Edit Project"
                      >
                        <Edit3 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={(e) => {
                          e.preventDefault();
                          setConfirmDeleteProject(project);
                        }}
                        className="p-1.5 rounded-lg text-text-muted hover:text-danger hover:bg-danger/10 transition-colors"
                        title="Delete Project"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {/* Project Name */}
                  <div>
                    <h3 
                      onClick={() => navigate(`/projects/${project.id}`)}
                      className="text-lg md:text-xl font-bold text-text font-heading group-hover:text-accent transition-colors duration-200 cursor-pointer line-clamp-1"
                    >
                      {project.name}
                    </h3>
                  </div>

                  {/* Problem & Solution */}
                  <div className="space-y-3 flex-1 text-xs md:text-sm">
                    {project.problem_statement && (
                      <div className="space-y-1">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-text-muted block">
                          Problem
                        </span>
                        <p className="text-text/80 leading-relaxed line-clamp-2">
                          {project.problem_statement}
                        </p>
                      </div>
                    )}

                    {project.solution && (
                      <div className="space-y-1">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-text-muted block">
                          Solution Overview
                        </span>
                        <p className="text-text/80 leading-relaxed line-clamp-2">
                          {project.solution}
                        </p>
                      </div>
                    )}

                    {/* Key Results / Metrics Badge */}
                    {project.results && project.results !== "Not specified" && (
                      <div className="p-2.5 rounded-xl bg-emerald-500/8 border border-emerald-500/20 text-xs text-emerald-900 flex items-start space-x-2">
                        <TrendingUp className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                        <div className="leading-relaxed font-medium line-clamp-2">
                          {project.results}
                        </div>
                      </div>
                    )}

                    {/* Suited Roles matching preview */}
                    {project.suited_roles && project.suited_roles.length > 0 && (
                      <div className="pt-1 flex flex-wrap items-center gap-1.5">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted/70 mr-1">
                          Suited For:
                        </span>
                        {project.suited_roles.slice(0, 3).map((role, idx) => (
                          <span 
                            key={idx}
                            className="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-medium bg-[#FAF8F4] text-text-muted border border-border"
                          >
                            {role}
                          </span>
                        ))}
                        {project.suited_roles.length > 3 && (
                          <span className="text-[10px] text-text-muted">
                            +{project.suited_roles.length - 3}
                          </span>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Tech Stack Chips */}
                  <div className="pt-3 border-t border-border/60">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-text-muted">
                        Tech Stack
                      </span>
                      <span className="text-[11px] text-text-muted">
                        {techList.length} technologies
                      </span>
                    </div>

                    <div className="flex flex-wrap gap-1.5">
                      {displayTech.length > 0 ? (
                        displayTech.map((tech, i) => (
                          <Badge 
                            key={i} 
                            variant="neutral" 
                            className="text-[11px] font-medium px-2 py-0.5 bg-surface-alt/70 text-text/80 border border-border/50 hover:border-accent/40 transition-colors"
                          >
                            {tech}
                          </Badge>
                        ))
                      ) : (
                        <span className="text-xs text-text-muted italic">None specified</span>
                      )}
                      {remainingTech > 0 && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-surface-alt text-text-muted">
                          +{remainingTech} more
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Card Footer Bar */}
                <div className="px-6 py-3 bg-[#FAF8F4]/80 border-t border-border/60 flex items-center justify-between">
                  <div className="flex items-center space-x-2 text-[11px] text-text-muted">
                    {project.dataset && (
                      <span className="truncate max-w-[160px]" title={`Dataset: ${project.dataset}`}>
                        📦 {project.dataset}
                      </span>
                    )}
                  </div>

                  <button
                    onClick={() => navigate(`/projects/${project.id}`)}
                    className="inline-flex items-center text-xs font-semibold text-accent hover:text-[#18493c] transition-colors group/btn cursor-pointer"
                  >
                    <span>View & Edit</span>
                    <ArrowRight className="w-3.5 h-3.5 ml-1 group-hover/btn:translate-x-1 transition-transform duration-200" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
