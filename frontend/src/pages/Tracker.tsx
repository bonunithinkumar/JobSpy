import { useEffect, useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, API_BASE } from '../api/client';
import {
  Bookmark,
  Search,
  X,
  ExternalLink,
  Download,
  Sparkles,
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Clock,
  Send,
  Trophy,
  MessageSquare
} from 'lucide-react';
import { Skeleton } from '../components/ui/Skeleton';
import { CompanyLogo } from '../components/CompanyLogo';
import {
  getTrackedJobs,
  toggleJobTracking,
  updateTrackedJob,
  subscribeToTracker,
  type TrackingStage,
  type TrackedJobData
} from '../services/tracker';

interface JobItem {
  id: number;
  title?: string;
  company?: string;
  location?: string;
  status: string;
  match_score?: number | null;
  application_url?: string | null;
  date_discovered?: string | null;
  has_tailored_resume?: boolean;
  source?: string;
}

const TRACKER_FILTER_KEY = 'jobspy_tracker_filter_state';

interface StoredTrackerFilterState {
  searchQuery?: string;
  selectedStageFilter?: TrackingStage | 'ALL';
}

const getStoredTrackerFilters = (): StoredTrackerFilterState | null => {
  try {
    const raw = sessionStorage.getItem(TRACKER_FILTER_KEY);
    if (raw) return JSON.parse(raw);
  } catch (err) {
    console.error('Failed to parse tracker filter state:', err);
  }
  return null;
};

export default function Tracker() {
  const navigate = useNavigate();
  const storedFilters = useMemo(() => getStoredTrackerFilters(), []);

  const [allJobs, setAllJobs] = useState<JobItem[]>([]);
  const [trackerMap, setTrackerMap] = useState<Record<number, TrackedJobData>>({});
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState(storedFilters?.searchQuery || '');
  const [selectedStageFilter, setSelectedStageFilter] = useState<TrackingStage | 'ALL'>(
    storedFilters?.selectedStageFilter || 'ALL'
  );
  const [deletingId, setDeletingId] = useState<number | null>(null);

  // Persist filter state across navigation
  useEffect(() => {
    try {
      const stateToSave: StoredTrackerFilterState = {
        searchQuery,
        selectedStageFilter,
      };
      sessionStorage.setItem(TRACKER_FILTER_KEY, JSON.stringify(stateToSave));
    } catch (err) {
      console.error('Failed to save tracker filter state:', err);
    }
  }, [searchQuery, selectedStageFilter]);

  // Notes Modal state
  const [activeNotesJobId, setActiveNotesJobId] = useState<number | null>(null);
  const [noteText, setNoteText] = useState('');

  // Sync tracker data from localStorage
  const reloadTracker = () => {
    setTrackerMap(getTrackedJobs());
  };

  useEffect(() => {
    reloadTracker();
    const unsub = subscribeToTracker(() => reloadTracker());
    return unsub;
  }, []);

  // Fetch jobs from backend
  useEffect(() => {
    const fetchJobs = async () => {
      try {
        const data = await api.get('/jobs');
        setAllJobs(data || []);
      } catch (e) {
        console.error('Failed to fetch jobs for tracker:', e);
      } finally {
        setLoading(false);
      }
    };
    fetchJobs();
  }, []);

  // Merge job info with tracker metadata
  const trackedJobs = useMemo(() => {
    return allJobs
      .filter((job) => Boolean(trackerMap[job.id]))
      .map((job) => {
        const meta = trackerMap[job.id] || { stage: 'Saved', addedAt: new Date().toISOString() };
        return {
          ...job,
          tracker: meta,
        };
      });
  }, [allJobs, trackerMap]);

  // Stage Metrics
  const metrics = useMemo(() => {
    const counts: Record<TrackingStage | 'ALL', number> = {
      ALL: trackedJobs.length,
      Saved: 0,
      Applied: 0,
      Interviewing: 0,
      Offer: 0,
      Rejected: 0,
      Archived: 0,
    };
    for (const j of trackedJobs) {
      const st = j.tracker.stage || 'Saved';
      if (counts[st] !== undefined) {
        counts[st]++;
      }
    }
    return counts;
  }, [trackedJobs]);

  // Filtered tracked jobs
  const filteredJobs = useMemo(() => {
    return trackedJobs.filter((job) => {
      if (selectedStageFilter !== 'ALL' && job.tracker.stage !== selectedStageFilter) {
        return false;
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase().trim();
        const matchCompany = (job.company || '').toLowerCase().includes(q);
        const matchTitle = (job.title || '').toLowerCase().includes(q);
        const matchLoc = (job.location || '').toLowerCase().includes(q);
        const matchNotes = (job.tracker.notes || '').toLowerCase().includes(q);
        if (!matchCompany && !matchTitle && !matchLoc && !matchNotes) return false;
      }
      return true;
    });
  }, [trackedJobs, selectedStageFilter, searchQuery]);

  const handleStageChange = (jobId: number, newStage: TrackingStage) => {
    updateTrackedJob(jobId, { stage: newStage });
    reloadTracker();
  };

  const handleRemoveTrack = (jobId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    setDeletingId(jobId);
    setTimeout(() => {
      toggleJobTracking(jobId);
      reloadTracker();
      setDeletingId(null);
    }, 350);
  };

  const openNotesModal = (jobId: number, existingNotes?: string, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    setActiveNotesJobId(jobId);
    setNoteText(existingNotes || '');
  };

  const saveNotes = () => {
    if (activeNotesJobId !== null) {
      updateTrackedJob(activeNotesJobId, { notes: noteText });
      reloadTracker();
      setActiveNotesJobId(null);
    }
  };

  const getStageBadgeStyle = (stage: TrackingStage) => {
    switch (stage) {
      case 'Saved':
        return 'bg-[#FAF5EC] text-[#5C5549] border-[#E5E2DC]';
      case 'Applied':
        return 'bg-[#EBF5FB] text-[#2471A3] border-[#D4E6F1]';
      case 'Interviewing':
        return 'bg-[#F3E8FF] text-[#6B21A8] border-[#E9D5FF]';
      case 'Offer':
        return 'bg-[#EAF5EC] text-[#137333] border-[#CCE7D2]';
      case 'Rejected':
        return 'bg-[#FEE2E2] text-[#991B1B] border-[#FECACA]';
      case 'Archived':
      default:
        return 'bg-[#F5F5F4] text-[#78716C] border-[#E7E5E4]';
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 max-w-6xl mx-auto pb-20">
        <div className="flex justify-between items-center">
          <Skeleton className="h-10 w-48 rounded-xl" />
          <Skeleton className="h-10 w-36 rounded-xl" />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-20 w-full rounded-2xl" />
          ))}
        </div>
        <Skeleton className="h-64 w-full rounded-2xl" />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-24">
      {/* 1. Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-text">Application Tracker</h1>
          <p className="text-xs sm:text-sm text-text-muted mt-0.5">
            Manage your shortlisted applications, interview rounds, and offers in one place.
          </p>
        </div>

        <button
          type="button"
          onClick={() => navigate('/jobs')}
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold text-text bg-white border border-[#E5E2DC] rounded-xl hover:bg-[#FAF9F6] shadow-2xs transition-colors self-start sm:self-auto cursor-pointer"
        >
          <Briefcase className="w-3.5 h-3.5 text-[#205244]" />
          <span>Browse Jobs</span>
        </button>
      </div>

      {/* 2. Top Interactive Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {/* All Tracked */}
        <button
          type="button"
          onClick={() => setSelectedStageFilter('ALL')}
          className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
            selectedStageFilter === 'ALL'
              ? 'bg-white border-[#205244] shadow-xs ring-1 ring-[#205244]'
              : 'bg-white border-[#EBE8E1] hover:border-[#D1CEC7] shadow-2xs'
          }`}
        >
          <div className="flex items-center justify-between text-[#8C867D] mb-1">
            <span className="text-xs font-bold uppercase tracking-wider">Total</span>
            <Bookmark className="w-4 h-4 text-[#205244]" />
          </div>
          <div className="text-2xl font-extrabold text-text tracking-tight">{metrics.ALL}</div>
          <div className="text-[11px] text-[#8C867D] mt-0.5">Tracked jobs</div>
        </button>

        {/* Saved */}
        <button
          type="button"
          onClick={() => setSelectedStageFilter('Saved')}
          className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
            selectedStageFilter === 'Saved'
              ? 'bg-white border-[#5C5549] shadow-xs ring-1 ring-[#5C5549]'
              : 'bg-white border-[#EBE8E1] hover:border-[#D1CEC7] shadow-2xs'
          }`}
        >
          <div className="flex items-center justify-between text-[#8C867D] mb-1">
            <span className="text-xs font-bold uppercase tracking-wider">Saved</span>
            <Clock className="w-4 h-4 text-[#5C5549]" />
          </div>
          <div className="text-2xl font-extrabold text-text tracking-tight">{metrics.Saved}</div>
          <div className="text-[11px] text-[#8C867D] mt-0.5">To apply</div>
        </button>

        {/* Applied */}
        <button
          type="button"
          onClick={() => setSelectedStageFilter('Applied')}
          className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
            selectedStageFilter === 'Applied'
              ? 'bg-white border-[#2471A3] shadow-xs ring-1 ring-[#2471A3]'
              : 'bg-white border-[#EBE8E1] hover:border-[#D1CEC7] shadow-2xs'
          }`}
        >
          <div className="flex items-center justify-between text-[#8C867D] mb-1">
            <span className="text-xs font-bold uppercase tracking-wider">Applied</span>
            <Send className="w-4 h-4 text-[#2471A3]" />
          </div>
          <div className="text-2xl font-extrabold text-[#2471A3] tracking-tight">{metrics.Applied}</div>
          <div className="text-[11px] text-[#8C867D] mt-0.5">Submissions</div>
        </button>

        {/* Interviewing */}
        <button
          type="button"
          onClick={() => setSelectedStageFilter('Interviewing')}
          className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
            selectedStageFilter === 'Interviewing'
              ? 'bg-white border-[#6B21A8] shadow-xs ring-1 ring-[#6B21A8]'
              : 'bg-white border-[#EBE8E1] hover:border-[#D1CEC7] shadow-2xs'
          }`}
        >
          <div className="flex items-center justify-between text-[#8C867D] mb-1">
            <span className="text-xs font-bold uppercase tracking-wider">Interview</span>
            <Sparkles className="w-4 h-4 text-[#6B21A8]" />
          </div>
          <div className="text-2xl font-extrabold text-[#6B21A8] tracking-tight">{metrics.Interviewing}</div>
          <div className="text-[11px] text-[#8C867D] mt-0.5">In discussions</div>
        </button>

        {/* Offers */}
        <button
          type="button"
          onClick={() => setSelectedStageFilter('Offer')}
          className={`p-4 rounded-2xl border text-left transition-all cursor-pointer ${
            selectedStageFilter === 'Offer'
              ? 'bg-white border-[#137333] shadow-xs ring-1 ring-[#137333]'
              : 'bg-white border-[#EBE8E1] hover:border-[#D1CEC7] shadow-2xs'
          }`}
        >
          <div className="flex items-center justify-between text-[#8C867D] mb-1">
            <span className="text-xs font-bold uppercase tracking-wider">Offer</span>
            <Trophy className="w-4 h-4 text-[#137333]" />
          </div>
          <div className="text-2xl font-extrabold text-[#137333] tracking-tight">{metrics.Offer}</div>
          <div className="text-[11px] text-[#8C867D] mt-0.5">Offers received</div>
        </button>
      </div>

      {/* 3. Search Bar */}
      <div className="flex items-center justify-between gap-3">
        <div className="relative flex-1 sm:w-80 sm:flex-none">
          <Search className="w-3.5 h-3.5 text-[#8C8174] absolute left-3 top-3 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search tracked jobs or notes..."
            className="w-full pl-8 pr-7 py-2 text-xs bg-white border border-[#E5E2DC] rounded-xl text-text placeholder:text-[#8C8174]/70 focus:outline-none focus:ring-1 focus:ring-[#205244] shadow-2xs"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-2.5 top-2.5 text-[#8C8174] hover:text-text cursor-pointer p-0.5"
            >
              <X className="w-3 h-3" />
            </button>
          )}
        </div>

        {selectedStageFilter !== 'ALL' && (
          <button
            onClick={() => setSelectedStageFilter('ALL')}
            className="text-xs text-[#205244] font-bold hover:underline cursor-pointer flex items-center gap-1"
          >
            <span>Showing: {selectedStageFilter}</span>
            <span className="text-xs">× Clear filter</span>
          </button>
        )}
      </div>

      {/* 4. Main Tracker Table */}
      <div className="bg-white rounded-2xl border border-[#EBE8E1] shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#F0EBE1] bg-[#FAF9F6] text-xs font-bold text-[#8C867D] uppercase tracking-wider">
                <th className="px-6 py-4">Company</th>
                <th className="px-6 py-4">Role</th>
                <th className="px-6 py-4">Location</th>
                <th className="px-6 py-4">Match</th>
                <th className="px-6 py-4">Application Stage</th>
                <th className="px-6 py-4">Tailored Resume</th>
                <th className="px-6 py-4">Notes</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F0EBE1] text-sm">
              {filteredJobs.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-6 py-16 text-center text-text-muted">
                    <Bookmark className="w-10 h-10 mx-auto mb-2 text-[#8C867D]/40" />
                    <p className="font-bold text-sm text-text">No tracked jobs found</p>
                    <p className="text-xs text-[#8C867D] mt-1 max-w-sm mx-auto">
                      {searchQuery || selectedStageFilter !== 'ALL'
                        ? 'Try clearing the search or filter.'
                        : 'Click the bookmark icon on any job in the Jobs table to track your application here.'}
                    </p>
                    <button
                      type="button"
                      onClick={() => navigate('/jobs')}
                      className="mt-4 inline-flex items-center gap-1.5 px-4 py-2 bg-[#205244] hover:bg-[#183E34] text-white text-xs font-semibold rounded-xl shadow-xs transition-colors cursor-pointer"
                    >
                      <span>Explore Jobs</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ) : (
                filteredJobs.map((job) => {
                  const isDeleting = deletingId === job.id;
                  const stage = job.tracker.stage;

                  return (
                    <tr
                      key={job.id}
                      onClick={() => navigate(`/jobs/${job.id}`, { state: { from: 'tracker' } })}
                      className={`cursor-pointer transition-colors duration-150 ${
                        isDeleting ? 'animate-vanish' : 'hover:bg-[#FAF9F6]'
                      }`}
                    >
                      {/* 1. Company */}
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

                      {/* 2. Role */}
                      <td className="px-6 py-4 font-semibold text-text/90 max-w-[220px] sm:max-w-[260px]">
                        <span
                          className="line-clamp-2 leading-snug break-words block"
                          title={job.title || 'Untitled Role'}
                        >
                          {job.title || 'Untitled Role'}
                        </span>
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

                      {/* 4. Match */}
                      <td className="px-6 py-4 whitespace-nowrap">
                        {job.match_score != null ? (
                          <span className="text-[#137333] font-bold text-sm tracking-tight">
                            {job.match_score.toFixed(1)}%
                          </span>
                        ) : (
                          <span className="text-[#8C867D] text-xs">—</span>
                        )}
                      </td>

                      {/* 5. Interactive Stage Selector Pill */}
                      <td className="px-6 py-4 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                        <select
                          value={stage}
                          onChange={(e) => handleStageChange(job.id, e.target.value as TrackingStage)}
                          className={`text-xs font-semibold px-2.5 py-1 rounded-full border cursor-pointer focus:outline-none focus:ring-1 focus:ring-[#205244] ${getStageBadgeStyle(
                            stage
                          )}`}
                        >
                          <option value="Saved">Saved (To Apply)</option>
                          <option value="Applied">Applied</option>
                          <option value="Interviewing">Interviewing</option>
                          <option value="Offer">Offer Received</option>
                          <option value="Rejected">Rejected</option>
                          <option value="Archived">Archived</option>
                        </select>
                      </td>

                      {/* 6. Tailored Resume Link */}
                      <td className="px-6 py-4 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                        {job.has_tailored_resume ? (
                          <div className="flex items-center gap-2">
                            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#EAF5EC] text-[#137333] border border-[#CCE7D2]">
                              <CheckCircle2 className="w-3 h-3 text-[#137333]" /> PDF Ready
                            </span>
                            <a
                              href={`${API_BASE}/jobs/${job.id}/resume/pdf?download=true`}
                              download
                              className="p-1 text-[#78716C] hover:text-[#205244] rounded hover:bg-[#EFECE6] transition-colors"
                              title="Download PDF"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </a>
                          </div>
                        ) : (
                          <button
                            type="button"
                            onClick={() => navigate(`/jobs/${job.id}?tab=tailored`, { state: { from: 'tracker' } })}
                            className="text-xs font-semibold text-[#205244] hover:underline cursor-pointer flex items-center gap-1"
                          >
                            <Sparkles className="w-3 h-3 text-[#205244]" />
                            <span>Tailor now</span>
                          </button>
                        )}
                      </td>

                      {/* 7. Notes */}
                      <td className="px-6 py-4 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                        <button
                          type="button"
                          onClick={(e) => openNotesModal(job.id, job.tracker.notes, e)}
                          className="inline-flex items-center gap-1.5 text-xs text-[#78716C] hover:text-text font-medium hover:bg-[#FAF9F6] px-2 py-1 rounded-lg border border-transparent hover:border-[#E5E2DC] transition-all cursor-pointer max-w-[140px] truncate"
                          title={job.tracker.notes || 'Add note'}
                        >
                          <MessageSquare className="w-3.5 h-3.5 text-[#8C867D] flex-shrink-0" />
                          <span className="truncate">
                            {job.tracker.notes ? job.tracker.notes : '+ Add note'}
                          </span>
                        </button>
                      </td>

                      {/* 8. Actions */}
                      <td className="px-6 py-4 whitespace-nowrap text-right" onClick={(e) => e.stopPropagation()}>
                        <div className="inline-flex items-center justify-end gap-2">
                          {job.application_url && (
                            <a
                              href={job.application_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="p-1.5 rounded-lg text-[#78716C] hover:text-[#205244] hover:bg-[#FAF9F6] transition-colors"
                              title="Open original job posting"
                            >
                              <ExternalLink className="w-4 h-4" />
                            </a>
                          )}

                          {/* Remove from tracker */}
                          <button
                            type="button"
                            onClick={(e) => handleRemoveTrack(job.id, e)}
                            className="p-1.5 rounded-lg text-[#205244] hover:text-red-600 hover:bg-[#FEE2E2] transition-colors cursor-pointer"
                            title="Remove from tracker"
                          >
                            <Bookmark className="w-4 h-4 fill-current text-[#205244]" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Notes Modal */}
      {activeNotesJobId !== null && (
        <div
          className="fixed inset-0 z-50 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4 animate-in fade-in"
          onClick={() => setActiveNotesJobId(null)}
        >
          <div
            className="bg-white rounded-2xl shadow-xl border border-[#E5E2DC] w-full max-w-md p-6 space-y-4 animate-in zoom-in-95 duration-150"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between pb-3 border-b border-[#F0EBE1]">
              <div className="flex items-center gap-2">
                <MessageSquare className="w-4 h-4 text-[#205244]" />
                <h3 className="font-bold text-sm text-text">Application Note</h3>
              </div>
              <button
                onClick={() => setActiveNotesJobId(null)}
                className="text-[#8C867D] hover:text-text cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <textarea
              value={noteText}
              onChange={(e) => setNoteText(e.target.value)}
              placeholder="e.g. Applied on career site via referral from Priya. Round 1 technical interview scheduled on Thursday 2pm..."
              rows={4}
              className="w-full text-xs p-3 rounded-xl border border-[#E5E2DC] bg-[#FAF9F6] text-text focus:outline-none focus:ring-1 focus:ring-[#205244] resize-none"
            />

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setActiveNotesJobId(null)}
                className="px-3.5 py-1.5 rounded-xl border border-[#E5E2DC] text-xs font-semibold text-[#78716C] hover:bg-[#FAF9F6] cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={saveNotes}
                className="px-4 py-1.5 rounded-xl bg-[#205244] hover:bg-[#183E34] text-white text-xs font-semibold shadow-xs cursor-pointer"
              >
                Save Note
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
