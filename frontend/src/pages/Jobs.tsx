import { useEffect, useState, useMemo, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import {
  RefreshCw,
  AlertCircle,
  Search,
  X,
  Briefcase,
  MoreVertical,
  Trash2,
  Bookmark,
  SlidersHorizontal,
  ChevronRight,
  ChevronLeft,
  Sparkles,
  ExternalLink,
  Check
} from 'lucide-react';
import { Skeleton } from '../components/ui/Skeleton';
import { CompanyLogo } from '../components/CompanyLogo';
import { SourceLogo } from '../components/SourceLogo';
import { toggleJobTracking, subscribeToTracker } from '../services/tracker';

interface JobItem {
  id: number;
  title?: string;
  company?: string;
  location?: string;
  status: string;
  match_score?: number | null;
  application_url?: string | null;
  date_discovered?: string | null;
  is_new?: boolean;
  has_tailored_resume?: boolean;
  source?: string;
}

type TabType = 'TOP_20' | 'LATEST_RUN' | 'ALL';
type StatusFilter = 'Ready' | 'Matched' | 'Analyzed' | 'Tailored' | 'Failed' | 'Disqualified';
type SourceFilter = 'LinkedIn' | 'Naukri' | 'Internshala' | 'Career Site';

const JOBS_FILTER_STORAGE_KEY = 'jobspy_jobs_filter_state';
const JOBS_SCROLL_STORAGE_KEY = 'jobspy_jobs_scroll_top';

interface StoredJobsFilterState {
  activeTab?: TabType;
  searchQuery?: string;
  sortBy?: 'match_desc' | 'match_asc' | 'company' | 'title' | 'id_desc';
  statusFilters?: StatusFilter[];
  sourceFilters?: SourceFilter[];
  freshnessFilter?: boolean;
  currentPage?: number;
}

let inMemoryJobsCache: JobItem[] = [];

const getStoredFilterState = (): StoredJobsFilterState | null => {
  try {
    const raw = sessionStorage.getItem(JOBS_FILTER_STORAGE_KEY);
    if (raw) {
      return JSON.parse(raw);
    }
  } catch (err) {
    console.error('Error reading filter state from sessionStorage:', err);
  }
  return null;
};

export default function Jobs() {
  const navigate = useNavigate();
  const storedFilters = useMemo(() => getStoredFilterState(), []);

  const [jobs, setJobs] = useState<JobItem[]>(inMemoryJobsCache);
  const [loading, setLoading] = useState(inMemoryJobsCache.length === 0);
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [discoverResult, setDiscoverResult] = useState<any>(null);
  const [discoverError, setDiscoverError] = useState<string | null>(null);

  // Category Tabs (Top 20 Matches, Latest Run, and All Jobs)
  const [activeTab, setActiveTab] = useState<TabType>(
    storedFilters?.activeTab && ['TOP_20', 'LATEST_RUN', 'ALL'].includes(storedFilters.activeTab)
      ? storedFilters.activeTab
      : 'TOP_20'
  );

  // Search & Sorting
  const [searchQuery, setSearchQuery] = useState(storedFilters?.searchQuery || '');
  const [sortBy, setSortBy] = useState<'match_desc' | 'match_asc' | 'company' | 'title' | 'id_desc'>(
    storedFilters?.sortBy || 'match_desc'
  );

  // Filters State (Requirement 6)
  const [isFilterOpen, setIsFilterOpen] = useState(false);
  const [statusFilters, setStatusFilters] = useState<Set<StatusFilter>>(
    new Set(storedFilters?.statusFilters || [])
  );
  const [sourceFilters, setSourceFilters] = useState<Set<SourceFilter>>(
    new Set(storedFilters?.sourceFilters || [])
  );
  const [freshnessFilter, setFreshnessFilter] = useState<boolean>(
    Boolean(storedFilters?.freshnessFilter)
  );
  const filterPopoverRef = useRef<HTMLDivElement>(null);

  // Tracked Jobs (Requirement 5)
  const [trackedIds, setTrackedIds] = useState<Set<number>>(new Set());
  const [deletingJobIds, setDeletingJobIds] = useState<Set<number>>(new Set());
  const [openActionMenuId, setOpenActionMenuId] = useState<number | null>(null);

  // Pagination
  const [currentPage, setCurrentPage] = useState<number>(
    typeof storedFilters?.currentPage === 'number' && storedFilters.currentPage > 0
      ? storedFilters.currentPage
      : 1
  );
  const pageSize = 20;

  // Persist filter & pagination state on change
  useEffect(() => {
    try {
      const stateToSave: StoredJobsFilterState = {
        activeTab,
        searchQuery,
        sortBy,
        statusFilters: Array.from(statusFilters),
        sourceFilters: Array.from(sourceFilters),
        freshnessFilter,
        currentPage,
      };
      sessionStorage.setItem(JOBS_FILTER_STORAGE_KEY, JSON.stringify(stateToSave));
    } catch (err) {
      console.error('Error saving filter state to sessionStorage:', err);
    }
  }, [activeTab, searchQuery, sortBy, statusFilters, sourceFilters, freshnessFilter, currentPage]);

  // Save scroll position when navigating away / unmounting
  useEffect(() => {
    return () => {
      const scrollContainer = document.querySelector('main > div.overflow-y-auto');
      if (scrollContainer) {
        sessionStorage.setItem(JOBS_SCROLL_STORAGE_KEY, String(scrollContainer.scrollTop));
      }
    };
  }, []);

  // Restore scroll position after jobs are rendered
  useEffect(() => {
    if (!loading && jobs.length > 0) {
      const savedScroll = sessionStorage.getItem(JOBS_SCROLL_STORAGE_KEY);
      if (savedScroll) {
        const scrollY = parseInt(savedScroll, 10);
        if (!isNaN(scrollY) && scrollY > 0) {
          requestAnimationFrame(() => {
            const scrollContainer = document.querySelector('main > div.overflow-y-auto');
            if (scrollContainer) {
              scrollContainer.scrollTo({ top: scrollY, behavior: 'instant' as ScrollBehavior });
            }
          });
        }
      }
    }
  }, [loading, jobs.length]);

  const navigateToJob = (targetUrl: string) => {
    const scrollContainer = document.querySelector('main > div.overflow-y-auto');
    if (scrollContainer) {
      sessionStorage.setItem(JOBS_SCROLL_STORAGE_KEY, String(scrollContainer.scrollTop));
    }
    navigate(targetUrl, { state: { from: 'jobs' } });
  };

  // Sync tracked jobs with localStorage reactive service
  const refreshTrackedIds = () => {
    try {
      const stored = localStorage.getItem('jobspy_tracked_jobs');
      if (stored) {
        const parsed = JSON.parse(stored);
        setTrackedIds(new Set(Object.keys(parsed).map(Number)));
      } else {
        setTrackedIds(new Set());
      }
    } catch {
      setTrackedIds(new Set());
    }
  };

  useEffect(() => {
    refreshTrackedIds();
    const unsubscribe = subscribeToTracker(() => {
      refreshTrackedIds();
    });
    return unsubscribe;
  }, []);

  // Close menus on outside click
  useEffect(() => {
    const handleGlobalClick = (e: MouseEvent) => {
      if (filterPopoverRef.current && !filterPopoverRef.current.contains(e.target as Node)) {
        setIsFilterOpen(false);
      }
      setOpenActionMenuId(null);
    };
    window.addEventListener('click', handleGlobalClick);
    return () => window.removeEventListener('click', handleGlobalClick);
  }, []);

  const fetchJobs = async () => {
    try {
      const data = await api.get('/jobs');
      inMemoryJobsCache = data || [];
      setJobs(inMemoryJobsCache);
    } catch (e) {
      console.error('Failed to fetch jobs:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleDiscover = async () => {
    setIsDiscovering(true);
    setDiscoverError(null);
    setDiscoverResult(null);
    try {
      const data = await api.post('/jobs/discover');
      setDiscoverResult(data);
      await fetchJobs();
    } catch (e: any) {
      console.error(e);
      setDiscoverError(e.response?.data?.detail || 'An error occurred during job discovery.');
    } finally {
      setIsDiscovering(false);
    }
  };

  const handleToggleTrack = (jobId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    toggleJobTracking(jobId);
    refreshTrackedIds();
  };

  const handleDeleteJob = async (id: number) => {
    setDeletingJobIds((prev) => new Set(prev).add(id));
    setOpenActionMenuId(null);

    setTimeout(async () => {
      try {
        await api.delete(`/jobs/${id}`);
        inMemoryJobsCache = inMemoryJobsCache.filter((j) => j.id !== id);
        setJobs(inMemoryJobsCache);
      } catch (err) {
        console.error('Failed to delete job:', err);
        alert('Failed to delete job.');
        setDeletingJobIds((prev) => {
          const next = new Set(prev);
          next.delete(id);
          return next;
        });
      }
    }, 400);
  };

  // Helper to determine single correct status (Requirement 3)
  const getSingleStatus = (job: JobItem): { label: string; bg: string; text: string; border: string } => {
    const s = (job.status || '').toUpperCase();
    if (s === 'DISQUALIFIED') {
      return { label: 'Disqualified', bg: 'bg-[#F5F5F4]', text: 'text-[#78716C]', border: 'border-[#E7E5E4]' };
    }
    if (s === 'FAILED') {
      return { label: 'Failed', bg: 'bg-[#FEF2F2]', text: 'text-[#991B1B]', border: 'border-[#FECACA]' };
    }
    if (job.has_tailored_resume || s === 'TAILORED') {
      return { label: 'Tailored', bg: 'bg-[#F3E8FF]', text: 'text-[#6B21A8]', border: 'border-[#E9D5FF]' };
    }
    if (s === 'READY') {
      return { label: 'Ready', bg: 'bg-[#EAF5EC]', text: 'text-[#137333]', border: 'border-[#CCE7D2]' };
    }
    if (s === 'ANALYZED') {
      return { label: 'Analyzed', bg: 'bg-[#E6F4EA]', text: 'text-[#137333]', border: 'border-[#CEEAD6]' };
    }
    if (s === 'MATCHED') {
      return { label: 'Matched', bg: 'bg-[#EBF5FB]', text: 'text-[#2471A3]', border: 'border-[#D4E6F1]' };
    }
    return { label: 'New', bg: 'bg-[#FAF9F6]', text: 'text-[#78716C]', border: 'border-[#EBE8E1]' };
  };

  // Map job source to filter categories
  const matchesSource = (jobSource: string | undefined, selected: Set<SourceFilter>): boolean => {
    if (selected.size === 0) return true;
    if (!jobSource) return false;
    const s = jobSource.toLowerCase();
    for (const filter of selected) {
      if (filter === 'LinkedIn' && s.includes('linkedin')) return true;
      if (filter === 'Naukri' && s.includes('naukri')) return true;
      if (filter === 'Internshala' && s.includes('internshala')) return true;
      if (filter === 'Career Site' && (s.includes('fantastic') || s.includes('direct') || s.includes('career') || s.includes('greenhouse') || s.includes('lever'))) return true;
    }
    return false;
  };

  // Filter count for badge
  const activeFilterCount = statusFilters.size + sourceFilters.size + (freshnessFilter ? 1 : 0);

  const clearAllFilters = () => {
    setStatusFilters(new Set());
    setSourceFilters(new Set());
    setFreshnessFilter(false);
    setCurrentPage(1);
  };

  // Filtered & Sorted Jobs
  const filteredJobs = useMemo(() => {
    const list = jobs.filter((job) => {
      // 1. Tab Filtering
      if (activeTab === 'TOP_20') {
        if (job.status === 'DISQUALIFIED') return false;
        if ((job.match_score || 0) <= 0 && !job.has_tailored_resume) return false;
      } else if (activeTab === 'LATEST_RUN') {
        if (!job.is_new) return false;
      }

      // 2. Search Filter
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase().trim();
        const matchCompany = (job.company || '').toLowerCase().includes(q);
        const matchTitle = (job.title || '').toLowerCase().includes(q);
        const matchLoc = (job.location || '').toLowerCase().includes(q);
        if (!matchCompany && !matchTitle && !matchLoc) return false;
      }

      // 3. Status Filters (Requirement 6)
      if (statusFilters.size > 0) {
        const singleStatus = getSingleStatus(job).label as StatusFilter;
        if (!statusFilters.has(singleStatus)) {
          return false;
        }
      }

      // 4. Source Filters (Requirement 6)
      if (sourceFilters.size > 0 && !matchesSource(job.source, sourceFilters)) {
        return false;
      }

      // 5. Freshness Filter
      if (freshnessFilter && !job.is_new) {
        return false;
      }

      return true;
    });

    // Sorting
    list.sort((a, b) => {
      if (sortBy === 'match_desc' || activeTab === 'TOP_20') {
        return (b.match_score ?? -1) - (a.match_score ?? -1);
      }
      if (sortBy === 'match_asc') {
        return (a.match_score ?? 999) - (b.match_score ?? 999);
      }
      if (sortBy === 'company') {
        return (a.company || '').localeCompare(b.company || '');
      }
      if (sortBy === 'title') {
        return (a.title || '').localeCompare(b.title || '');
      }
      if (sortBy === 'id_desc') {
        return b.id - a.id;
      }
      return 0;
    });

    return activeTab === 'TOP_20' ? list.slice(0, 20) : list;
  }, [jobs, activeTab, searchQuery, sortBy, statusFilters, sourceFilters, freshnessFilter]);

  // Counts for tabs
  const top20Count = useMemo(() => {
    const eligible = jobs.filter(j => j.status !== 'DISQUALIFIED' && (j.match_score || 0) > 0);
    return Math.min(20, eligible.length);
  }, [jobs]);

  const latestRunCount = useMemo(() => {
    return jobs.filter(j => Boolean(j.is_new)).length;
  }, [jobs]);

  const allJobsCount = jobs.length;

  // Pagination
  const totalPages = Math.max(1, Math.ceil(filteredJobs.length / pageSize));

  useEffect(() => {
    if (!loading && totalPages > 0 && currentPage > totalPages) {
      setCurrentPage(1);
    }
  }, [loading, totalPages, currentPage]);

  const paginatedJobs = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return filteredJobs.slice(start, start + pageSize);
  }, [filteredJobs, currentPage, pageSize]);

  if (loading) {
    return (
      <div className="space-y-6 max-w-6xl mx-auto pb-16">
        <div className="flex justify-between items-center">
          <Skeleton className="h-10 w-48 rounded-xl" />
          <Skeleton className="h-10 w-36 rounded-xl" />
        </div>
        <Skeleton className="h-14 w-full rounded-2xl" />
        <div className="bg-white rounded-2xl border border-[#EBE8E1] p-6 space-y-4">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="flex justify-between items-center py-3 border-b border-[#F0EBE1]">
              <Skeleton className="h-6 w-32 rounded-lg" />
              <Skeleton className="h-6 w-64 rounded-lg" />
              <Skeleton className="h-6 w-28 rounded-lg" />
              <Skeleton className="h-6 w-16 rounded-lg" />
              <Skeleton className="h-6 w-24 rounded-full" />
              <Skeleton className="h-7 w-28 rounded-xl" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-20">
      {/* 1. Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-text">Jobs</h1>
          <p className="text-xs sm:text-sm text-text-muted mt-0.5">
            Discover and track job opportunities with tailored match scores.
          </p>
        </div>
        <button
          type="button"
          onClick={handleDiscover}
          disabled={isDiscovering}
          className="inline-flex items-center justify-center gap-2 bg-[#205244] hover:bg-[#183E34] text-white text-xs font-semibold px-4 py-2.5 rounded-xl shadow-xs transition-all active:scale-[0.98] cursor-pointer disabled:opacity-70 self-start sm:self-auto"
        >
          {isDiscovering ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <span className="text-base font-bold leading-none">+</span>
          )}
          <span>{isDiscovering ? 'Discovering...' : 'Fetch New Jobs'}</span>
        </button>
      </div>

      {/* Discovery Alert Banners */}
      {discoverError && (
        <div className="bg-danger/10 border border-danger/30 text-danger p-4 rounded-xl flex items-start text-xs sm:text-sm animate-in fade-in">
          <AlertCircle className="w-4 h-4 mr-2.5 mt-0.5 flex-shrink-0" />
          <p>{discoverError}</p>
        </div>
      )}

      {discoverResult && (
        <div className="bg-success/10 border border-success/30 text-success p-4 rounded-xl text-xs sm:text-sm animate-in fade-in flex items-center justify-between">
          <div>
            <span className="font-bold">Discovery Complete: </span>
            <span>Fetched {discoverResult.fetched} jobs ({discoverResult.new_jobs} new, {discoverResult.updated_jobs} updated).</span>
          </div>
          <button onClick={() => setDiscoverResult(null)} className="text-success hover:opacity-80 p-1">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* 2. Controls Bar: Tabs on Left, Search & Filters on Right */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        {/* Tabs: Top 20 Matches, Latest Run, All Jobs */}
        <div className="bg-[#EFECE6]/80 p-1 rounded-xl border border-[#E5E2DC] flex items-center gap-1 self-start">
          <button
            type="button"
            onClick={() => {
              setActiveTab('TOP_20');
              setCurrentPage(1);
            }}
            className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 cursor-pointer flex items-center gap-2 ${activeTab === 'TOP_20'
                ? 'bg-white text-[#205244] shadow-xs border border-[#E5E2DC]'
                : 'text-text-muted hover:text-text hover:bg-white/60'
              }`}
          >
            <span>Top 20 Matches</span>
            <span
              className={`text-[10px] px-1.5 py-0.5 rounded-full font-bold ${activeTab === 'TOP_20' ? 'bg-[#EAF5EC] text-[#205244]' : 'bg-[#E5E2DC]/80 text-[#78716C]'
                }`}
            >
              {top20Count}
            </span>
          </button>

          <button
            type="button"
            onClick={() => {
              setActiveTab('LATEST_RUN');
              setCurrentPage(1);
            }}
            className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 cursor-pointer flex items-center gap-2 ${activeTab === 'LATEST_RUN'
                ? 'bg-white text-[#205244] shadow-xs border border-[#E5E2DC]'
                : 'text-text-muted hover:text-text hover:bg-white/60'
              }`}
          >
            <span>Latest Run</span>
            <span
              className={`text-[10px] px-1.5 py-0.5 rounded-full font-bold ${activeTab === 'LATEST_RUN' ? 'bg-[#EAF5EC] text-[#205244]' : 'bg-[#E5E2DC]/80 text-[#78716C]'
                }`}
            >
              {latestRunCount}
            </span>
          </button>

          <button
            type="button"
            onClick={() => {
              setActiveTab('ALL');
              setCurrentPage(1);
            }}
            className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 cursor-pointer flex items-center gap-2 ${activeTab === 'ALL'
                ? 'bg-white text-[#205244] shadow-xs border border-[#E5E2DC]'
                : 'text-text-muted hover:text-text hover:bg-white/60'
              }`}
          >
            <span>All Jobs</span>
            <span
              className={`text-[10px] px-1.5 py-0.5 rounded-full font-bold ${activeTab === 'ALL' ? 'bg-[#EAF5EC] text-[#205244]' : 'bg-[#E5E2DC]/80 text-[#78716C]'
                }`}
            >
              {allJobsCount}
            </span>
          </button>
        </div>

        {/* Search & Filters (Requirement 6) */}
        <div className="flex items-center gap-2.5 flex-1 md:justify-end">
          {/* Search Input */}
          <div className="relative flex-1 sm:w-72 sm:flex-none">
            <Search className="w-3.5 h-3.5 text-[#8C8174] absolute left-3 top-3 pointer-events-none" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setCurrentPage(1);
              }}
              placeholder="Search company, role, or location..."
              className="w-full pl-8 pr-7 py-2 text-xs bg-white border border-[#E5E2DC] rounded-xl text-text placeholder:text-[#8C8174]/70 focus:outline-none focus:ring-1 focus:ring-[#205244] shadow-2xs transition-all"
            />
            {searchQuery && (
              <button
                onClick={() => {
                  setSearchQuery('');
                  setCurrentPage(1);
                }}
                className="absolute right-2.5 top-2.5 text-[#8C8174] hover:text-text cursor-pointer p-0.5"
              >
                <X className="w-3 h-3" />
              </button>
            )}
          </div>

          {/* Filter Popover Dropdown (Requirement 2 & 6) */}
          <div className="relative" ref={filterPopoverRef}>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setIsFilterOpen(!isFilterOpen);
              }}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-xl border transition-all cursor-pointer shadow-2xs ${activeFilterCount > 0 || isFilterOpen
                  ? 'bg-[#205244] text-white border-[#205244]'
                  : 'bg-white text-text border-[#E5E2DC] hover:bg-[#FAF9F6]'
                }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span>Filters</span>
              {activeFilterCount > 0 && (
                <span className="w-4 h-4 rounded-full bg-white text-[#205244] text-[10px] font-bold flex items-center justify-center ml-0.5">
                  {activeFilterCount}
                </span>
              )}
            </button>

            {/* Filter Dropdown Modal / Popover */}
            {isFilterOpen && (
              <div
                onClick={(e) => e.stopPropagation()}
                className="absolute right-0 top-full mt-2 w-80 sm:w-96 bg-white rounded-2xl shadow-xl border border-[#E5E2DC] p-5 z-50 animate-in fade-in zoom-in-95 duration-150 space-y-4 text-left"
              >
                <div className="flex items-center justify-between pb-3 border-b border-[#F0EBE1]">
                  <div className="flex items-center gap-2">
                    <SlidersHorizontal className="w-4 h-4 text-[#205244]" />
                    <span className="font-bold text-sm text-text">Filter Jobs</span>
                  </div>
                  {activeFilterCount > 0 && (
                    <button
                      onClick={clearAllFilters}
                      className="text-xs text-[#205244] font-semibold hover:underline cursor-pointer"
                    >
                      Reset all
                    </button>
                  )}
                </div>

                {/* 1. Status Filter */}
                <div className="space-y-2">
                  <span className="text-xs font-bold text-[#8C867D] uppercase tracking-wider">Status</span>
                  <div className="grid grid-cols-2 gap-1.5">
                    {(['Ready', 'Matched', 'Analyzed', 'Tailored', 'Failed', 'Disqualified'] as StatusFilter[]).map(
                      (st) => {
                        const isSelected = statusFilters.has(st);
                        return (
                          <button
                            key={st}
                            type="button"
                            onClick={() => {
                              setStatusFilters((prev) => {
                                const next = new Set(prev);
                                if (next.has(st)) next.delete(st);
                                else next.add(st);
                                return next;
                              });
                              setCurrentPage(1);
                            }}
                            className={`px-3 py-1.5 rounded-lg text-xs font-medium border text-left flex items-center justify-between transition-colors cursor-pointer ${isSelected
                                ? 'bg-[#EAF5EC] border-[#CCE7D2] text-[#137333]'
                                : 'bg-[#FAF9F6] border-[#EBE8E1] text-[#3D3A34] hover:bg-white'
                              }`}
                          >
                            <span>{st}</span>
                            {isSelected && <Check className="w-3 h-3 text-[#137333]" />}
                          </button>
                        );
                      }
                    )}
                  </div>
                </div>

                {/* 2. Source Filter with Brand Logos (Requirement 2 & 6) */}
                <div className="space-y-2">
                  <span className="text-xs font-bold text-[#8C867D] uppercase tracking-wider">Source</span>
                  <div className="grid grid-cols-2 gap-2">
                    {(['LinkedIn', 'Naukri', 'Internshala', 'Career Site'] as SourceFilter[]).map((src) => {
                      const isSelected = sourceFilters.has(src);
                      return (
                        <button
                          key={src}
                          type="button"
                          onClick={() => {
                            setSourceFilters((prev) => {
                              const next = new Set(prev);
                              if (next.has(src)) next.delete(src);
                              else next.add(src);
                              return next;
                            });
                            setCurrentPage(1);
                          }}
                          className={`px-3 py-2 rounded-xl text-xs font-medium border flex items-center gap-2.5 transition-all cursor-pointer ${isSelected
                              ? 'bg-[#EBF5FB] border-[#2471A3]/30 text-[#1E40AF] shadow-2xs'
                              : 'bg-[#FAF9F6] border-[#EBE8E1] text-[#3D3A34] hover:bg-white'
                            }`}
                        >
                          <SourceLogo source={src} size={20} />
                          <span className="truncate">{src}</span>
                          {isSelected && <Check className="w-3.5 h-3.5 ml-auto text-[#2471A3]" />}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* 3. Freshness Filter (Requirement 6) */}
                <div className="pt-2 border-t border-[#F0EBE1]">
                  <button
                    type="button"
                    onClick={() => {
                      setFreshnessFilter(!freshnessFilter);
                      setCurrentPage(1);
                    }}
                    className={`w-full px-3.5 py-2.5 rounded-xl text-xs font-semibold border flex items-center justify-between transition-colors cursor-pointer ${freshnessFilter
                        ? 'bg-[#EAF5EC] border-[#CCE7D2] text-[#137333]'
                        : 'bg-[#FAF9F6] border-[#EBE8E1] text-[#3D3A34] hover:bg-white'
                      }`}
                  >
                    <div className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-[#137333]" />
                      <span>New in last run</span>
                    </div>
                    {freshnessFilter && <Check className="w-3.5 h-3.5 text-[#137333]" />}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Active Filter Chips */}
      {activeFilterCount > 0 && (
        <div className="flex items-center gap-2 flex-wrap text-xs animate-in fade-in">
          <span className="text-[#8C867D] font-medium">Active filters:</span>
          {Array.from(statusFilters).map((st) => (
            <span
              key={st}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white border border-[#E5E2DC] text-[#3D3A34] font-medium shadow-2xs"
            >
              <span>{st}</span>
              <button
                onClick={() => {
                  setStatusFilters((prev) => {
                    const next = new Set(prev);
                    next.delete(st);
                    return next;
                  });
                }}
                className="hover:text-red-600"
              >
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}

          {Array.from(sourceFilters).map((src) => (
            <span
              key={src}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white border border-[#E5E2DC] text-[#3D3A34] font-medium shadow-2xs"
            >
              <SourceLogo source={src} size={14} />
              <span>{src}</span>
              <button
                onClick={() => {
                  setSourceFilters((prev) => {
                    const next = new Set(prev);
                    next.delete(src);
                    return next;
                  });
                }}
                className="hover:text-red-600"
              >
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}

          {freshnessFilter && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#EAF5EC] border border-[#CCE7D2] text-[#137333] font-medium shadow-2xs">
              <Sparkles className="w-3 h-3" />
              <span>New in last run</span>
              <button onClick={() => setFreshnessFilter(false)} className="hover:text-red-600">
                <X className="w-3 h-3" />
              </button>
            </span>
          )}

          <button
            onClick={clearAllFilters}
            className="text-xs text-[#205244] font-bold hover:underline cursor-pointer ml-1"
          >
            Clear all
          </button>
        </div>
      )}

      {/* 3. Main Jobs Table (Matches user's screenshot) */}
      <div className="bg-white rounded-2xl border border-[#EBE8E1] shadow-xs overflow-hidden transition-all">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#F0EBE1] bg-[#FAF9F6] text-xs font-bold text-[#8C867D] uppercase tracking-wider">
                <th className="px-6 py-4">Company</th>
                <th className="px-6 py-4">Role</th>
                <th className="px-6 py-4">Location</th>
                <th
                  className="px-6 py-4 cursor-pointer hover:text-text select-none transition-colors"
                  onClick={() => setSortBy((prev) => (prev === 'match_desc' ? 'match_asc' : 'match_desc'))}
                  title="Click to sort by match score"
                >
                  Match {sortBy === 'match_asc' ? '↑' : '↓'}
                </th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Next Action</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F0EBE1] text-sm">
              {paginatedJobs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-6 py-16 text-center text-text-muted">
                    <Briefcase className="w-10 h-10 mx-auto mb-2 text-[#8C867D]/40" />
                    <p className="font-bold text-sm text-text">No jobs found</p>
                    <p className="text-xs text-[#8C867D] mt-1">
                      {searchQuery || activeFilterCount > 0
                        ? 'Try clearing your filters or search keywords.'
                        : activeTab === 'LATEST_RUN'
                        ? 'No new jobs discovered in the latest run. Run a search from the dashboard to discover fresh jobs.'
                        : 'No jobs are currently available in this category.'}
                    </p>
                  </td>
                </tr>
              ) : (
                paginatedJobs.map((job, idx) => {
                  const isTracked = trackedIds.has(job.id);
                  const isDeleting = deletingJobIds.has(job.id);
                  const isMenuOpen = openActionMenuId === job.id;
                  const showUpwards = idx >= paginatedJobs.length - 2 && paginatedJobs.length > 2;
                  const singleStatus = getSingleStatus(job);

                  return (
                    <tr
                      key={job.id}
                      onClick={() => navigateToJob(`/jobs/${job.id}`)}
                      className={`cursor-pointer transition-colors duration-150 ${isDeleting
                          ? 'animate-vanish'
                          : isTracked
                            ? 'bg-[#FBFDFB] hover:bg-[#F4F9F6]'
                            : 'hover:bg-[#FAF9F6]'
                        }`}
                    >
                      {/* 1. Company (Logo + Name) */}
                      <td className="px-6 py-4 max-w-[200px] sm:max-w-[220px]">
                        <div className="flex items-start gap-3">
                          <div className="mt-0.5 flex-shrink-0">
                            <CompanyLogo company={job.company} size={28} />
                          </div>
                          <span
                            className="font-bold text-text text-sm leading-snug break-words line-clamp-2"
                            title={job.company || 'Unknown'}
                          >
                            {job.company || 'Unknown'}
                          </span>
                        </div>
                      </td>

                      {/* 2. Role (Requirement 2: removed source badge for clean minimal look) */}
                      <td className="px-6 py-4 font-semibold text-text/90 max-w-[220px] sm:max-w-[260px]">
                        <div className="flex items-start gap-2">
                          <span
                            className="line-clamp-2 leading-snug break-words"
                            title={job.title || 'Untitled Role'}
                          >
                            {job.title || 'Untitled Role'}
                          </span>
                          {job.is_new && (
                            <span className="w-2 h-2 rounded-full bg-[#137333] flex-shrink-0 mt-1" title="New job" />
                          )}
                        </div>
                      </td>

                      {/* 3. Location */}
                      <td className="px-6 py-4 text-[#78716C] text-xs font-medium max-w-[170px] sm:max-w-[200px]">
                        <span
                          className="line-clamp-2 leading-relaxed break-words block"
                          title={job.location || 'Multiple locations'}
                        >
                          {job.location || 'Multiple locations'}
                        </span>
                      </td>

                      {/* 4. Match Score (Bold Dark Green in Image) */}
                      <td className="px-6 py-4 whitespace-nowrap">
                        {job.match_score != null ? (
                          <span className="text-[#137333] font-bold text-sm tracking-tight">
                            {job.match_score.toFixed(1)}%
                          </span>
                        ) : (
                          <span className="text-[#8C867D] text-xs">—</span>
                        )}
                      </td>

                      {/* 5. Status (Requirement 3: Exactly ONE correct badge) */}
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${singleStatus.bg} ${singleStatus.text} ${singleStatus.border}`}
                        >
                          {singleStatus.label}
                        </span>
                      </td>

                      {/* 6. Next Action Button (Requirement 4) */}
                      <td className="px-6 py-4 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                        {job.has_tailored_resume || singleStatus.label === 'Tailored' ? (
                          <button
                            type="button"
                            onClick={() => navigateToJob(`/jobs/${job.id}?tab=tailored`)}
                            className="bg-[#205244] hover:bg-[#183E34] text-white text-xs font-semibold px-4 py-1.5 rounded-xl shadow-xs transition-all active:scale-95 cursor-pointer whitespace-nowrap"
                            title="Resume already tailored — Click to view live PDF preview"
                          >
                            View Resume
                          </button>
                        ) : singleStatus.label === 'Ready' || singleStatus.label === 'Analyzed' ? (
                          <button
                            type="button"
                            onClick={() => navigateToJob(`/jobs/${job.id}?tab=tailored`)}
                            className="bg-[#205244] hover:bg-[#183E34] text-white text-xs font-semibold px-4 py-1.5 rounded-xl shadow-xs transition-all active:scale-95 cursor-pointer whitespace-nowrap"
                            title="Job analyzed & ready — Click to generate tailored resume"
                          >
                            Tailor Resume
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => navigateToJob(`/jobs/${job.id}`)}
                            className="bg-[#FAF5EC] hover:bg-[#EFE8DD] text-[#3D3A34] text-xs font-semibold px-4 py-1.5 rounded-xl border border-[#E5E2DC] shadow-2xs transition-all active:scale-95 cursor-pointer whitespace-nowrap"
                            title="View complete job description and match breakdown"
                          >
                            View Details
                          </button>
                        )}
                      </td>

                      {/* 7. Actions (Requirement 5: Bookmark for Tracker + Three Dots Menu) */}
                      <td className="px-6 py-4 whitespace-nowrap text-right" onClick={(e) => e.stopPropagation()}>
                        <div className="inline-flex items-center justify-end gap-2">
                          {/* Bookmark Icon -> Adds to Tracker */}
                          <button
                            type="button"
                            onClick={(e) => handleToggleTrack(job.id, e)}
                            className={`p-1.5 rounded-lg transition-all duration-150 cursor-pointer group/bm ${isTracked
                                ? 'text-[#205244] bg-[#EAF5EC]'
                                : 'text-[#A8A197] hover:text-[#205244] hover:bg-[#FAF9F6]'
                              }`}
                            title={isTracked ? 'Tracked in Application Tracker (Click to remove)' : 'Add to Tracker'}
                          >
                            <Bookmark
                              className={`w-4 h-4 transition-transform duration-150 group-hover/bm:scale-110 ${isTracked ? 'text-[#205244] fill-[#205244]' : 'text-[#A8A197]'
                                }`}
                            />
                          </button>

                          {/* Secondary Menu (⋮) */}
                          <div className="relative">
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                setOpenActionMenuId(isMenuOpen ? null : job.id);
                              }}
                              className={`p-1.5 rounded-lg transition-colors cursor-pointer ${isMenuOpen ? 'text-text bg-[#FAF9F6]' : 'text-[#A19A91] hover:text-text hover:bg-[#FAF9F6]'
                                }`}
                              title="More options"
                            >
                              <MoreVertical className="w-4 h-4" />
                            </button>

                            {isMenuOpen && (
                              <div
                                onClick={(e) => e.stopPropagation()}
                                className={`absolute right-0 ${showUpwards ? 'bottom-full mb-1.5' : 'top-full mt-1.5'
                                  } w-40 bg-white rounded-xl shadow-lg border border-[#E5E2DC] py-1 z-50 animate-in fade-in zoom-in-95 duration-150 text-left`}
                              >
                                {job.application_url && (
                                  <a
                                    href={job.application_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="w-full text-left px-3 py-2 text-xs font-medium text-text hover:bg-[#FAF9F6] flex items-center gap-2 cursor-pointer transition-colors"
                                  >
                                    <ExternalLink className="w-3.5 h-3.5 text-[#78716C]" />
                                    <span>External Post</span>
                                  </a>
                                )}
                                <button
                                  type="button"
                                  onClick={() => handleDeleteJob(job.id)}
                                  className="w-full text-left px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 flex items-center gap-2 cursor-pointer transition-colors"
                                >
                                  <Trash2 className="w-3.5 h-3.5 text-red-600" />
                                  <span>Delete Job</span>
                                </button>
                              </div>
                            )}
                          </div>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        {totalPages > 1 && (
          <div className="bg-[#FAF9F6] border-t border-[#EBE8E1] px-6 py-3 flex items-center justify-between text-xs text-[#8C867D]">
            <span>
              Showing {Math.min(filteredJobs.length, (currentPage - 1) * pageSize + 1)}–
              {Math.min(filteredJobs.length, currentPage * pageSize)} of {filteredJobs.length} jobs
            </span>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="p-1 rounded-md hover:bg-white text-text disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="px-2 font-bold text-text">
                {currentPage} / {totalPages}
              </span>
              <button
                type="button"
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                disabled={currentPage === totalPages}
                className="p-1 rounded-md hover:bg-white text-text disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
