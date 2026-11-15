export type TrackingStage = 'Saved' | 'Applied' | 'Interviewing' | 'Offer' | 'Rejected' | 'Archived';

export interface TrackedJobData {
  jobId: number;
  stage: TrackingStage;
  addedAt: string;
  appliedDate?: string;
  notes?: string;
}

const STORAGE_KEY = 'jobspy_tracked_jobs';
const EVENT_NAME = 'jobspy_tracker_updated';

// Helper to get all tracked jobs
export function getTrackedJobs(): Record<number, TrackedJobData> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return {};
    return JSON.parse(raw);
  } catch (e) {
    console.error('Failed to parse tracker storage:', e);
    return {};
  }
}

// Check if a job is tracked
export function isJobTracked(jobId: number): boolean {
  const tracked = getTrackedJobs();
  return Boolean(tracked[jobId]);
}

// Add or remove job from tracker (toggle)
export function toggleJobTracking(jobId: number, defaultStage: TrackingStage = 'Saved'): boolean {
  const tracked = getTrackedJobs();
  let isNowTracked = false;

  if (tracked[jobId]) {
    delete tracked[jobId];
    isNowTracked = false;
  } else {
    tracked[jobId] = {
      jobId,
      stage: defaultStage,
      addedAt: new Date().toISOString(),
    };
    isNowTracked = true;
  }

  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tracked));
    // Also keep legacy jobspy_selected_job_ids in sync for backwards compatibility
    const ids = Object.keys(tracked).map(Number);
    localStorage.setItem('jobspy_selected_job_ids', JSON.stringify(ids));
  } catch (e) {
    console.error('Failed to save to tracker storage:', e);
  }

  // Dispatch custom event for cross-component reactive updates
  window.dispatchEvent(new CustomEvent(EVENT_NAME, { detail: { jobId, isNowTracked } }));
  return isNowTracked;
}

// Update specific fields of a tracked job (e.g. stage, notes, appliedDate)
export function updateTrackedJob(jobId: number, updates: Partial<Omit<TrackedJobData, 'jobId'>>) {
  const tracked = getTrackedJobs();
  if (!tracked[jobId]) {
    tracked[jobId] = {
      jobId,
      stage: 'Saved',
      addedAt: new Date().toISOString(),
      ...updates,
    };
  } else {
    tracked[jobId] = {
      ...tracked[jobId],
      ...updates,
    };
  }

  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tracked));
  } catch (e) {
    console.error('Failed to save tracker update:', e);
  }

  window.dispatchEvent(new CustomEvent(EVENT_NAME, { detail: { jobId, updates } }));
}

// Hook-like listener for tracker changes
export function subscribeToTracker(callback: () => void): () => void {
  const handler = () => callback();
  window.addEventListener(EVENT_NAME, handler);
  window.addEventListener('storage', handler);
  return () => {
    window.removeEventListener(EVENT_NAME, handler);
    window.removeEventListener('storage', handler);
  };
}
