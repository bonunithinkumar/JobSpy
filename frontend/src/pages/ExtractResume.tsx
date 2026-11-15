import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { api } from '../api/client';
import { FileUp, Loader2, ArrowLeft, CheckCircle2, Sparkles, FolderGit2, Check } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

export default function ExtractResume() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [drafts, setDrafts] = useState<any[]>([]);
  const [saving, setSaving] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  const handleExtract = async () => {
    if (!file) return;
    setExtracting(true);
    const formData = new FormData();
    formData.append('file', file);
    
    try {
      const result = await api.post('/projects/extract-from-resume', formData);
      setDrafts(result);
      showToast(`Successfully extracted ${result.length} projects!`);
    } catch (e) {
      alert(`Extraction failed: ${e}`);
    } finally {
      setExtracting(false);
    }
  };

  const handleSaveAll = async () => {
    setSaving(true);
    try {
      for (const draft of drafts) {
        await api.post('/projects', draft);
      }
      showToast('All extracted projects saved to your portfolio!');
      setTimeout(() => {
        navigate('/projects');
      }, 800);
    } catch (e) {
      alert(`Error saving projects: ${e}`);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-16">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-[#1F5C4C] text-white px-5 py-3 rounded-xl shadow-xl flex items-center space-x-3 text-sm font-medium animate-in fade-in slide-in-from-bottom-4 duration-200">
          <CheckCircle2 className="w-5 h-5 text-emerald-300" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Top Header */}
      <div className="flex items-center space-x-3 pb-2 border-b border-border/60">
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
            <span className="text-text font-medium">Extract Projects</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-text font-heading mt-0.5">
            Extract Projects from Resume
          </h1>
        </div>
      </div>

      {drafts.length === 0 ? (
        <div className="bg-surface rounded-2xl border-2 border-dashed border-border p-10 md:p-14 text-center space-y-6 shadow-2xs animate-in fade-in slide-in-from-bottom-4 duration-300">
          <div className="w-16 h-16 rounded-2xl bg-accent/10 border border-accent/20 flex items-center justify-center mx-auto text-accent">
            <FileUp className="w-8 h-8" />
          </div>

          <div className="max-w-md mx-auto space-y-1.5">
            <h2 className="text-lg md:text-xl font-bold text-text font-heading">
              Upload Resume Document
            </h2>
            <p className="text-xs md:text-sm text-text-muted leading-relaxed">
              Upload your current <code className="font-mono text-accent">.pdf</code> or <code className="font-mono text-accent">.txt</code> resume. The AI will parse project names, problem statements, solutions, procedures, and tech stacks automatically.
            </p>
          </div>

          <div className="max-w-md mx-auto space-y-4">
            <div className="p-4 bg-[#FAF8F4]/80 rounded-xl border border-border">
              <input 
                type="file" 
                accept=".txt,.pdf"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="block w-full text-xs text-text-muted 
                  file:mr-4 file:py-2 file:px-4 
                  file:rounded-xl file:border-0 
                  file:text-xs file:font-semibold 
                  file:bg-accent file:text-white 
                  hover:file:bg-accent/90 transition-all cursor-pointer"
              />
            </div>

            <Button
              onClick={handleExtract}
              disabled={!file || extracting}
              className="w-full h-11 text-xs md:text-sm font-semibold rounded-xl bg-[#1F5C4C] hover:bg-[#18493c] text-white shadow-xs hover:shadow-md transition-all duration-200"
            >
              {extracting ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Sparkles className="w-4 h-4 mr-2" />}
              {extracting ? 'Analyzing Resume & Extracting Projects...' : 'Extract Projects with AI'}
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-300">
          <div className="flex justify-between items-center bg-surface p-4 rounded-2xl border border-border sticky top-4 z-10 shadow-sm">
            <div>
              <h2 className="text-base md:text-lg font-bold text-text font-heading">
                Extracted Draft Projects ({drafts.length})
              </h2>
              <p className="text-xs text-text-muted">
                Review below before saving into your authoritative portfolio.
              </p>
            </div>
            <Button
              onClick={handleSaveAll}
              disabled={saving}
              className="rounded-xl bg-[#1F5C4C] hover:bg-[#18493c] text-white text-xs font-semibold px-5 py-2 shadow-sm"
            >
              {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Check className="w-4 h-4 mr-2" />}
              {saving ? 'Saving to Database...' : 'Save All to Portfolio'}
            </Button>
          </div>
          
          <div className="grid gap-5">
            {drafts.map((draft, idx) => (
              <div 
                key={idx} 
                className="bg-surface rounded-2xl border border-border/80 shadow-2xs hover:shadow-md transition-all duration-200 overflow-hidden"
              >
                <div className="h-1.5 w-full bg-gradient-to-r from-accent/50 to-accent" />
                <div className="p-6 space-y-4">
                  <div className="flex items-center space-x-2.5">
                    <div className="w-8 h-8 rounded-lg bg-accent/10 flex items-center justify-center text-accent shrink-0">
                      <FolderGit2 className="w-4 h-4" />
                    </div>
                    <h3 className="text-lg font-bold text-text font-heading">
                      {draft.name}
                    </h3>
                  </div>

                  <div className="space-y-3 text-xs md:text-sm">
                    {draft.problem_statement && (
                      <div>
                        <span className="font-bold text-[11px] uppercase tracking-wider text-text-muted block">
                          Problem:
                        </span>
                        <p className="text-text/80 mt-0.5 leading-relaxed">
                          {draft.problem_statement}
                        </p>
                      </div>
                    )}

                    {draft.solution && (
                      <div>
                        <span className="font-bold text-[11px] uppercase tracking-wider text-text-muted block">
                          Solution:
                        </span>
                        <p className="text-text/80 mt-0.5 leading-relaxed">
                          {draft.solution}
                        </p>
                      </div>
                    )}

                    {draft.results && (
                      <div>
                        <span className="font-bold text-[11px] uppercase tracking-wider text-text-muted block">
                          Results:
                        </span>
                        <p className="text-text/80 mt-0.5 leading-relaxed">
                          {draft.results}
                        </p>
                      </div>
                    )}

                    {draft.tech_stack && draft.tech_stack.length > 0 && (
                      <div className="pt-2 border-t border-border/50">
                        <span className="font-bold text-[11px] uppercase tracking-wider text-text-muted block mb-1.5">
                          Tech Stack:
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                          {draft.tech_stack.map((t: string, i: number) => (
                            <Badge 
                              key={i} 
                              variant="neutral"
                              className="text-[11px] font-medium px-2 py-0.5 bg-surface-alt text-text/80 border border-border/50"
                            >
                              {t}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
