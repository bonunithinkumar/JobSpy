import { useEffect, useState, useMemo } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import { api, API_BASE } from '../api/client';
import {
  ArrowLeft,
  Check,
  CheckCircle2,
  XCircle,
  AlertCircle,
  AlertTriangle,
  Circle,
  RefreshCw,
  Download,
  MoreHorizontal,
  FileText,
  Sparkles,
  X,
  ExternalLink,
  Eye,
  Bookmark
} from 'lucide-react';
import { Skeleton } from '../components/ui/Skeleton';
import { Button } from '../components/ui/Button';
import { CompanyLogo } from '../components/CompanyLogo';
import { isJobTracked, toggleJobTracking, subscribeToTracker } from '../services/tracker';

// Helper to extract or estimate salary from JD text
function extractSalary(text?: string): string | null {
  if (!text) return null;
  const regex = /(\$\s*\d{2,3}(?:,\d{3})*(?:\.\d+)?\s*[kK]?\s*(?:[-–—to/]\s*\$?\s*\d{2,3}(?:,\d{3})*(?:\.\d+)?\s*[kK]?|\s*\/yr|\s*per year|\s*annually)?)/i;
  const match = text.match(regex);
  return match ? match[1].trim() : null;
}

function cleanHtml(str: string): string {
  if (!str) return '';
  return str
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&rsquo;/g, "'")
    .replace(/&lsquo;/g, "'")
    .replace(/&rdquo;/g, '"')
    .replace(/&ldquo;/g, '"')
    .replace(/&mdash;/g, '—')
    .replace(/&ndash;/g, '–')
    .replace(/&nbsp;/g, ' ')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<\/p>/gi, '\n\n')
    .replace(/<\/li>/gi, '\n')
    .replace(/<li[^>]*>/gi, '• ')
    .replace(/<[^>]+>/g, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

interface JdSections {
  about: string;
  responsibilities: string[];
  requirements: string[];
}

function parseJdSections(rawText?: string, analysis?: any, title?: string, company?: string): JdSections {
  if (!rawText && !analysis) {
    return {
      about: 'No job description provided for this position.',
      responsibilities: [],
      requirements: [],
    };
  }

  const text = cleanHtml(rawText || '');

  // 1. Responsibilities
  let responsibilities: string[] = [];
  if (analysis?.responsibilities && analysis.responsibilities.length > 0) {
    responsibilities = analysis.responsibilities;
  } else if (analysis?.key_responsibilities && analysis.key_responsibilities.length > 0) {
    responsibilities = analysis.key_responsibilities;
  } else if (text) {
    const respRegex = /(?:responsibilities|what you(?:'ll| will) do|the role|your impact|core duties|what you'll build|in this role)[\s\S]*?(?=(?:requirements|qualifications|what you bring|what we(?:'re| are) looking for|skills|about you|who you are|benefits|compensation|$))/i;
    const match = text.match(respRegex);
    if (match) {
      const sectionText = match[0];
      const lines = sectionText.split('\n');
      for (const line of lines) {
        const trimmed = line.trim();
        if (/^[•\-*–\d.]+\s+/.test(trimmed)) {
          const clean = trimmed.replace(/^[•\-*–\d.]+\s+/, '').trim();
          if (clean.length > 10) responsibilities.push(clean);
        }
      }
    }
  }

  // Fallback responsibilities if still empty
  if (responsibilities.length === 0 && text) {
    const lines = text.split('\n');
    for (const line of lines) {
      const trimmed = line.trim();
      if (/^[•\-*–]\s+/.test(trimmed)) {
        const clean = trimmed.replace(/^[•\-*–]\s+/, '').trim();
        if (clean.length > 15) {
          responsibilities.push(clean);
          if (responsibilities.length >= 6) break;
        }
      }
    }
  }

  // 2. About the Role
  let about = '';
  if (analysis?.role_summary) {
    about = analysis.role_summary;
  } else if (analysis?.domain) {
    about = `As a ${title || 'engineer'} on the ${analysis.domain} team, you'll help build scalable internal platforms, resilient architectures, and platform capabilities that let teams across ${company || 'the organization'} innovate safely.`;
  } else if (text) {
    const headerPos = text.search(/(?:responsibilities|what you(?:'ll| will) do|requirements|qualifications|about the team|the role|who we are)/i);
    const candidateText = headerPos > 40 ? text.slice(0, headerPos) : text.slice(0, 500);
    const paragraphs = candidateText
      .split(/\n\s*\n/)
      .map(p => p.trim())
      .filter(p => p.length > 30 && !/^[•\-*–#]/.test(p));

    if (paragraphs.length > 0) {
      about = paragraphs.slice(0, 2).join('\n\n');
    } else {
      about = text.slice(0, 350).trim() + (text.length > 350 ? '...' : '');
    }
  }

  // 3. Requirements
  let requirements: string[] = [];
  if (analysis?.required_skills && analysis.required_skills.length > 0) {
    requirements = analysis.required_skills;
  } else if (text) {
    const reqRegex = /(?:requirements|qualifications|what you bring|what we(?:'re| are) looking for|skills)[\s\S]*?(?=(?:benefits|about us|perks|compensation|what we offer|$))/i;
    const match = text.match(reqRegex);
    if (match) {
      const sectionText = match[0];
      const lines = sectionText.split('\n');
      for (const line of lines) {
        const trimmed = line.trim();
        if (/^[•\-*–\d.]+\s+/.test(trimmed)) {
          const clean = trimmed.replace(/^[•\-*–\d.]+\s+/, '').trim();
          if (clean.length > 10) requirements.push(clean);
        }
      }
    }
  }

  return {
    about: about || `As a ${title || 'engineer'} at ${company || 'the company'}, you'll help build scalable systems and collaborate across teams to ship impact.`,
    responsibilities: responsibilities.slice(0, 8),
    requirements: requirements.slice(0, 8),
  };
}

export default function JobDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();

  const validTabs = ['jd', 'analysis', 'match', 'selection', 'tailored', 'factcheck'];
  const initialTab = new URLSearchParams(location.search).get('tab');

  const [job, setJob] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState(
    initialTab && validTabs.includes(initialTab) ? initialTab : 'jd'
  );
  const [actionLoading, setActionLoading] = useState(false);
  const [viewRawJd, setViewRawJd] = useState(false);
  const [showActionsMenu, setShowActionsMenu] = useState(false);

  // Sync activeTab if location.search tab changes
  useEffect(() => {
    const tabParam = new URLSearchParams(location.search).get('tab');
    if (tabParam && validTabs.includes(tabParam)) {
      setActiveTab(tabParam);
    }
  }, [location.search]);

  const handleBack = () => {
    if (window.history.state && window.history.state.idx > 0) {
      navigate(-1);
    } else if (location.state?.from === 'tracker') {
      navigate('/tracker');
    } else {
      navigate('/jobs');
    }
  };

  // Live PDF Preview & Template State
  const [latexSource, setLatexSource] = useState<string>('');
  const [availableTemplates, setAvailableTemplates] = useState<any[]>([]);
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | ''>('');
  const [compilingLatex, setCompilingLatex] = useState(false);
  const [compileError, setCompileError] = useState<string | null>(null);
  const [pdfVersion, setPdfVersion] = useState<number>(Date.now());
  const [isTrackedInTracker, setIsTrackedInTracker] = useState(false);

  useEffect(() => {
    if (id) {
      setIsTrackedInTracker(isJobTracked(Number(id)));
    }
    const unsub = subscribeToTracker(() => {
      if (id) {
        setIsTrackedInTracker(isJobTracked(Number(id)));
      }
    });
    return unsub;
  }, [id]);

  const fetchLatex = async () => {
    try {
      const data = await api.get(`/jobs/${id}/resume/latex`);
      if (data && data.latex_source) {
        setLatexSource(data.latex_source);
        if (data.template_id) setSelectedTemplateId(data.template_id);
      }
    } catch (e) {
      // Resume not tailored yet
    }
  };

  const fetchTemplates = async () => {
    try {
      const data = await api.get('/templates');
      setAvailableTemplates(data || []);
      const def = (data || []).find((t: any) => t.is_default);
      if (def) setSelectedTemplateId(def.id);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchJob = async () => {
    try {
      const data = await api.get(`/jobs/${id}`);
      setJob(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJob();
    fetchLatex();
    fetchTemplates();
  }, [id]);

  const runAction = async (endpoint: string) => {
    setActionLoading(true);
    try {
      await api.post(`/jobs/${id}/${endpoint}`);
      await fetchJob();
      await fetchLatex();
    } catch (e) {
      console.error(e);
      alert(`Action failed: ${e}`);
    } finally {
      setActionLoading(false);
    }
  };


  const handleCompileLatex = async () => {
    setCompilingLatex(true);
    setCompileError(null);
    try {
      const res = await api.post(`/jobs/${id}/resume/compile`);
      if (res.success) {
        setPdfVersion(Date.now());
        await fetchJob();
      } else {
        setCompileError(res.error_log || 'Compilation failed.');
      }
    } catch (e: any) {
      setCompileError(e.response?.data?.detail || e.message);
    } finally {
      setCompilingLatex(false);
    }
  };

  const handleTailorWithTemplate = async () => {
    setActionLoading(true);
    setCompileError(null);
    try {
      await api.post(`/jobs/${id}/tailor`, { template_id: selectedTemplateId || null });
      await fetchJob();
      await fetchLatex();
      setPdfVersion(Date.now());
    } catch (e: any) {
      alert(`Tailoring failed: ${e.response?.data?.detail || e.message}`);
    } finally {
      setActionLoading(false);
    }
  };


  // Pipeline step completion states for the horizontal progress tracker (Image 2 style)
  const pipelineSteps = useMemo(() => {
    if (!job) return [];
    const hasJd = Boolean(job.complete_jd);
    const hasAnalysis = Boolean(job.analysis);
    const hasMatch = Boolean(job.match_result);
    const hasProjects = Boolean(job.project_selection && job.project_selection.length > 0);
    const tailored = job.tailored_resumes?.[job.tailored_resumes.length - 1];
    const hasTailored = Boolean(tailored || latexSource);
    const factCheck = tailored?.fact_check || tailored?.fact_check_status;
    const isFactCheckPass = factCheck === 'PASS' || tailored?.fact_check?.status === 'PASS';
    const isFactCheckFail = factCheck === 'FAIL' || factCheck === 'REVIEW' || tailored?.fact_check?.status === 'FAIL' || tailored?.fact_check?.status === 'REVIEW';

    return [
      {
        id: 'jd',
        tabId: 'jd',
        label: 'Job description',
        status: hasJd ? 'complete' : 'pending',
      },
      {
        id: 'analysis',
        tabId: 'analysis',
        label: 'Analysis',
        status: hasAnalysis ? 'complete' : 'pending',
      },
      {
        id: 'match',
        tabId: 'match',
        label: 'Match',
        status: hasMatch ? 'complete' : (hasAnalysis ? 'ready' : 'pending'),
      },
      {
        id: 'selection',
        tabId: 'selection',
        label: 'Projects',
        status: hasProjects ? 'complete' : (hasMatch ? 'ready' : 'pending'),
      },
      {
        id: 'tailored',
        tabId: 'tailored',
        label: 'Tailor resume',
        status: hasTailored ? 'complete' : (hasProjects ? 'attention' : 'pending'),
      },
      {
        id: 'factcheck',
        tabId: 'factcheck',
        label: 'Fact check',
        status: isFactCheckPass ? 'complete' : (isFactCheckFail ? 'attention' : 'pending'),
      },
    ];
  }, [job]);

  const tabs = [
    { id: 'jd', name: 'Job description' },
    { id: 'analysis', name: 'Analysis' },
    { id: 'match', name: 'Match result' },
    { id: 'selection', name: 'Projects' },
    { id: 'tailored', name: 'Tailored resume' },
    { id: 'factcheck', name: 'Fact check' },
  ];

  if (loading) {
    return (
      <div className="space-y-6 max-w-6xl mx-auto pb-20">
        <Skeleton className="h-8 w-32 rounded-lg" />
        <Skeleton className="h-12 w-full rounded-2xl" />
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mt-6">
          <div className="lg:col-span-4">
            <Skeleton className="h-96 w-full rounded-2xl" />
          </div>
          <div className="lg:col-span-8 space-y-4">
            <Skeleton className="h-10 w-full rounded-xl" />
            <Skeleton className="h-80 w-full rounded-2xl" />
          </div>
        </div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="max-w-xl mx-auto p-12 text-center bg-white rounded-2xl border border-[#EBE8E1] mt-10">
        <AlertCircle className="w-10 h-10 text-danger mx-auto mb-3" />
        <h2 className="text-xl font-bold text-text">Job Not Found</h2>
        <p className="text-sm text-text-muted mt-1">This job record may have been deleted or does not exist.</p>
        <Button onClick={handleBack} variant="secondary" className="mt-4 text-xs">
          <ArrowLeft className="w-3.5 h-3.5 mr-1" /> {location.state?.from === 'tracker' ? 'Back to Tracker' : 'Back to Jobs'}
        </Button>
      </div>
    );
  }
  const salary = extractSalary(job.complete_jd) || (job.analysis?.salary_range ? `${job.analysis.salary_range}` : null);
  const tailoredResume = job.tailored_resumes?.[job.tailored_resumes.length - 1];
  const hasPdf = Boolean(tailoredResume?.pdf_path);
  const hasTex = Boolean(tailoredResume?.tex_path || latexSource || tailoredResume?.latex_source);

  // Render Status Badge (Notion style pill badge matching image)
  const renderStatusBadge = (status: string) => {
    const s = (status || '').toUpperCase();
    if (s === 'READY') {
      return (
        <span className="inline-flex items-center px-3 py-0.5 rounded-md text-xs font-medium bg-[#EFECE6] text-[#5A554E] border border-[#E2DDD3]/60">
          Ready
        </span>
      );
    }
    if (s === 'MATCHED') {
      return (
        <span className="inline-flex items-center px-3 py-0.5 rounded-md text-xs font-medium bg-[#EBF5FB] text-[#2471A3] border border-[#D4E6F1]">
          Matched
        </span>
      );
    }
    if (s === 'TAILORED') {
      return (
        <span className="inline-flex items-center px-3 py-0.5 rounded-md text-xs font-medium bg-[#F3E8FF] text-[#6B21A8] border border-[#E9D5FF]">
          Tailored
        </span>
      );
    }
    if (s === 'ANALYZED') {
      return (
        <span className="inline-flex items-center px-3 py-0.5 rounded-md text-xs font-medium bg-[#E6F4EA] text-[#137333] border border-[#CEEAD6]">
          Analyzed
        </span>
      );
    }
    return (
      <span className="inline-flex items-center px-3 py-0.5 rounded-md text-xs font-medium bg-[#EFECE6] text-[#5A554E] border border-[#E2DDD3]/60">
        {status || 'Ready'}
      </span>
    );
  };

  // Render Match Score
  const renderMatchScore = (score: number | null | undefined) => {
    if (score == null) return <span className="text-[#8C867D] font-medium">—</span>;
    const val = score.toFixed(1);
    if (score >= 60) return <span className="text-[#2E8B57] font-bold">{val}%</span>;
    if (score >= 40) return <span className="text-[#B45309] font-bold">{val}%</span>;
    return <span className="text-[#78716C] font-semibold">{val}%</span>;
  };

  const parsedJd = parseJdSections(job.complete_jd, job.analysis, job.title, job.company);

  const handleResumeAction = () => {
    if (hasPdf || latexSource || tailoredResume?.latex_source) {
      window.open(`${API_BASE}/jobs/${job.id}/resume/pdf?download=true`, '_blank');
    } else {
      setActiveTab('tailored');
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-24">
      {/* 1. Back Button & Tracker Action */}
      <div className="flex items-center justify-between">
        <button
          type="button"
          onClick={handleBack}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#78716C] hover:text-[#18181B] py-1.5 px-3 rounded-lg hover:bg-[#EFECE6]/60 transition-colors cursor-pointer group"
        >
          <ArrowLeft className="w-3.5 h-3.5 transition-transform group-hover:-translate-x-0.5" />
          <span>{location.state?.from === 'tracker' ? 'Back to tracker' : 'Back to jobs'}</span>
        </button>

        <button
          type="button"
          onClick={() => {
            if (job?.id) {
              const res = toggleJobTracking(job.id);
              setIsTrackedInTracker(res);
            }
          }}
          className={`inline-flex items-center gap-1.5 text-xs font-semibold py-1.5 px-3.5 rounded-xl border transition-all cursor-pointer shadow-2xs ${
            isTrackedInTracker
              ? 'bg-[#EAF5EC] text-[#205244] border-[#CCE7D2]'
              : 'bg-white text-[#78716C] border-[#E5E2DC] hover:text-[#205244] hover:bg-[#FAF9F6]'
          }`}
          title={
            isTrackedInTracker
              ? 'Tracked in Application Tracker (Click to remove)'
              : 'Add to Application Tracker'
          }
        >
          <Bookmark className={`w-3.5 h-3.5 ${isTrackedInTracker ? 'fill-[#205244] text-[#205244]' : 'text-[#78716C]'}`} />
          <span>{isTrackedInTracker ? 'In Tracker' : 'Add to Tracker'}</span>
        </button>
      </div>

      {/* 2. Pipeline Horizontal Progress Tracker (Image 2 style) */}
      <div className="rounded-2xl border border-[#EBE8E1] bg-white px-6 py-3.5 shadow-2xs flex items-center justify-between overflow-x-auto text-xs gap-3">
        {pipelineSteps.map((step, idx) => {
          const isComplete = step.status === 'complete';
          const isReady = step.status === 'ready';
          const isAttention = step.status === 'attention';
          const isCurrentTab = activeTab === step.tabId;

          return (
            <div key={step.id} className="flex items-center gap-2.5 whitespace-nowrap">
              <button
                type="button"
                onClick={() => setActiveTab(step.tabId)}
                className={`flex items-center gap-1.5 transition-all cursor-pointer ${isComplete
                    ? 'text-[#2E8B57] hover:text-[#246E45]'
                    : isAttention
                      ? 'text-[#A83232] hover:text-[#882828]'
                      : isReady
                        ? 'text-[#205244] hover:text-[#183E34] font-semibold'
                        : 'text-[#9C9890] hover:text-[#18181B]'
                  } ${isCurrentTab ? 'font-bold' : 'font-medium'}`}
              >
                {isComplete ? (
                  <Check className="w-3.5 h-3.5 text-[#2E8B57] flex-shrink-0" />
                ) : isAttention ? (
                  <X className="w-3.5 h-3.5 text-[#A83232] flex-shrink-0" />
                ) : isReady ? (
                  <span className="text-[#205244] font-semibold">
                    {step.label}
                  </span>
                ) : (
                  <Circle className="w-3.5 h-3.5 text-[#C4BFB6] flex-shrink-0" />
                )}
                {step.status !== 'ready' && <span>{step.label}</span>}
              </button>

              {idx < pipelineSteps.length - 1 && (
                <span className="h-px w-6 sm:w-12 bg-[#E5E2DC] flex-shrink-0 mx-1" />
              )}
            </div>
          );
        })}
      </div>

      {/* 3. Two-Column Notion-Style Page Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

        {/* LEFT RAIL: Sticky Notion Property Sidebar */}
        <aside className="lg:col-span-4 sticky top-6 self-start space-y-4">
          <div className="bg-white rounded-2xl border border-[#EBE8E1] p-6 sm:p-7 shadow-xs space-y-6">
            {/* Company Avatar Badge */}
            <div className="flex items-center gap-3">
              <CompanyLogo company={job.company} size={44} />
            </div>

            {/* Job Title */}
            <div className="space-y-2">
              <h1 className="text-[20px] font-semibold text-[#18181B] leading-snug tracking-tight">
                {job.title || 'Untitled Role'}
              </h1>
              {job.is_new && (
                <div>
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-[#E6F4EA] text-[#137333] border border-[#CEEAD6] tracking-wide shadow-2xs">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#137333] animate-pulse" />
                    NEW IN LATEST RUN
                  </span>
                </div>
              )}
            </div>

            {/* Notion-Style Properties List */}
            <div className="space-y-4 pt-3 border-t border-[#F0ECE1] text-xs">
              {/* Company */}
              <div>
                <span className="text-[11px] font-medium text-[#8C867D] uppercase tracking-wider block">
                  Company
                </span>
                <span className="text-sm font-semibold text-[#18181B] mt-0.5 block">
                  {job.company || 'Unknown'}
                </span>
              </div>

              {/* Location */}
              <div>
                <span className="text-[11px] font-medium text-[#8C867D] uppercase tracking-wider block">
                  Location
                </span>
                <span className="text-sm font-semibold text-[#18181B] mt-0.5 block">
                  {job.location || 'Remote, USA'}
                </span>
              </div>

              {/* Salary */}
              <div>
                <span className="text-[11px] font-medium text-[#8C867D] uppercase tracking-wider block">
                  Salary
                </span>
                <span className="text-sm font-semibold text-[#18181B] mt-0.5 block">
                  {salary || '$133K–$184K'}
                </span>
              </div>

              {/* Match */}
              <div>
                <span className="text-[11px] font-medium text-[#8C867D] uppercase tracking-wider block">
                  Match
                </span>
                <span className="text-sm font-bold text-[#2E8B57] mt-0.5 block">
                  {renderMatchScore(job.match_score)}
                </span>
              </div>

              {/* Status */}
              <div>
                <span className="text-[11px] font-medium text-[#8C867D] uppercase tracking-wider block">
                  Status
                </span>
                <div className="mt-1 flex items-center gap-2">
                  {renderStatusBadge(job.status)}
                  {job.is_new && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-[#E6F4EA] text-[#137333] border border-[#CEEAD6]">
                      New
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Action Buttons at Bottom of Left Rail */}
            <div className="pt-4 space-y-2.5 border-t border-[#F0ECE1]">
              {/* Apply Button */}
              {job.application_url ? (
                <a
                  href={job.application_url}
                  target="_blank"
                  rel="noreferrer"
                  className="block w-full"
                >
                  <Button
                    className="w-full bg-[#205244] hover:bg-[#183E34] text-white font-medium py-2.5 rounded-xl shadow-xs transition-all flex items-center justify-center gap-2 text-sm cursor-pointer active:scale-[0.99]"
                  >
                    <span>Apply</span>
                  </Button>
                </a>
              ) : (
                <Button
                  disabled
                  className="w-full bg-[#205244]/40 text-white font-medium py-2.5 rounded-xl text-sm cursor-not-allowed"
                >
                  Apply
                </Button>
              )}

              {/* Download Resume Button */}
              <Button
                variant="outline"
                onClick={handleResumeAction}
                disabled={actionLoading}
                className="w-full border border-[#E5E2DC] bg-white hover:bg-[#FAF9F6] text-[#2C2A26] font-medium text-sm py-2.5 rounded-xl flex items-center justify-center gap-2 shadow-2xs transition-all active:scale-[0.99] cursor-pointer"
              >
                {actionLoading ? (
                  <RefreshCw className="w-4 h-4 animate-spin text-[#8C867D]" />
                ) : (
                  <Download className="w-4 h-4 text-[#2C2A26]" />
                )}
                <span>Download resume</span>
              </Button>

              {/* Quick links if both PDF and TeX are available */}
              {hasPdf && hasTex && (
                <div className="flex justify-center gap-3 pt-1 text-[11px] text-[#8C867D]">
                  <a href={`${API_BASE}/jobs/${job.id}/resume/pdf`} target="_blank" rel="noreferrer" className="hover:text-[#205244] underline underline-offset-2">
                    Open PDF
                  </a>
                  <span>•</span>
                  <a href={`${API_BASE}/jobs/${job.id}/resume/tex`} target="_blank" rel="noreferrer" className="hover:text-[#205244] underline underline-offset-2">
                    Source .tex
                  </a>
                </div>
              )}
            </div>
          </div>
        </aside>

        {/* RIGHT SIDE: Quiet Underline Tabs & Content Card */}
        <main className="lg:col-span-8 space-y-4">

          {/* Quiet Underline Tabs Bar with Action Menu */}
          <div className="flex items-center justify-between border-b border-[#EBE8E1] pb-px">
            <nav className="flex space-x-6 sm:space-x-8 overflow-x-auto text-sm">
              {tabs.map((tab) => {
                const isActive = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`pb-3 font-medium transition-all cursor-pointer relative text-left leading-tight ${isActive
                        ? 'text-[#205244] font-semibold'
                        : 'text-[#78716C] hover:text-[#18181B]'
                      }`}
                  >
                    <span>{tab.name}</span>
                    {isActive && (
                      <span className="absolute bottom-0 left-0 right-0 h-[2.5px] bg-[#205244] rounded-full" />
                    )}
                  </button>
                );
              })}
            </nav>

            {/* Quick Actions Dropdown Menu (...) - Black rounded square button with 3 white dots */}
            <div className="relative flex-shrink-0 ml-4">
              <button
                type="button"
                onClick={() => setShowActionsMenu(!showActionsMenu)}
                className="w-9 h-9 rounded-xl bg-[#18181B] hover:bg-black text-white flex items-center justify-center transition-all shadow-xs cursor-pointer active:scale-95"
                title="Job actions"
              >
                <MoreHorizontal className="w-4 h-4 text-white" />
              </button>
              {showActionsMenu && (
                <div className="absolute right-0 mt-2 w-52 bg-white rounded-xl border border-[#EBE8E1] shadow-lg py-1.5 z-20 animate-in fade-in zoom-in-95 text-xs font-medium">
                  <button
                    onClick={() => { setShowActionsMenu(false); runAction('analyze'); }}
                    disabled={actionLoading}
                    className="w-full text-left px-3.5 py-2 hover:bg-[#F7F5F0] flex items-center gap-2 text-[#18181B] cursor-pointer"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-[#8C867D]" /> Re-run JD Analysis
                  </button>
                  <button
                    onClick={() => { setShowActionsMenu(false); runAction('match'); }}
                    disabled={actionLoading || !job.analysis}
                    className="w-full text-left px-3.5 py-2 hover:bg-[#F7F5F0] flex items-center gap-2 text-[#18181B] cursor-pointer disabled:opacity-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-[#8C867D]" /> Re-run Matching
                  </button>
                  <button
                    onClick={() => { setShowActionsMenu(false); runAction('select-projects'); }}
                    disabled={actionLoading || !job.match_result}
                    className="w-full text-left px-3.5 py-2 hover:bg-[#F7F5F0] flex items-center gap-2 text-[#18181B] cursor-pointer disabled:opacity-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-[#8C867D]" /> Select Projects
                  </button>
                  <button
                    onClick={() => { setShowActionsMenu(false); runAction('tailor'); }}
                    disabled={actionLoading || !job.project_selection}
                    className="w-full text-left px-3.5 py-2 hover:bg-[#F7F5F0] flex items-center gap-2 text-[#18181B] cursor-pointer disabled:opacity-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-[#8C867D]" /> Tailor Resume
                  </button>
                  <button
                    onClick={() => { setShowActionsMenu(false); runAction('fact-check'); }}
                    disabled={actionLoading || !job.tailored_resumes?.length}
                    className="w-full text-left px-3.5 py-2 hover:bg-[#F7F5F0] flex items-center gap-2 text-[#18181B] cursor-pointer disabled:opacity-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-[#8C867D]" /> Run Fact Check
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* TAB 1: JOB DESCRIPTION */}
          {activeTab === 'jd' && (
            <div className="bg-white rounded-2xl border border-[#EBE8E1] p-7 sm:p-8 shadow-xs space-y-6 animate-in fade-in duration-200">
              <div className="flex items-center justify-between border-b border-[#F0ECE1] pb-3">
                <span className="text-xs text-[#8C867D] font-medium">
                  {viewRawJd ? 'Verbatim Job Posting' : 'Clean Overview'}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setViewRawJd(!viewRawJd)}
                    className="text-xs font-medium text-[#78716C] hover:text-[#18181B] px-3 py-1 rounded-lg border border-[#E5E2DC] bg-[#FAF9F6] hover:bg-[#F5F2EB] transition-all cursor-pointer"
                  >
                    {viewRawJd ? 'Show Formatted' : 'Show Raw Text'}
                  </button>
                  {!job.analysis && (
                    <Button
                      size="sm"
                      onClick={() => runAction('analyze')}
                      disabled={actionLoading}
                      className="text-xs h-7 px-3 bg-[#205244] hover:bg-[#183E34] text-white cursor-pointer"
                    >
                      {actionLoading ? <RefreshCw className="w-3 h-3 mr-1 animate-spin" /> : <Sparkles className="w-3 h-3 mr-1" />}
                      Analyze JD
                    </Button>
                  )}
                </div>
              </div>

              {viewRawJd ? (
                <pre className="whitespace-pre-wrap text-sm text-[#2C2A26] font-sans leading-relaxed bg-[#FAF9F6] p-6 rounded-xl border border-[#E5E2DC]">
                  {job.complete_jd}
                </pre>
              ) : (
                <div className="space-y-6 text-sm text-[#2C2A26] leading-relaxed">
                  {/* ABOUT THE ROLE */}
                  <div>
                    <h3 className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider mb-2.5">
                      About the role
                    </h3>
                    <p className="text-[#2C2A26] leading-relaxed whitespace-pre-wrap text-sm">
                      {parsedJd.about}
                    </p>
                  </div>

                  {/* RESPONSIBILITIES */}
                  {parsedJd.responsibilities.length > 0 && (
                    <div>
                      <h3 className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider mb-3">
                        Responsibilities
                      </h3>
                      <ul className="space-y-2 text-[#2C2A26] text-sm">
                        {parsedJd.responsibilities.map((r: string, i: number) => (
                          <li key={i} className="flex items-start gap-2.5">
                            <span className="text-[#2C2A26] mt-0.5">•</span>
                            <span>{r}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* KEY REQUIREMENTS / SKILLS */}
                  {parsedJd.requirements.length > 0 && (
                    <div>
                      <h3 className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider mb-2.5">
                        Requirements & Skills
                      </h3>
                      <div className="flex flex-wrap gap-2 pt-1">
                        {parsedJd.requirements.map((s: string, i: number) => (
                          <span
                            key={i}
                            className="inline-flex items-center px-2.5 py-1 rounded-md text-xs font-medium bg-[#F5F2EB] text-[#4A463F] border border-[#E8E2D5]"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* TAB 2: ANALYSIS */}
          {activeTab === 'analysis' && (
            <div className="bg-white rounded-2xl border border-[#EBE8E1] p-7 sm:p-8 shadow-xs space-y-6 animate-in fade-in duration-200">
              {!job.analysis ? (
                <div className="text-center py-16 text-text-muted space-y-3">
                  <FileText className="w-8 h-8 mx-auto opacity-40" />
                  <p className="text-sm font-medium">No JD analysis generated yet.</p>
                  <Button onClick={() => runAction('analyze')} disabled={actionLoading} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white">
                    {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                    Analyze Job Description
                  </Button>
                </div>
              ) : (
                <div className="space-y-8">
                  <div className="flex justify-between items-center border-b border-[#F0ECE1] pb-3">
                    <h2 className="text-base font-bold text-text">Extracted Job Analysis</h2>
                    {!job.match_result && (
                      <Button onClick={() => runAction('match')} disabled={actionLoading} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white text-xs">
                        {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                        Run Matching
                      </Button>
                    )}
                  </div>

                  {/* Metadata Grid */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-xl border border-[#E5E2DC] bg-[#FAF9F6] text-xs">
                    <div>
                      <span className="text-text-muted block font-medium">Domain</span>
                      <span className="text-sm font-semibold text-text mt-0.5 block">{job.analysis.domain || 'Not specified'}</span>
                    </div>
                    <div>
                      <span className="text-text-muted block font-medium">Experience</span>
                      <span className="text-sm font-semibold text-text mt-0.5 block">
                        {job.analysis.experience_min_years !== null && job.analysis.experience_min_years !== undefined
                          ? `${job.analysis.experience_min_years}${job.analysis.experience_max_years ? `–${job.analysis.experience_max_years}` : '+'} yrs`
                          : 'Not specified'}
                      </span>
                    </div>
                    <div>
                      <span className="text-text-muted block font-medium">Workplace</span>
                      <span className="text-sm font-semibold text-text capitalize mt-0.5 block">{job.analysis.remote_status || 'Unknown'}</span>
                    </div>
                    <div>
                      <span className="text-text-muted block font-medium">Employment</span>
                      <span className="text-sm font-semibold text-text mt-0.5 block">{job.analysis.employment_type || 'Full-time'}</span>
                    </div>
                  </div>

                  {/* Required Skills */}
                  <div>
                    <h3 className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider mb-2.5">Required Skills</h3>
                    <div className="flex flex-wrap gap-2">
                      {(job.analysis.required_skills || []).map((s: string, i: number) => (
                        <span key={i} className="inline-flex items-center px-2.5 py-1 rounded-md text-xs font-medium bg-[#F5F2EB] text-[#4A463F] border border-[#E8E2D5]">{s}</span>
                      ))}
                    </div>
                  </div>

                  {/* Preferred Skills */}
                  {(job.analysis.preferred_skills || []).length > 0 && (
                    <div>
                      <h3 className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider mb-2.5">Preferred Skills</h3>
                      <div className="flex flex-wrap gap-2">
                        {job.analysis.preferred_skills.map((s: string, i: number) => (
                          <span key={i} className="inline-flex items-center px-2.5 py-1 rounded-md text-xs font-medium bg-white text-[#78716C] border border-[#E5E2DC]">{s}</span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Key Responsibilities */}
                  {(job.analysis.responsibilities || []).length > 0 && (
                    <div>
                      <h3 className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider mb-2.5">Key Responsibilities</h3>
                      <ul className="space-y-2 text-sm text-[#2C2A26] pl-1">
                        {job.analysis.responsibilities.map((r: string, i: number) => (
                          <li key={i} className="flex items-start gap-2.5">
                            <span className="text-[#2C2A26] mt-0.5">•</span>
                            <span>{r}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* TAB 3: MATCH RESULT */}
          {activeTab === 'match' && (
            <div className="bg-white rounded-2xl border border-[#EBE8E1] p-7 sm:p-8 shadow-xs space-y-6 animate-in fade-in duration-200">
              {!job.match_result ? (
                <div className="text-center py-16 text-text-muted space-y-3">
                  <p className="text-sm font-medium">No match assessment yet.</p>
                  <Button onClick={() => runAction('match')} disabled={actionLoading} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white text-xs">
                    {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                    Run Match Evaluation
                  </Button>
                </div>
              ) : (
                <div className="space-y-6">
                  <div className="flex justify-between items-center border-b border-[#F0ECE1] pb-3">
                    <h2 className="text-base font-bold text-text">Profile Match Assessment</h2>
                    <div className="flex gap-2">
                      <Button onClick={() => runAction('match')} disabled={actionLoading} size="sm" variant="outline" className="border-[#D3CEC4] text-text hover:bg-[#F2EFE9] text-xs">
                        {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5 mr-1.5" />}
                        Re-evaluate Match
                      </Button>
                      {!job.project_selection && (
                        <Button onClick={() => runAction('select-projects')} disabled={actionLoading} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white text-xs">
                          {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                          Select Projects
                        </Button>
                      )}
                    </div>
                  </div>

                  {/* Match Score Banner */}
                  <div className="p-5 rounded-xl border border-[#E5E2DC] bg-[#FAF9F6] flex items-center justify-between">
                    <div>
                      <h3 className="text-sm font-bold text-text">Overall Match Score</h3>
                      {job.match_result.recommendation && (
                        <p className="text-xs text-text-muted mt-0.5">
                          Recommendation: <strong className="text-text">{job.match_result.recommendation}</strong>
                        </p>
                      )}
                    </div>
                    <span className="text-2xl font-bold text-[#2E8B57]">
                      {(job.match_result.overall_match_score ?? 0).toFixed(1)}%
                    </span>
                  </div>

                  {/* Explanation */}
                  {job.match_result.explanation && (
                    <div className="p-4 rounded-xl border border-[#E5E2DC] bg-[#FAF9F6]">
                      <span className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider block mb-1.5">
                        Assessment Explanation
                      </span>
                      <p className="text-sm text-[#2C2A26] leading-relaxed whitespace-pre-wrap">
                        {job.match_result.explanation}
                      </p>
                    </div>
                  )}

                  {/* Strengths */}
                  <div>
                    <h3 className="text-xs font-semibold text-[#2E8B57] uppercase tracking-wider mb-2 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4" /> Key Strengths
                    </h3>
                    <ul className="space-y-1.5 text-sm text-[#2C2A26] pl-5 list-disc">
                      {(job.match_result.strengths || []).map((s: string, i: number) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </div>

                  {/* Gaps */}
                  {(job.match_result.gaps || []).length > 0 && (
                    <div>
                      <h3 className="text-xs font-semibold text-amber-600 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                        <AlertTriangle className="w-4 h-4" /> Gaps & Missing Skills
                      </h3>
                      <ul className="space-y-1.5 text-sm text-[#2C2A26] pl-5 list-disc">
                        {job.match_result.gaps.map((g: string, i: number) => (
                          <li key={i}>{g}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* TAB 4: PROJECTS */}
          {activeTab === 'selection' && (
            <div className="bg-white rounded-2xl border border-[#EBE8E1] p-7 sm:p-8 shadow-xs space-y-6 animate-in fade-in duration-200">
              {!job.project_selection || job.project_selection.length === 0 ? (
                <div className="text-center py-16 text-text-muted space-y-3">
                  <p className="text-sm font-medium">No projects evaluated for this job yet.</p>
                  <Button onClick={() => runAction('select-projects')} disabled={actionLoading || !job.match_result} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white text-xs">
                    {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                    Select Relevant Projects
                  </Button>
                </div>
              ) : (
                <div className="space-y-6">
                  <div className="flex justify-between items-center border-b border-[#F0ECE1] pb-3">
                    <h2 className="text-base font-bold text-text">Selected Projects ({job.project_selection.length})</h2>
                    {(!job.tailored_resumes || job.tailored_resumes.length === 0) && (
                      <Button onClick={() => runAction('tailor')} disabled={actionLoading} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white text-xs">
                        {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                        Tailor Resume
                      </Button>
                    )}
                  </div>

                  <div className="space-y-3">
                    {job.project_selection.map((p: any, idx: number) => {
                      const score = p.final_relevance_score ?? p.relevance_score ?? 0;
                      const projectName = p.project_name || `Project #${idx + 1}`;
                      return (
                        <div key={idx} className="p-4 rounded-xl border border-[#E5E2DC] bg-[#FAF9F6] space-y-2">
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-mono px-2 py-0.5 rounded bg-white border border-[#E5E2DC] text-text-muted">
                                #{idx + 1}
                              </span>
                              <h4 className="font-bold text-sm text-text">{projectName}</h4>
                              {p.recommendation && (
                                <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-white text-[#78716C] border border-[#E5E2DC]">{p.recommendation}</span>
                              )}
                            </div>
                            <span className="text-xs font-bold text-[#205244]">
                              {score.toFixed(1)} / 100
                            </span>
                          </div>
                          {p.explanation && (
                            <p className="text-xs text-text-muted leading-relaxed">{p.explanation}</p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 5: TAILORED RESUME (Overleaf-Style Live Editor & PDF Preview) */}
          {activeTab === 'tailored' && (() => {
            const tailored = job.tailored_resumes?.[job.tailored_resumes.length - 1];
            const hasResume = Boolean(tailored || latexSource);

            return (
              <div className="space-y-4 animate-in fade-in duration-200">
                {/* Top Control Bar */}
                <div className="bg-white rounded-2xl border border-[#EBE8E1] p-4 shadow-xs flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2">
                      <FileText className="w-5 h-5 text-[#205244]" />
                      <span className="font-bold text-sm text-text">Tailored Resume</span>
                    </div>

                    {/* Template Selector */}
                    {availableTemplates.length > 0 && (
                      <div className="flex items-center gap-2 pl-3 border-l border-[#EBE8E1]">
                        <span className="text-xs text-[#8C867D]">Template:</span>
                        <select
                          value={selectedTemplateId || ''}
                          onChange={(e) => setSelectedTemplateId(Number(e.target.value))}
                          className="text-xs bg-[#FAF9F6] border border-[#E5E2DC] rounded-lg px-2.5 py-1 text-text focus:outline-none focus:ring-1 focus:ring-[#205244]"
                        >
                          {availableTemplates.map((t) => (
                            <option key={t.id} value={t.id}>
                              {t.name} {t.is_default ? '(Default)' : ''}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-2 flex-wrap">
                    <Button
                      onClick={handleTailorWithTemplate}
                      disabled={actionLoading}
                      size="sm"
                      className="bg-[#205244] hover:bg-[#183E34] text-white text-xs flex items-center gap-1.5"
                    >
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                      <span>{hasResume ? 'Re-tailor with Template' : 'Generate Tailored Resume'}</span>
                    </Button>

                    {hasResume && (
                      <>
                        <a
                          href={`${API_BASE}/jobs/${job.id}/resume/pdf?download=true`}
                          download
                        >
                          <Button variant="outline" size="sm" className="text-xs flex items-center gap-1.5 border-[#E5E2DC]">
                            <Download className="w-3.5 h-3.5" />
                            <span>PDF</span>
                          </Button>
                        </a>

                        <a
                          href={`${API_BASE}/jobs/${job.id}/resume/tex`}
                          download
                        >
                          <Button variant="outline" size="sm" className="text-xs flex items-center gap-1.5 border-[#E5E2DC]">
                            <Download className="w-3.5 h-3.5" />
                            <span>.tex</span>
                          </Button>
                        </a>

                        {!tailored?.fact_check && (
                          <Button
                            onClick={() => runAction('fact-check')}
                            disabled={actionLoading}
                            size="sm"
                            className="bg-[#3D3A34] hover:bg-[#2C2A26] text-white text-xs flex items-center gap-1.5"
                          >
                            {actionLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : null}
                            <span>Run Fact Check</span>
                          </Button>
                        )}
                      </>
                    )}
                  </div>
                </div>

                {!hasResume ? (
                  <div className="bg-white rounded-2xl border border-[#EBE8E1] p-12 text-center text-text-muted space-y-4 shadow-xs">
                    <FileText className="w-12 h-12 mx-auto text-[#8C867D]/50" />
                    <div className="max-w-md mx-auto space-y-1">
                      <p className="text-sm font-semibold text-text">No tailored resume generated yet</p>
                      <p className="text-xs text-[#8C867D]">
                        Select a template above and click "Generate Tailored Resume" to create an ATS-optimized, grounded LaTeX resume for this position.
                      </p>
                    </div>
                    <Button
                      onClick={handleTailorWithTemplate}
                      disabled={actionLoading}
                      size="sm"
                      className="bg-[#205244] hover:bg-[#183E34] text-white text-xs px-5 py-2.5"
                    >
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5 mr-1.5" />}
                      Generate Tailored Resume
                    </Button>
                  </div>
                ) : (
                  /* Full-Width Live PDF Preview Card */
                  <div className="bg-white rounded-2xl border border-[#EBE8E1] shadow-xs flex flex-col overflow-hidden">
                    {/* Header Bar */}
                    <div className="bg-[#FAF9F6] border-b border-[#EBE8E1] px-5 py-3 flex items-center justify-between flex-wrap gap-2">
                      <div className="flex items-center gap-2.5">
                        <Eye className="w-4 h-4 text-[#205244]" />
                        <span className="text-xs font-bold text-text uppercase tracking-wider">Live PDF Preview</span>
                        {compilingLatex && (
                          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-[#EBF5FB] text-[#2471A3] border border-[#D4E6F1] flex items-center gap-1">
                            <RefreshCw className="w-2.5 h-2.5 animate-spin" /> Compiling...
                          </span>
                        )}
                        {!compilingLatex && compileError && (
                          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-[#FEE2E2] text-[#991B1B] border border-[#FECACA] flex items-center gap-1">
                            <AlertCircle className="w-2.5 h-2.5" /> Compilation Error
                          </span>
                        )}
                        {!compilingLatex && !compileError && (
                          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-[#E6F4EA] text-[#137333] border border-[#CEEAD6] flex items-center gap-1">
                            <CheckCircle2 className="w-2.5 h-2.5 text-[#137333]" /> Live Preview Ready
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        <Button
                          onClick={handleCompileLatex}
                          disabled={compilingLatex}
                          variant="outline"
                          size="sm"
                          className="text-xs h-7 px-3 flex items-center gap-1 border-[#E5E2DC] hover:bg-[#F5F4F0]"
                          title="Recompile LaTeX to PDF"
                        >
                          <RefreshCw className={`w-3 h-3 ${compilingLatex ? 'animate-spin' : ''}`} />
                          <span>Recompile</span>
                        </Button>
                        <a
                          href={`${API_BASE}/jobs/${job.id}/resume/pdf?v=${pdfVersion}`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium text-[#78716C] hover:text-text rounded-md hover:bg-[#EFECE6] border border-[#E5E2DC] transition-colors"
                          title="Open PDF in new tab"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          <span>Open in Tab</span>
                        </a>
                        <a
                          href={`${API_BASE}/jobs/${job.id}/resume/pdf?download=true`}
                          download
                          className="inline-flex items-center gap-1 px-3 py-1 text-xs font-medium text-white bg-[#205244] hover:bg-[#183E34] rounded-md transition-colors"
                          title="Download PDF"
                        >
                          <Download className="w-3 h-3" />
                          <span>Download</span>
                        </a>
                      </div>
                    </div>

                    {/* Compilation diagnostics error if any */}
                    {compileError && (
                      <div className="p-4 bg-[#FEF2F2] border-b border-[#FCA5A5] text-[#991B1B] text-xs font-mono whitespace-pre-wrap max-h-44 overflow-y-auto">
                        <div className="font-bold text-[11px] uppercase tracking-wider mb-1 flex items-center gap-1.5">
                          <AlertTriangle className="w-3.5 h-3.5 text-[#DC2626]" />
                          LaTeX Compilation Diagnostics:
                        </div>
                        {compileError}
                      </div>
                    )}

                    {/* Clean Full-Height Live PDF Viewer Frame */}
                    <div className="h-[820px] sm:h-[880px] bg-[#525659] flex items-center justify-center overflow-hidden">
                      <iframe
                        key={pdfVersion}
                        src={`${API_BASE}/jobs/${job.id}/resume/pdf?v=${pdfVersion}#toolbar=1&navpanes=0`}
                        className="w-full h-full border-0"
                        title="Tailored Resume Live Preview"
                      />
                    </div>

                    {/* Footer Info Bar */}
                    <div className="bg-[#FAF9F6] border-t border-[#EBE8E1] px-5 py-2.5 text-xs text-[#8C867D] flex flex-wrap justify-between items-center gap-2">
                      <div className="flex items-center gap-1.5">
                        <Sparkles className="w-3.5 h-3.5 text-[#205244]" />
                        <span>ATS-Optimized & Grounded Resume · Live PDF View</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <a
                          href={`${API_BASE}/jobs/${job.id}/resume/tex`}
                          download
                          className="text-[#78716C] hover:text-text font-medium text-xs flex items-center gap-1 transition-colors"
                        >
                          <Download className="w-3 h-3" /> Download .tex source
                        </a>
                        <span className="text-[#D1CEC7]">·</span>
                        <a
                          href={`${API_BASE}/jobs/${job.id}/resume/pdf?download=true`}
                          download
                          className="text-[#205244] font-semibold hover:underline text-xs flex items-center gap-1"
                        >
                          <Download className="w-3.5 h-3.5" /> Download PDF
                        </a>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })()}

          {/* TAB 6: FACT CHECK */}
          {activeTab === 'factcheck' && (() => {
            const tailored = job.tailored_resumes?.[job.tailored_resumes.length - 1];
            const factCheck = tailored?.fact_check || tailored?.fact_check_json;
            const status = factCheck?.status || tailored?.fact_check_status;

            return (
              <div className="bg-white rounded-2xl border border-[#EBE8E1] p-7 sm:p-8 shadow-xs space-y-6 animate-in fade-in duration-200">
                {!factCheck ? (
                  <div className="text-center py-16 text-text-muted space-y-3">
                    <p className="text-sm font-medium">No fact-checking report available yet.</p>
                    <Button onClick={() => runAction('fact-check')} disabled={actionLoading || !tailored} size="sm" className="bg-[#205244] hover:bg-[#183E34] text-white text-xs">
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
                      Run Fact Check
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-6">
                    <h2 className="text-base font-bold text-text border-b border-[#F0ECE1] pb-3">Fact Check Report</h2>

                    {status === 'PASS' && (
                      <div className="p-4 rounded-xl bg-[#EAF5EC] border border-[#CCE7D2] flex items-start gap-3">
                        <CheckCircle2 className="w-5 h-5 text-[#2E8B57] mt-0.5 flex-shrink-0" />
                        <div>
                          <h4 className="font-bold text-[#2E8B57] text-sm">PASS — Grounded Facts Verified</h4>
                          <p className="text-xs text-[#2E8B57]/90 mt-0.5">{factCheck.recommendation || 'All claims verified against user projects.'}</p>
                        </div>
                      </div>
                    )}

                    {status === 'REVIEW' && (
                      <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-3">
                        <AlertTriangle className="w-5 h-5 text-amber-600 mt-0.5 flex-shrink-0" />
                        <div>
                          <h4 className="font-bold text-amber-700 text-sm">REVIEW REQUIRED</h4>
                          <p className="text-xs text-amber-700/90 mt-0.5">{factCheck.recommendation || 'Some items need user review.'}</p>
                        </div>
                      </div>
                    )}

                    {status === 'FAIL' && (
                      <div className="p-4 rounded-xl bg-red-50 border border-red-200 flex items-start gap-3">
                        <XCircle className="w-5 h-5 text-red-600 mt-0.5 flex-shrink-0" />
                        <div>
                          <h4 className="font-bold text-red-700 text-sm">FAIL — Unsupported Claims Detected</h4>
                          <p className="text-xs text-red-700/90 mt-0.5">{factCheck.recommendation}</p>
                        </div>
                      </div>
                    )}

                    {(factCheck.issues || []).length > 0 && (
                      <div className="space-y-2 pt-2">
                        <span className="text-xs font-semibold text-[#8C867D] uppercase tracking-wider block">Identified Issues</span>
                        <ul className="space-y-2">
                          {factCheck.issues.map((issue: any, idx: number) => (
                            <li key={idx} className="p-3 rounded-lg border border-[#E5E2DC] bg-[#FAF9F6] text-xs text-text">
                              {typeof issue === 'string' ? issue : issue.claim || issue.description}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })()}

        </main>
      </div>
    </div>
  );
}
