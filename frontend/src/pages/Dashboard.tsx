import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { Briefcase, MapPin, Search, Sparkles } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Skeleton } from '../components/ui/Skeleton';
import { Button } from '../components/ui/Button';

export default function Dashboard() {
  const [profile, setProfile] = useState<any>(null);
  const [jobs, setJobs] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Pipeline State
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | ''>('');
  const [searchRun, setSearchRun] = useState<any>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isResetting, setIsResetting] = useState(false);

  const loadData = async () => {
    try {
      const [profData, jobsData, tempData] = await Promise.all([
        api.get('/profile'),
        api.get('/jobs'),
        api.get('/templates')
      ]);
      setProfile(profData);
      setJobs(jobsData);
      setTemplates(tempData);
    } catch (err) {
      console.error("Failed to load dashboard data", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Poll for latest search run status if active
  useEffect(() => {
    let intervalId: any;

    const checkRunStatus = async () => {
      try {
        const run = await api.get('/search/runs/latest');
        setSearchRun(run);

        if (run && (run.status === 'COMPLETED' || run.status === 'FAILED')) {
          clearInterval(intervalId);
          loadData(); // reload jobs on completion or state change
        }
      } catch (e) {
        // No runs yet or error
        clearInterval(intervalId);
      }
    };

    if (searchRun && searchRun.status !== 'COMPLETED' && searchRun.status !== 'FAILED') {
      intervalId = setInterval(checkRunStatus, 2000);
    } else if (!searchRun) {
      checkRunStatus();
    }

    return () => { if (intervalId) clearInterval(intervalId); };
  }, [searchRun?.status]);

  const handleStartSearch = async () => {
    setIsStarting(true);
    try {
      const run = await api.post('/search/start', { template_id: selectedTemplateId || null });
      setSearchRun(run);
    } catch (e: any) {
      alert(`Error starting search: ${e.response?.data?.detail || e.message}`);
    } finally {
      setIsStarting(false);
    }
  };

  const handleResetRun = async () => {
    setIsResetting(true);
    try {
      await api.post('/search/runs/reset');
      setSearchRun(null);
      await loadData();
    } catch (e: any) {
      alert(`Failed to reset run: ${e.response?.data?.detail || e.message}`);
    } finally {
      setIsResetting(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <Skeleton className="h-10 w-48" />
          <Skeleton className="h-10 w-40" />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i} className="p-5 h-24 flex items-center">
              <Skeleton className="h-12 w-full" />
            </Card>
          ))}
        </div>
      </div>
    );
  }

  if (!profile) return <div className="p-8 text-center text-danger">Failed to load profile.</div>;

  const appliedCount = jobs.filter(j => j.status === 'APPLIED' || j.status === 'INTERVIEW').length;

  return (
    <div className="space-y-8">

      {/* Pipeline Status Banner */}
      {searchRun && searchRun.status !== 'COMPLETED' && searchRun.status !== 'FAILED' && (
        <div className="bg-accent/10 border border-accent rounded-lg p-4 flex items-center justify-between">
          <div>
            <h3 className="font-bold text-accent mb-1 flex items-center">
              <div className="w-2 h-2 rounded-full bg-accent animate-pulse mr-2"></div>
              Pipeline Running: {searchRun.status}
            </h3>
            <p className="text-sm text-text-muted">
              Discovered: {searchRun.jobs_discovered} | Analyzed: {searchRun.jobs_analyzed} | Matched: {searchRun.jobs_matched} | Tailored: {searchRun.jobs_tailored}
            </p>
          </div>
          <Button variant="outline" onClick={handleResetRun} disabled={isResetting}>
            {isResetting ? 'Resetting...' : 'Cancel / Reset Run'}
          </Button>
        </div>
      )}

      {searchRun && searchRun.status === 'COMPLETED' && (
        <div className="bg-success/10 border border-success rounded-lg p-4 flex items-center justify-between">
          <div>
            <h3 className="font-bold text-success mb-1">Pipeline Completed</h3>
            <p className="text-sm text-success/80">
              Discovered: {searchRun.jobs_discovered} | Analyzed: {searchRun.jobs_analyzed} | Matched: {searchRun.jobs_matched} | Tailored: {searchRun.jobs_tailored}
            </p>
          </div>
          <Button variant="outline" onClick={() => setSearchRun(null)}>Dismiss</Button>
        </div>
      )}

      {searchRun && searchRun.status === 'FAILED' && (
        <div className="bg-danger/10 border border-danger rounded-lg p-4 flex items-center justify-between">
          <div>
            <h3 className="font-bold text-danger mb-1">Pipeline Stopped / Failed</h3>
            {searchRun.error_log && (
              <p className="text-xs text-danger/80 max-w-xl truncate mt-1">
                {searchRun.error_log.trim().split('\n').pop()}
              </p>
            )}
          </div>
          <Button variant="outline" onClick={() => setSearchRun(null)}>Dismiss</Button>
        </div>
      )}

      <div className="flex justify-between items-center bg-surface-alt p-4 rounded-lg border border-border">
        <h1 className="text-2xl font-bold tracking-tight text-text">Dashboard</h1>

        <div className="flex items-center space-x-4">
          <select
            value={selectedTemplateId}
            onChange={(e) => setSelectedTemplateId(e.target.value ? parseInt(e.target.value) : '')}
            className="border border-border bg-surface rounded-lg py-2 px-3 text-sm focus:outline-none focus:border-accent text-text"
          >
            <option value="">-- No LaTeX Template --</option>
            {templates.map(t => (
              <option key={t.id} value={t.id}>{t.name}.tex</option>
            ))}
          </select>

          <Button
            onClick={handleStartSearch}
            disabled={isStarting || (searchRun && searchRun.status !== 'COMPLETED' && searchRun.status !== 'FAILED')}
            className="min-w-[150px]"
          >
            {isStarting || (searchRun && searchRun.status !== 'COMPLETED' && searchRun.status !== 'FAILED')
              ? 'RUNNING...'
              : <><Search className="w-4 h-4 mr-2" /> START SEARCH</>}
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <dt className="text-sm font-medium text-text-muted truncate">Total Jobs Tracked</dt>
          <dd className="mt-2 text-3xl font-bold text-text">{jobs.length}</dd>
        </Card>
        <Card className="p-5">
          <dt className="text-sm font-medium text-text-muted truncate">Active Applications</dt>
          <dd className="mt-2 text-3xl font-bold text-text">{appliedCount}</dd>
        </Card>
        <Card className="p-5">
          <dt className="text-sm font-medium text-text-muted truncate">Experience</dt>
          <dd className="mt-2 text-3xl font-bold text-text">{profile.experience_years} <span className="text-xl font-medium text-text-muted">Yrs</span></dd>
        </Card>
        <Card className="p-5">
          <dt className="text-sm font-medium text-text-muted truncate">Seniority Tier</dt>
          <dd className="mt-2 text-3xl font-bold text-text capitalize">{profile.experience_level || 'Fresher'}</dd>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h2 className="text-lg font-bold text-text mb-6">Target Profile</h2>

          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-medium text-text-muted flex items-center mb-3">
                <Briefcase className="w-4 h-4 mr-2" /> Target Roles
              </h3>
              <div className="flex flex-wrap gap-2">
                {profile.target_roles?.map((r: string) => (
                  <Badge key={r} variant="neutral">{r}</Badge>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-sm font-medium text-text-muted flex items-center mb-3">
                <MapPin className="w-4 h-4 mr-2" /> Locations
              </h3>
              <div className="flex flex-wrap gap-2">
                {profile.locations?.map((l: string) => (
                  <Badge key={l} variant="neutral">{l}</Badge>
                ))}
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-bold text-text flex items-center">
              <Sparkles className="w-5 h-5 mr-2 text-accent" /> Top Matched Jobs
            </h2>
            <span className="text-xs text-text-muted">
              {jobs.filter(j => (j.match_score || 0) > 0).length} Ranked Jobs
            </span>
          </div>
          <div className="flow-root">
            <ul className="-my-2 divide-y divide-border">
              {jobs
                .slice()
                .sort((a, b) => (b.match_score || 0) - (a.match_score || 0))
                .slice(0, 5)
                .map(job => (
                  <li key={job.id} className="py-4 flex items-center justify-between">
                    <div>
                      <p className="text-sm font-bold text-text">{job.title}</p>
                      <p className="text-sm text-text-muted">{job.company}</p>
                    </div>
                    <div className="text-right flex items-center gap-2">
                      {job.has_tailored_resume && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                          Tailored
                        </span>
                      )}
                      <Badge variant={job.match_score >= 75 ? 'success' : job.match_score >= 50 ? 'warning' : 'neutral'}>
                        {job.match_score ? `${job.match_score.toFixed(1)}% Match` : 'Unscored'}
                      </Badge>
                    </div>
                  </li>
                ))}
              {jobs.length === 0 && (
                <li className="py-8 text-sm text-text-muted text-center italic">No jobs found.</li>
              )}
            </ul>
          </div>
        </Card>
      </div>
    </div>
  );
}