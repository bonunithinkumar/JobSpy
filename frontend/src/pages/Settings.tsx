import { useEffect, useState, useMemo } from 'react';
import { api } from '../api/client';
import { 
  Loader2, 
  Save, 
  Upload, 
  Trash2, 
  FileText, 
  Plus, 
  X, 
  Check, 
  ArrowUp, 
  ArrowDown, 
  Briefcase, 
  Wrench, 
  Globe, 
  RotateCcw, 
  Search, 
  Edit2, 
  MapPin, 
  CheckCircle2, 
  Building2,
  Sliders
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Skeleton } from '../components/ui/Skeleton';

export interface TrackedCompany {
  provider: 'greenhouse' | 'lever' | 'ashby' | 'smartrecruiters' | 'workable';
  company: string;
  name?: string;
}

const DEFAULT_BOARDS: TrackedCompany[] = [
  // Greenhouse
  { provider: 'greenhouse', company: 'stripe' },
  { provider: 'greenhouse', company: 'anthropic' },
  { provider: 'greenhouse', company: 'reddit' },
  { provider: 'greenhouse', company: 'rubrik' },
  { provider: 'greenhouse', company: 'twilio' },
  { provider: 'greenhouse', company: 'postman' },
  { provider: 'greenhouse', company: 'mongodb' },
  { provider: 'greenhouse', company: 'canonical' },
  { provider: 'greenhouse', company: 'elastic' },
  { provider: 'greenhouse', company: 'datadog' },
  { provider: 'greenhouse', company: 'gitlab' },
  { provider: 'greenhouse', company: 'figma' },
  { provider: 'greenhouse', company: 'cloudflare' },
  { provider: 'greenhouse', company: 'coinbase' },
  { provider: 'greenhouse', company: 'brex' },
  { provider: 'greenhouse', company: 'gusto' },
  { provider: 'greenhouse', company: 'pinterest' },
  { provider: 'greenhouse', company: 'lyft' },
  { provider: 'greenhouse', company: 'airbnb' },
  { provider: 'greenhouse', company: 'discord' },
  { provider: 'greenhouse', company: 'databricks' },
  { provider: 'greenhouse', company: 'okta' },
  { provider: 'greenhouse', company: 'samsara' },
  { provider: 'greenhouse', company: 'instacart' },
  { provider: 'greenhouse', company: 'scaleai' },
  { provider: 'greenhouse', company: 'chime' },
  { provider: 'greenhouse', company: 'flexport' },
  { provider: 'greenhouse', company: 'cockroachlabs' },
  { provider: 'greenhouse', company: 'inmobi' },
  { provider: 'greenhouse', company: 'groww' },
  // Lever
  { provider: 'lever', company: 'palantir' },
  { provider: 'lever', company: 'spotify' },
  // Ashby
  { provider: 'ashby', company: 'openai' },
  { provider: 'ashby', company: 'notion' },
  { provider: 'ashby', company: 'cursor' },
  { provider: 'ashby', company: 'replit' },
  { provider: 'ashby', company: 'perplexity' },
  { provider: 'ashby', company: 'ramp' },
  { provider: 'ashby', company: 'linear' },
  { provider: 'ashby', company: 'posthog' },
  { provider: 'ashby', company: 'supabase' },
  { provider: 'ashby', company: 'sentry' },
  { provider: 'ashby', company: 'temporal' },
  { provider: 'ashby', company: 'deepgram' },
  { provider: 'ashby', company: 'cohere' },
  { provider: 'ashby', company: 'dust' },
  // SmartRecruiters
  { provider: 'smartrecruiters', company: 'colliers' },
  // Workable
  { provider: 'workable', company: 'feedly' },
];

export const AVAILABLE_ADAPTERS = [
  {
    id: 'direct_ats',
    name: 'Direct ATS Career Boards',
    actor: 'Greenhouse, Lever, Ashby, SmartRecruiters & Workable',
    description: 'Free, credential-free direct scrapers querying official company career portals in parallel (< 2s).',
    badge: 'Free / Zero Creds',
    badgeColor: 'bg-emerald-500/10 text-emerald-700 border-emerald-500/20'
  },
  {
    id: 'apify_fantastic_jobs',
    name: 'Fantastic Jobs',
    actor: 'fantastic-jobs/career-site-job-listing-api',
    description: 'Aggregates live job postings across thousands of corporate career sites globally.',
    badge: 'Apify Actor',
    badgeColor: 'bg-indigo-500/10 text-indigo-700 border-indigo-500/20'
  },
  {
    id: 'apify_naukri',
    name: 'Naukri Job Scraper',
    actor: 'muhammetakkurtt/naukri-job-scraper',
    description: 'India-focused tech scraping across Bengaluru, Hyderabad, Pune, Mumbai, Gurgaon, and remote.',
    badge: 'India Focused',
    badgeColor: 'bg-amber-500/10 text-amber-700 border-amber-500/20'
  },
  {
    id: 'apify_linkedin',
    name: 'LinkedIn Jobs Scraper',
    actor: 'bebity/linkedin-jobs-scraper',
    description: 'Global & regional listings with full job descriptions, seniority tags, and direct application links.',
    badge: 'Apify Actor',
    badgeColor: 'bg-sky-500/10 text-sky-700 border-sky-500/20'
  },
  {
    id: 'apify_internshala',
    name: 'Internshala Scraper',
    actor: 'themineworks/internshala-jobs-scraper',
    description: 'High-signal internships, co-ops, and early-career fresher roles with stipend and WFH details.',
    badge: 'Internships & Freshers',
    badgeColor: 'bg-purple-500/10 text-purple-700 border-purple-500/20'
  }
];

interface PresetRoleGroup {
  category: string;
  roles: string[];
}

const PRESET_ROLE_GROUPS: PresetRoleGroup[] = [
  {
    category: 'Data Science & Analytics',
    roles: [
      'Data Scientist',
      'Data Analyst',
      'Data Engineer',
      'Business Analyst',
      'Analytics Engineer',
      'Decision Scientist',
      'BI Developer'
    ]
  },
  {
    category: 'AI & Machine Learning',
    roles: [
      'AI Engineer',
      'Machine Learning Engineer',
      'Generative AI Developer',
      'Deep Learning Engineer',
      'NLP Engineer',
      'Computer Vision Engineer'
    ]
  },
  {
    category: 'Software & Web',
    roles: [
      'Software Engineer',
      'Full Stack Developer',
      'Backend Developer',
      'Frontend Developer',
      'Python Developer',
      'Java Developer'
    ]
  },
  {
    category: 'Cloud, DevOps & SRE',
    roles: [
      'DevOps Engineer',
      'Cloud Engineer',
      'Site Reliability Engineer (SRE)',
      'Platform Engineer',
      'Infrastructure Engineer'
    ]
  },
  {
    category: 'Mobile & Apps',
    roles: [
      'Mobile Developer',
      'Android Developer',
      'iOS Developer',
      'Flutter Developer',
      'React Native Developer'
    ]
  },
  {
    category: 'QA, Security & Product',
    roles: [
      'QA Automation Engineer',
      'SDET',
      'Cybersecurity Engineer',
      'Security Analyst',
      'Product Manager',
      'Solutions Engineer'
    ]
  },
  {
    category: 'Internships & Freshers',
    roles: [
      'Software Engineering Intern',
      'Data Science Intern',
      'Data Analyst Intern',
      'AI/ML Intern',
      'Graduate Engineer Trainee'
    ]
  }
];

const POPULAR_SKILLS = [
  'Python', 'FastAPI', 'React', 'TypeScript', 'SQL', 'Docker', 'PostgreSQL', 
  'Scikit-learn', 'Machine Learning', 'Git', 'AWS', 'Pandas', 'NumPy', 
  'XGBoost', 'REST APIs', 'PyTorch', 'MongoDB', 'Redis', 'Streamlit'
];

interface ProfileData {
  target_roles: string[];
  experience_level?: 'internship' | 'fresher' | 'mid' | 'high';
  experience_years: number;
  locations: string[];
  remote_preference?: string;
  employment_types: string[];
  skills: string[];
  education: string[];
  certifications: string[];
  tracked_companies: TrackedCompany[];
  enabled_adapters?: string[];
}

type SettingsTab = 'roles' | 'skills' | 'scrapers' | 'templates';

export default function Settings() {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [templates, setTemplates] = useState<any[]>([]);
  const [uploading, setUploading] = useState(false);
  const [activeTab, setActiveTab] = useState<SettingsTab>('roles');
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // Local inputs
  const [newRole, setNewRole] = useState('');
  const [newSkill, setNewSkill] = useState('');
  const [newLocation, setNewLocation] = useState('');
  const [newBoardProvider, setNewBoardProvider] = useState<'greenhouse' | 'lever' | 'ashby' | 'smartrecruiters' | 'workable'>('greenhouse');
  const [newBoardCompany, setNewBoardCompany] = useState('');
  const [boardSearch, setBoardSearch] = useState('');
  const [boardProviderFilter, setBoardProviderFilter] = useState<string>('all');
  const [selectedRoleCategory, setSelectedRoleCategory] = useState<string>('All');

  // Template Modal State
  const [templateModalOpen, setTemplateModalOpen] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<{
    id?: number;
    name: string;
    description: string;
    content: string;
    is_default: boolean;
  } | null>(null);
  const [savingTemplate, setSavingTemplate] = useState(false);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  const fetchData = async () => {
    try {
      const [profData, tempData] = await Promise.all([
        api.get('/profile'),
        api.get('/templates')
      ]);
      setProfile({
        target_roles: profData.target_roles || [],
        experience_level: profData.experience_level || (profData.experience_years <= 1.0 ? 'fresher' : profData.experience_years <= 5.0 ? 'mid' : 'high'),
        experience_years: profData.experience_years ?? 0,
        locations: profData.locations || [],
        remote_preference: profData.remote_preference || 'remote',
        employment_types: profData.employment_types || [],
        skills: profData.skills || [],
        education: profData.education || [],
        certifications: profData.certifications || [],
        tracked_companies: profData.tracked_companies || [],
        enabled_adapters: profData.enabled_adapters && profData.enabled_adapters.length > 0
          ? profData.enabled_adapters
          : ['direct_ats']
      });
      setTemplates(tempData || []);
    } catch (e) {
      console.error('Failed to load profile data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleSave = async () => {
    if (!profile) return;
    setSaving(true);
    try {
      await api.patch('/profile', profile);
      showToast('Settings saved successfully!');
    } catch (e) {
      alert(`Error updating profile: ${e}`);
    } finally {
      setSaving(false);
    }
  };

  // --- Adapters handlers ---
  const handleToggleAdapter = (adapterId: string) => {
    if (!profile) return;
    const current = profile.enabled_adapters || ['direct_ats'];
    const exists = current.includes(adapterId);
    let updated: string[];
    if (exists) {
      if (current.length === 1) {
        alert('At least one discovery adapter must remain enabled.');
        return;
      }
      updated = current.filter(id => id !== adapterId);
    } else {
      updated = [...current, adapterId];
    }
    setProfile({ ...profile, enabled_adapters: updated });
  };

  const handleSelectAllAdapters = () => {
    if (!profile) return;
    setProfile({
      ...profile,
      enabled_adapters: AVAILABLE_ADAPTERS.map(a => a.id)
    });
  };

  const handleSelectATSOnly = () => {
    if (!profile) return;
    setProfile({
      ...profile,
      enabled_adapters: ['direct_ats']
    });
  };

  // --- Target Roles handlers ---
  const handleAddRole = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = newRole.trim();
    if (!trimmed || !profile) return;
    if (profile.target_roles.some(r => r.toLowerCase().trim() === trimmed.toLowerCase())) {
      setNewRole('');
      return;
    }
    setProfile({
      ...profile,
      target_roles: [...profile.target_roles, trimmed]
    });
    setNewRole('');
  };

  const handleTogglePresetRole = (roleName: string) => {
    if (!profile) return;
    const isSelected = profile.target_roles.some(
      r => r.toLowerCase().trim() === roleName.toLowerCase().trim()
    );
    if (isSelected) {
      setProfile({
        ...profile,
        target_roles: profile.target_roles.filter(
          r => r.toLowerCase().trim() !== roleName.toLowerCase().trim()
        )
      });
    } else {
      setProfile({
        ...profile,
        target_roles: [...profile.target_roles, roleName]
      });
    }
  };

  const isRoleSelected = (roleName: string) => {
    return profile?.target_roles.some(
      r => r.toLowerCase().trim() === roleName.toLowerCase().trim()
    ) || false;
  };

  const handleMoveRole = (index: number, direction: 'up' | 'down') => {
    if (!profile) return;
    const roles = [...profile.target_roles];
    const targetIndex = direction === 'up' ? index - 1 : index + 1;
    if (targetIndex < 0 || targetIndex >= roles.length) return;

    const temp = roles[index];
    roles[index] = roles[targetIndex];
    roles[targetIndex] = temp;

    setProfile({ ...profile, target_roles: roles });
  };

  const handleRemoveRole = (index: number) => {
    if (!profile) return;
    setProfile({
      ...profile,
      target_roles: profile.target_roles.filter((_, i) => i !== index)
    });
  };

  const displayedPresetRoles = selectedRoleCategory === 'All'
    ? Array.from(new Set(PRESET_ROLE_GROUPS.flatMap(g => g.roles)))
    : (PRESET_ROLE_GROUPS.find(g => g.category === selectedRoleCategory)?.roles || []);

  // --- Skills handlers ---
  const handleAddSkill = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!newSkill.trim() || !profile) return;
    const addedSkills = newSkill
      .split(',')
      .map(s => s.trim())
      .filter(s => s.length > 0 && !profile.skills.includes(s));

    if (addedSkills.length > 0) {
      setProfile({
        ...profile,
        skills: [...profile.skills, ...addedSkills]
      });
    }
    setNewSkill('');
  };

  const handleRemoveSkill = (skillToRemove: string) => {
    if (!profile) return;
    setProfile({
      ...profile,
      skills: profile.skills.filter(s => s !== skillToRemove)
    });
  };

  // --- Location handlers ---
  const handleAddLocation = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = newLocation.trim();
    if (!trimmed || !profile) return;
    if (profile.locations.some(l => l.toLowerCase().trim() === trimmed.toLowerCase())) {
      setNewLocation('');
      return;
    }
    setProfile({
      ...profile,
      locations: [...profile.locations, trimmed]
    });
    setNewLocation('');
  };

  const handleRemoveLocation = (index: number) => {
    if (!profile) return;
    setProfile({
      ...profile,
      locations: profile.locations.filter((_, i) => i !== index)
    });
  };

  // --- Board Handlers ---
  const handleAddBoard = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = newBoardCompany.trim().toLowerCase();
    if (!trimmed || !profile) return;

    const exists = profile.tracked_companies.some(
      b => b.provider.toLowerCase() === newBoardProvider.toLowerCase() && b.company.toLowerCase() === trimmed
    );
    if (exists) {
      alert(`The board '${trimmed}' under ${newBoardProvider} is already being tracked.`);
      return;
    }

    setProfile({
      ...profile,
      tracked_companies: [...profile.tracked_companies, { provider: newBoardProvider, company: trimmed }]
    });
    setNewBoardCompany('');
  };

  const handleRemoveBoard = (indexToRemove: number) => {
    if (!profile) return;
    setProfile({
      ...profile,
      tracked_companies: profile.tracked_companies.filter((_, idx) => idx !== indexToRemove)
    });
  };

  const handleResetBoards = () => {
    if (!profile) return;
    if (window.confirm('Reset tracked career boards to the default list of 32 top tech companies?')) {
      setProfile({
        ...profile,
        tracked_companies: [...DEFAULT_BOARDS]
      });
    }
  };

  // --- Template handlers ---
  const handleOpenCreateTemplate = () => {
    setEditingTemplate({
      name: '',
      description: '',
      content: `\\documentclass[10pt,a4paper]{article}
\\usepackage[utf8]{inputenc}
\\usepackage{geometry}
\\geometry{a4paper, margin=0.75in}

\\begin{document}
\\begin{center}
    {\\Large \\textbf{Candidate Name}} \\\\
    email@example.com \\ $|$ \\ +1 (555) 000-0000 \\ $|$ \\ City, Country \\ $|$ \\ linkedin.com/in/candidate
\\end{center}

\\vspace{0.5em}
\\noindent\\textbf{\\large PROFESSIONAL SUMMARY}\\\\
\\noindent Results-driven Software Engineer with demonstrated impact in building resilient scalable systems.

\\vspace{0.8em}
\\noindent\\textbf{\\large TECHNICAL SKILLS}\\\\
\\textbf{Languages}: Python, TypeScript, SQL \\\\
\\textbf{Frameworks}: FastAPI, React, Node.js \\\\
\\textbf{Infrastructure}: Docker, AWS, PostgreSQL, Git

\\vspace{0.8em}
\\noindent\\textbf{\\large SELECTED PROJECTS}\\\\
\\textbf{Scalable Analytics Engine} \\hfill Python, FastAPI, PostgreSQL\\\\
\\begin{itemize}
  \\item Architected high-throughput RESTful endpoints handling 10,000+ daily events with 99.9\\% reliability.
  \\item Reduced database query latency by 45\\% through optimized indexing and caching layers.
\\end{itemize}

\\end{document}`,
      is_default: templates.length === 0
    });
    setTemplateModalOpen(true);
  };

  const handleOpenEditTemplate = async (tmpl: any) => {
    try {
      const full = await api.get(`/templates/${tmpl.id}`);
      setEditingTemplate({
        id: full.id,
        name: full.name,
        description: full.description || '',
        content: full.content || '',
        is_default: full.is_default || false
      });
      setTemplateModalOpen(true);
    } catch (e) {
      alert('Failed to load template content');
    }
  };

  const handleSaveTemplate = async () => {
    if (!editingTemplate || !editingTemplate.name.trim()) {
      alert('Template name is required');
      return;
    }
    setSavingTemplate(true);
    try {
      if (editingTemplate.id) {
        const updated = await api.put(`/templates/${editingTemplate.id}`, {
          name: editingTemplate.name,
          description: editingTemplate.description,
          content: editingTemplate.content,
          is_default: editingTemplate.is_default
        });
        setTemplates(templates.map(t => t.id === updated.id ? updated : (updated.is_default ? { ...t, is_default: false } : t)));
      } else {
        const created = await api.post('/templates', {
          name: editingTemplate.name,
          description: editingTemplate.description,
          content: editingTemplate.content,
          is_default: editingTemplate.is_default
        });
        setTemplates(created.is_default ? [created, ...templates.map(t => ({ ...t, is_default: false }))] : [created, ...templates]);
      }
      setTemplateModalOpen(false);
      setEditingTemplate(null);
      showToast('Template saved successfully!');
    } catch (e: any) {
      alert(`Error saving template: ${e.response?.data?.detail || e.message}`);
    } finally {
      setSavingTemplate(false);
    }
  };

  const handleSetDefaultTemplate = async (id: number) => {
    try {
      await api.post(`/templates/${id}/set-default`);
      setTemplates(templates.map(t => t.id === id ? { ...t, is_default: true } : { ...t, is_default: false }));
      showToast('Default template updated!');
    } catch (e) {
      alert('Failed to set default template');
    }
  };

  const handleUploadTemplate = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];
    
    if (!file.name.endsWith('.tex')) {
      alert('Only .tex files are supported.');
      return;
    }
    
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('name', file.name.replace('.tex', ''));
    formData.append('description', 'Uploaded via UI');
    
    try {
      const newTemplate = await api.post('/templates/upload', formData);
      setTemplates([newTemplate, ...templates]);
      showToast('Template uploaded successfully!');
    } catch (err) {
      console.error(err);
      alert('Error uploading template');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDeleteTemplate = async (id: number) => {
    if (!confirm('Are you sure you want to delete this template?')) return;
    try {
      await api.delete(`/templates/${id}`);
      setTemplates(templates.filter(t => t.id !== id));
      showToast('Template deleted');
    } catch (err) {
      console.error(err);
      alert('Failed to delete template');
    }
  };

  const filteredBoards = useMemo(() => {
    return (profile?.tracked_companies || []).filter(b => {
      if (boardProviderFilter !== 'all' && b.provider !== boardProviderFilter) {
        return false;
      }
      if (!boardSearch.trim()) return true;
      const query = boardSearch.toLowerCase().trim();
      return b.company.toLowerCase().includes(query) || b.provider.toLowerCase().includes(query);
    });
  }, [profile?.tracked_companies, boardProviderFilter, boardSearch]);

  if (loading || !profile) {
    return (
      <div className="space-y-6 max-w-4xl mx-auto py-6">
        <div className="flex justify-between items-center">
          <Skeleton className="h-10 w-48" />
          <Skeleton className="h-10 w-32" />
        </div>
        <Skeleton className="h-12 w-full rounded-2xl" />
        <Skeleton className="h-80 w-full rounded-3xl" />
      </div>
    );
  }

  const tabs: Array<{ id: SettingsTab; label: string; icon: any; count?: number }> = [
    { id: 'roles', label: 'Targeting & Roles', icon: Briefcase, count: profile.target_roles.length },
    { id: 'skills', label: 'Skills & Seniority', icon: Wrench, count: profile.skills.length },
    { id: 'scrapers', label: 'Discovery & Boards', icon: Globe, count: profile.tracked_companies.length },
    { id: 'templates', label: 'LaTeX Templates', icon: FileText, count: templates.length }
  ];

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-20">
      
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-[#1F5C4C] text-white px-5 py-3 rounded-xl shadow-xl flex items-center space-x-3 text-sm font-medium animate-in fade-in slide-in-from-bottom-4 duration-200">
          <CheckCircle2 className="w-5 h-5 text-emerald-300" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Header & Sticky Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-border/60">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-text font-heading">
            System Preferences & Targeting
          </h1>
          <p className="text-xs text-text-muted mt-0.5">
            Configure your target roles, skills, discovery scrapers, and LaTeX resume templates.
          </p>
        </div>

        <Button
          onClick={handleSave}
          disabled={saving}
          className="rounded-xl bg-[#1F5C4C] hover:bg-[#18493c] text-white px-5 py-2.5 text-xs font-semibold shadow-xs hover:shadow-md transition-all duration-200 flex items-center self-start sm:self-auto shrink-0"
        >
          {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
          {saving ? 'Saving Preferences...' : 'Save All Preferences'}
        </Button>
      </div>

      {/* Segmented Tab Bar */}
      <div className="flex items-center space-x-1.5 p-1.5 bg-surface-alt/70 rounded-2xl border border-border/70 overflow-x-auto no-scrollbar">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 py-2.5 px-3.5 rounded-xl text-xs font-semibold flex items-center justify-center space-x-2 transition-all duration-200 shrink-0 ${
                isActive 
                  ? 'bg-surface text-accent shadow-sm border border-border/60' 
                  : 'text-text-muted hover:text-text hover:bg-surface/50'
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? 'text-accent' : 'text-text-muted'}`} />
              <span>{tab.label}</span>
              {typeof tab.count === 'number' && (
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] font-mono ${
                  isActive ? 'bg-accent/10 text-accent font-bold' : 'bg-surface-alt text-text-muted'
                }`}>
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* =========================================================================
          TAB 1: TARGETING & ROLES
          ========================================================================= */}
      {activeTab === 'roles' && (
        <div className="space-y-6 animate-in fade-in duration-200">
          
          {/* Active Target Roles */}
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <div className="flex items-center space-x-2">
                <Briefcase className="w-4 h-4 text-accent" />
                <h2 className="text-base font-bold text-text font-heading">
                  Active Target Roles ({profile.target_roles.length})
                </h2>
              </div>
              <span className="text-[11px] text-text-muted">Equal 100% role-fit score in match matrix</span>
            </div>

            {/* Custom Role Input */}
            <form onSubmit={handleAddRole} className="flex gap-2">
              <input
                type="text"
                value={newRole}
                onChange={(e) => setNewRole(e.target.value)}
                placeholder="Enter custom role title (e.g. Lead Machine Learning Engineer)..."
                className="flex-1 bg-[#FAF8F4]/70 border border-border rounded-xl px-4 py-2.5 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
              />
              <Button type="submit" size="sm" className="rounded-xl text-xs font-semibold px-4">
                <Plus className="w-3.5 h-3.5 mr-1.5" />
                Add Role
              </Button>
            </form>

            {/* Active Reorderable Chips */}
            <div className="space-y-2 pt-1">
              {profile.target_roles.length === 0 ? (
                <div className="p-6 text-center text-xs text-text-muted italic border border-dashed rounded-2xl">
                  No target roles configured. Select below from presets or type a custom role.
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {profile.target_roles.map((role, idx) => (
                    <div 
                      key={role}
                      className="p-3 bg-[#FAF8F4]/80 rounded-xl border border-border flex items-center justify-between group hover:border-accent/40 transition-colors"
                    >
                      <div className="flex items-center space-x-2.5 truncate mr-2">
                        <span className="w-5 h-5 rounded-full bg-accent/10 text-accent flex items-center justify-center text-[10px] font-mono font-bold shrink-0">
                          {idx + 1}
                        </span>
                        <span className="text-xs font-semibold text-text truncate">{role}</span>
                      </div>
                      
                      <div className="flex items-center space-x-1 shrink-0">
                        <button
                          type="button"
                          onClick={() => handleMoveRole(idx, 'up')}
                          disabled={idx === 0}
                          className="p-1 text-text-muted hover:text-text disabled:opacity-30 rounded hover:bg-border/40"
                          title="Move up"
                        >
                          <ArrowUp className="w-3 h-3" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleMoveRole(idx, 'down')}
                          disabled={idx === profile.target_roles.length - 1}
                          className="p-1 text-text-muted hover:text-text disabled:opacity-30 rounded hover:bg-border/40"
                          title="Move down"
                        >
                          <ArrowDown className="w-3 h-3" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRemoveRole(idx)}
                          className="p-1 text-text-muted hover:text-danger rounded hover:bg-danger/10"
                          title="Remove"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Category Preset Quick Selector */}
            <div className="pt-3 border-t border-border/50 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-text-muted">
                  Quick Select by Tech Category
                </span>
                <span className="text-[11px] text-text-muted">Click any role to toggle</span>
              </div>

              {/* Category Pills */}
              <div className="flex items-center gap-1.5 overflow-x-auto pb-1 no-scrollbar text-xs">
                <button
                  type="button"
                  onClick={() => setSelectedRoleCategory('All')}
                  className={`px-3 py-1 rounded-lg font-medium transition-colors shrink-0 ${
                    selectedRoleCategory === 'All'
                      ? 'bg-accent text-white shadow-2xs'
                      : 'bg-surface-alt/70 text-text-muted hover:text-text hover:bg-surface-alt'
                  }`}
                >
                  All ({PRESET_ROLE_GROUPS.flatMap(g => g.roles).length})
                </button>
                {PRESET_ROLE_GROUPS.map((g) => (
                  <button
                    key={g.category}
                    type="button"
                    onClick={() => setSelectedRoleCategory(g.category)}
                    className={`px-3 py-1 rounded-lg font-medium transition-colors shrink-0 ${
                      selectedRoleCategory === g.category
                        ? 'bg-accent text-white shadow-2xs'
                        : 'bg-surface-alt/70 text-text-muted hover:text-text hover:bg-surface-alt'
                    }`}
                  >
                    {g.category}
                  </button>
                ))}
              </div>

              {/* Preset Roles Cloud */}
              <div className="flex flex-wrap gap-1.5 pt-1">
                {displayedPresetRoles.map((r) => {
                  const selected = isRoleSelected(r);
                  return (
                    <button
                      key={r}
                      type="button"
                      onClick={() => handleTogglePresetRole(r)}
                      className={`text-xs px-2.5 py-1 rounded-lg border transition-all duration-150 flex items-center space-x-1.5 ${
                        selected
                          ? 'bg-accent text-white border-accent shadow-2xs'
                          : 'bg-[#FAF8F4] border-border text-text-muted hover:text-text hover:border-accent/40 hover:bg-surface'
                      }`}
                    >
                      {selected ? <Check className="w-3 h-3" /> : <Plus className="w-3 h-3" />}
                      <span>{r}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Locations & Preferences */}
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex items-center space-x-2 pb-3 border-b border-border/50">
              <MapPin className="w-4 h-4 text-accent" />
              <h2 className="text-base font-bold text-text font-heading">
                Target Location Preferences
              </h2>
            </div>

            {/* Location input */}
            <form onSubmit={handleAddLocation} className="flex gap-2">
              <input
                type="text"
                value={newLocation}
                onChange={(e) => setNewLocation(e.target.value)}
                placeholder="Add location (e.g. Bengaluru, Hyderabad, Pune, Mumbai, Remote)..."
                className="flex-1 bg-[#FAF8F4]/70 border border-border rounded-xl px-4 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
              />
              <Button type="submit" size="sm" className="rounded-xl text-xs font-semibold px-4">
                <Plus className="w-3.5 h-3.5 mr-1" />
                Add
              </Button>
            </form>

            {/* Active Locations Chips */}
            <div className="flex flex-wrap gap-1.5">
              {profile.locations.map((loc, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center px-3 py-1 rounded-lg text-xs font-semibold bg-[#FAF8F4] border border-border text-text"
                >
                  <MapPin className="w-3 h-3 mr-1 text-accent" />
                  <span>{loc}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveLocation(idx)}
                    className="ml-2 text-text-muted hover:text-danger"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>

            {/* Quick Hubs */}
            <div className="space-y-1.5 pt-1">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted block">
                Quick Add Top Tech Hubs:
              </span>
              <div className="flex flex-wrap gap-1.5">
                {['Bengaluru', 'Hyderabad', 'Pune', 'Mumbai', 'Delhi NCR', 'Remote', 'India'].map((hub) => {
                  const added = profile.locations.some(l => l.toLowerCase() === hub.toLowerCase());
                  if (added) return null;
                  return (
                    <button
                      key={hub}
                      type="button"
                      onClick={() => setProfile({ ...profile, locations: [...profile.locations, hub] })}
                      className="text-[11px] px-2.5 py-0.5 rounded-md bg-[#FAF8F4] border border-border/70 text-text-muted hover:text-accent hover:border-accent/40 transition-colors"
                    >
                      +{hub}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          TAB 2: SKILLS & SENIORITY
          ========================================================================= */}
      {activeTab === 'skills' && (
        <div className="space-y-6 animate-in fade-in duration-200">
          
          {/* Seniority & Experience Tier */}
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex items-center space-x-2 pb-3 border-b border-border/50">
              <Sliders className="w-4 h-4 text-accent" />
              <h2 className="text-base font-bold text-text font-heading">
                Experience Level & Seniority Tier
              </h2>
            </div>

            {/* 4 Interactive Tier Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
              {[
                { id: 'internship', title: 'Internship', years: '0 Yrs', desc: 'Students & summer co-op programs' },
                { id: 'fresher', title: 'Fresher / Entry', years: '0 - 1 Yr', desc: 'Graduates & early career roles' },
                { id: 'mid', title: 'Associate / Mid', years: '1 - 5 Yrs', desc: 'Independent engineers & ICs' },
                { id: 'high', title: 'Senior / Lead', years: '5+ Yrs', desc: 'Staff, leads & architecture roles' }
              ].map((tier) => {
                const isSelected = profile.experience_level === tier.id;
                return (
                  <div
                    key={tier.id}
                    onClick={() => setProfile({ ...profile, experience_level: tier.id as any })}
                    className={`p-4 rounded-2xl border transition-all duration-200 cursor-pointer ${
                      isSelected 
                        ? 'bg-accent/10 border-accent shadow-2xs ring-1 ring-accent/30' 
                        : 'bg-[#FAF8F4]/80 border-border hover:border-accent/40 hover:bg-surface'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-xs font-bold text-text font-heading">{tier.title}</span>
                      <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-surface border border-border text-text-muted">
                        {tier.years}
                      </span>
                    </div>
                    <p className="text-[11px] text-text-muted leading-snug">{tier.desc}</p>
                  </div>
                );
              })}
            </div>

            {/* Exact Experience Slider */}
            <div className="pt-3 border-t border-border/50 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-text uppercase tracking-wider">
                  Years of Experience: <span className="text-accent text-sm">{profile.experience_years} Years</span>
                </span>
                <span className="text-text-muted font-mono">{profile.experience_years <= 1 ? 'Fresher Tier' : `${profile.experience_years} Yrs Track Record`}</span>
              </div>
              <input
                type="range"
                min="0"
                max="12"
                step="0.5"
                value={profile.experience_years}
                onChange={(e) => setProfile({ ...profile, experience_years: parseFloat(e.target.value) })}
                className="w-full accent-accent h-2 bg-surface-alt rounded-lg cursor-pointer"
              />
            </div>
          </div>

          {/* Core Technical Skills */}
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <div className="flex items-center space-x-2">
                <Wrench className="w-4 h-4 text-accent" />
                <h2 className="text-base font-bold text-text font-heading">
                  Verified Skills ({profile.skills.length})
                </h2>
              </div>
              <span className="text-[11px] text-text-muted">Supports comma-separated paste</span>
            </div>

            {/* Skill Input Form */}
            <form onSubmit={handleAddSkill} className="flex gap-2">
              <input
                type="text"
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
                placeholder="Add skill or comma-separated list (e.g. PyTorch, Docker, PostgreSQL, AWS)..."
                className="flex-1 bg-[#FAF8F4]/70 border border-border rounded-xl px-4 py-2.5 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
              />
              <Button type="submit" size="sm" className="rounded-xl text-xs font-semibold px-4">
                <Plus className="w-3.5 h-3.5 mr-1" />
                Add Skill
              </Button>
            </form>

            {/* Active Skills Tag Cloud */}
            <div className="space-y-1.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted block">
                Active Skill Inventory:
              </span>
              <div className="flex flex-wrap gap-1.5 max-h-56 overflow-y-auto p-3 bg-[#FAF8F4]/70 rounded-2xl border border-border/70">
                {profile.skills.map((skill) => (
                  <span
                    key={skill}
                    className="inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-semibold bg-surface border border-border/80 text-text shadow-2xs group"
                  >
                    <span>{skill}</span>
                    <button
                      type="button"
                      onClick={() => handleRemoveSkill(skill)}
                      className="ml-1.5 text-text-muted hover:text-danger p-0.5 rounded hover:bg-danger/10"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))}
              </div>
            </div>

            {/* Popular Skills Quick Add */}
            <div className="space-y-1.5 pt-2 border-t border-border/50">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted block">
                Quick Add Popular Technologies:
              </span>
              <div className="flex flex-wrap gap-1.5">
                {POPULAR_SKILLS.map((sug) => {
                  const added = profile.skills.some(s => s.toLowerCase() === sug.toLowerCase());
                  if (added) return null;
                  return (
                    <button
                      key={sug}
                      type="button"
                      onClick={() => setProfile({ ...profile, skills: [...profile.skills, sug] })}
                      className="text-[11px] px-2.5 py-1 rounded-lg bg-[#FAF8F4] border border-border/70 text-text-muted hover:text-accent hover:border-accent/40 transition-colors flex items-center space-x-1"
                    >
                      <Plus className="w-2.5 h-2.5" />
                      <span>{sug}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          TAB 3: DISCOVERY ADAPTERS & BOARDS
          ========================================================================= */}
      {activeTab === 'scrapers' && (
        <div className="space-y-6 animate-in fade-in duration-200">
          
          {/* Discovery Adapters */}
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-border/50">
              <div>
                <div className="flex items-center space-x-2">
                  <Globe className="w-4 h-4 text-accent" />
                  <h2 className="text-base font-bold text-text font-heading">
                    Job Discovery Adapters
                  </h2>
                </div>
                <p className="text-xs text-text-muted mt-0.5">
                  Enable or disable scraping channels. Direct ATS scrapers run in parallel with zero API tokens.
                </p>
              </div>

              <div className="flex items-center space-x-2 shrink-0">
                <button
                  type="button"
                  onClick={handleSelectATSOnly}
                  className="px-2.5 py-1 text-[11px] font-semibold rounded-lg border border-border text-text-muted hover:text-text hover:bg-surface-alt transition-colors"
                >
                  ATS Only
                </button>
                <button
                  type="button"
                  onClick={handleSelectAllAdapters}
                  className="px-2.5 py-1 text-[11px] font-semibold rounded-lg border border-accent/40 text-accent bg-accent/5 hover:bg-accent/10 transition-colors"
                >
                  Enable All
                </button>
              </div>
            </div>

            {/* Adapters Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              {AVAILABLE_ADAPTERS.map((adapter) => {
                const isEnabled = (profile.enabled_adapters || []).includes(adapter.id);
                return (
                  <div
                    key={adapter.id}
                    onClick={() => handleToggleAdapter(adapter.id)}
                    className={`p-4 rounded-2xl border transition-all duration-200 cursor-pointer flex flex-col justify-between ${
                      isEnabled 
                        ? 'bg-accent/8 border-accent shadow-2xs' 
                        : 'bg-[#FAF8F4]/80 border-border opacity-70 hover:opacity-100 hover:border-border'
                    }`}
                  >
                    <div>
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-xs font-bold text-text font-heading">{adapter.name}</span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${adapter.badgeColor}`}>
                          {adapter.badge}
                        </span>
                      </div>
                      <p className="text-[11px] text-text-muted leading-relaxed mb-3">
                        {adapter.description}
                      </p>
                    </div>

                    <div className="flex items-center justify-between pt-2 border-t border-border/40 text-[11px]">
                      <span className="text-text-muted font-mono truncate max-w-[180px]">{adapter.actor}</span>
                      <span className={`font-semibold ${isEnabled ? 'text-accent' : 'text-text-muted'}`}>
                        {isEnabled ? '● Active' : '○ Disabled'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Tracked Career Boards */}
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-border/50">
              <div>
                <div className="flex items-center space-x-2">
                  <Building2 className="w-4 h-4 text-accent" />
                  <h2 className="text-base font-bold text-text font-heading">
                    Tracked Career Boards ({profile.tracked_companies.length})
                  </h2>
                </div>
                <p className="text-xs text-text-muted mt-0.5">
                  Direct company career portals scraped every run with zero anti-bot rate limits.
                </p>
              </div>

              <button
                type="button"
                onClick={handleResetBoards}
                className="px-3 py-1.5 text-xs font-semibold rounded-xl border border-border text-text-muted hover:text-text hover:bg-surface-alt flex items-center space-x-1.5 self-start sm:self-auto shrink-0"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Reset to Default 32</span>
              </button>
            </div>

            {/* Add Board Form */}
            <form onSubmit={handleAddBoard} className="flex flex-col sm:flex-row gap-2">
              <select
                value={newBoardProvider}
                onChange={(e) => setNewBoardProvider(e.target.value as any)}
                className="bg-[#FAF8F4]/70 border border-border rounded-xl px-3 py-2 text-xs md:text-sm text-text focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent capitalize"
              >
                <option value="greenhouse">Greenhouse</option>
                <option value="lever">Lever</option>
                <option value="ashby">Ashby</option>
                <option value="smartrecruiters">SmartRecruiters</option>
                <option value="workable">Workable</option>
              </select>

              <input
                type="text"
                value={newBoardCompany}
                onChange={(e) => setNewBoardCompany(e.target.value)}
                placeholder="Company slug (e.g. stripe, openai, databricks)..."
                className="flex-1 bg-[#FAF8F4]/70 border border-border rounded-xl px-4 py-2 text-xs md:text-sm text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent transition-all duration-150"
              />

              <Button type="submit" size="sm" className="rounded-xl text-xs font-semibold px-4">
                <Plus className="w-3.5 h-3.5 mr-1" />
                Add Board
              </Button>
            </form>

            {/* Filter & Search Controls */}
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2.5 pt-2">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 text-text-muted absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={boardSearch}
                  onChange={(e) => setBoardSearch(e.target.value)}
                  placeholder="Filter boards by company name..."
                  className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl pl-8.5 pr-4 py-1.5 text-xs text-text placeholder:text-text-muted/60 focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent"
                />
              </div>

              {/* Provider Filter Chips */}
              <div className="flex items-center gap-1 overflow-x-auto text-[11px] no-scrollbar">
                {['all', 'greenhouse', 'ashby', 'lever'].map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => setBoardProviderFilter(p)}
                    className={`px-2.5 py-1 rounded-lg capitalize font-medium transition-colors shrink-0 ${
                      boardProviderFilter === p 
                        ? 'bg-accent text-white shadow-2xs' 
                        : 'bg-[#FAF8F4] border border-border text-text-muted hover:text-text'
                    }`}
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>

            {/* Boards Compact Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2 max-h-72 overflow-y-auto p-3 bg-[#FAF8F4]/70 rounded-2xl border border-border/70">
              {filteredBoards.map((board, idx) => (
                <div
                  key={`${board.provider}-${board.company}-${idx}`}
                  className="p-2.5 bg-surface rounded-xl border border-border flex items-center justify-between group hover:border-accent/40 transition-colors"
                >
                  <div className="truncate mr-1.5">
                    <span className="text-xs font-bold text-text truncate block">{board.company}</span>
                    <span className="text-[10px] text-text-muted capitalize block">{board.provider}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRemoveBoard(idx)}
                    className="p-1 text-text-muted hover:text-danger rounded hover:bg-danger/10 shrink-0"
                    title="Remove"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          TAB 4: LATEX RESUME TEMPLATES
          ========================================================================= */}
      {activeTab === 'templates' && (
        <div className="space-y-6 animate-in fade-in duration-200">
          
          <div className="bg-surface rounded-3xl border border-border/80 p-6 md:p-7 shadow-2xs space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-border/50">
              <div>
                <div className="flex items-center space-x-2">
                  <FileText className="w-4 h-4 text-accent" />
                  <h2 className="text-base font-bold text-text font-heading">
                    LaTeX Resume Templates ({templates.length})
                  </h2>
                </div>
                <p className="text-xs text-text-muted mt-0.5">
                  The tailoring engine bakes ATS bullet points into your default template to compile vector PDFs.
                </p>
              </div>

              <div className="flex items-center space-x-2 shrink-0">
                <label className="px-3 py-2 rounded-xl border border-border bg-surface text-xs font-semibold text-text hover:bg-surface-alt transition-colors cursor-pointer flex items-center space-x-1.5 shadow-2xs">
                  <Upload className="w-3.5 h-3.5 text-accent" />
                  <span>{uploading ? 'Uploading...' : 'Upload .tex'}</span>
                  <input
                    type="file"
                    accept=".tex"
                    onChange={handleUploadTemplate}
                    disabled={uploading}
                    className="hidden"
                  />
                </label>

                <Button
                  onClick={handleOpenCreateTemplate}
                  size="sm"
                  className="rounded-xl text-xs font-semibold px-3.5"
                >
                  <Plus className="w-3.5 h-3.5 mr-1" />
                  New Template
                </Button>
              </div>
            </div>

            {/* Template Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              {templates.map((tpl) => (
                <div
                  key={tpl.id}
                  className={`p-4 rounded-2xl border transition-all duration-200 flex flex-col justify-between ${
                    tpl.is_default 
                      ? 'bg-accent/8 border-accent shadow-xs' 
                      : 'bg-[#FAF8F4]/80 border-border hover:border-accent/40'
                  }`}
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <FileText className="w-4 h-4 text-accent" />
                        <span className="text-xs font-bold text-text font-heading">{tpl.name}.tex</span>
                      </div>
                      {tpl.is_default ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/20 text-amber-800 border border-amber-500/30">
                          ⭐ Default
                        </span>
                      ) : (
                        <button
                          type="button"
                          onClick={() => handleSetDefaultTemplate(tpl.id)}
                          className="text-[11px] text-accent hover:underline font-semibold"
                        >
                          Make Default
                        </button>
                      )}
                    </div>
                    <p className="text-[11px] text-text-muted leading-snug line-clamp-2">
                      {tpl.description || 'LaTeX template used for high-scoring ATS compilation.'}
                    </p>
                  </div>

                  <div className="flex items-center justify-end space-x-2 pt-3 border-t border-border/40 mt-3">
                    <button
                      type="button"
                      onClick={() => handleOpenEditTemplate(tpl)}
                      className="px-2.5 py-1 text-xs font-semibold rounded-lg bg-surface border border-border text-text hover:bg-surface-alt transition-colors flex items-center space-x-1"
                    >
                      <Edit2 className="w-3 h-3 text-accent" />
                      <span>Edit Source</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteTemplate(tpl.id)}
                      className="p-1.5 text-text-muted hover:text-danger rounded-lg hover:bg-danger/10 transition-colors"
                      title="Delete Template"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          TEMPLATE EDITOR MODAL
          ========================================================================= */}
      {templateModalOpen && editingTemplate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4 animate-in fade-in duration-200">
          <div className="bg-surface rounded-3xl border border-border p-6 md:p-8 max-w-2xl w-full shadow-2xl space-y-4 max-h-[90vh] flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-border/60">
              <h3 className="text-base font-bold text-text font-heading">
                {editingTemplate.id ? 'Edit LaTeX Template' : 'Create LaTeX Template'}
              </h3>
              <button
                type="button"
                onClick={() => setTemplateModalOpen(false)}
                className="text-text-muted hover:text-text p-1 rounded-lg"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 flex-1 overflow-y-auto pr-1">
              <div className="space-y-1">
                <label className="block text-xs font-bold uppercase tracking-wider text-text">
                  Template Name <span className="text-danger">*</span>
                </label>
                <input
                  type="text"
                  value={editingTemplate.name}
                  onChange={(e) => setEditingTemplate({ ...editingTemplate, name: e.target.value })}
                  placeholder="e.g. ModernCV-Engineering"
                  className="w-full bg-[#FAF8F4]/70 border border-border rounded-xl px-3.5 py-2 text-xs md:text-sm text-text focus:outline-none focus:ring-2 focus:ring-accent/20 focus:border-accent"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-bold uppercase tracking-wider text-text">
                  LaTeX Source Code
                </label>
                <textarea
                  rows={14}
                  value={editingTemplate.content}
                  onChange={(e) => setEditingTemplate({ ...editingTemplate, content: e.target.value })}
                  className="w-full bg-[#1C1A17] text-[#FAF8F4] font-mono text-xs rounded-xl p-3.5 border border-[#2B2620] focus:outline-none focus:ring-2 focus:ring-accent/40 resize-y leading-relaxed"
                />
              </div>

              <label className="flex items-center space-x-2 pt-1 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={editingTemplate.is_default}
                  onChange={(e) => setEditingTemplate({ ...editingTemplate, is_default: e.target.checked })}
                  className="rounded text-accent focus:ring-accent accent-accent w-4 h-4"
                />
                <span className="font-semibold text-text">Set as default template for all engine runs</span>
              </label>
            </div>

            <div className="flex justify-end space-x-2.5 pt-3 border-t border-border/60">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setTemplateModalOpen(false)}
                className="rounded-xl text-xs font-semibold"
              >
                Cancel
              </Button>
              <Button
                size="sm"
                onClick={handleSaveTemplate}
                disabled={savingTemplate}
                className="rounded-xl text-xs font-semibold px-4 bg-[#1F5C4C]"
              >
                {savingTemplate && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
                {savingTemplate ? 'Saving...' : 'Save Template'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
