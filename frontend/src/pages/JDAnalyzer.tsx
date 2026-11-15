import { useState } from 'react';
import { api } from '../api/client';
import { AlignLeft, Loader2 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

export default function JDAnalyzer() {
  const [text, setText] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handleAnalyze = async () => {
    if (!text.trim()) return;
    setAnalyzing(true);
    
    const formData = new FormData();
    formData.append('text', text);
    
    try {
      const data = await api.post('/jd/analyze', formData);
      setResult(data);
    } catch (e) {
      alert(`Analysis failed: ${e}`);
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold tracking-tight text-text">JD Analyzer (Sandbox)</h1>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-6 flex flex-col h-[600px]">
          <h2 className="text-xl font-bold text-text mb-4 flex items-center">
            <AlignLeft className="w-5 h-5 mr-2 text-accent" /> Paste Job Description
          </h2>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste the full job description here..."
            className="flex-1 w-full p-4 border border-border bg-surface-alt rounded-lg focus:ring-2 focus:ring-accent focus:border-transparent text-text resize-none mb-6 transition-all"
          />
          <Button
            onClick={handleAnalyze}
            disabled={!text.trim() || analyzing}
            className="w-full h-12"
          >
            {analyzing && <Loader2 className="w-5 h-5 mr-2 animate-spin" />}
            {analyzing ? 'Analyzing...' : 'Analyze JD'}
          </Button>
        </Card>

        <Card className="p-6 overflow-y-auto h-[600px] relative">
          <h2 className="text-xl font-bold text-text mb-6 sticky top-0 bg-surface z-10 pb-2 border-b border-border">Analysis Result</h2>
          {!result ? (
            <div className="text-center text-text-muted mt-32 italic">
              Paste a JD and click Analyze to see the structured output.
            </div>
          ) : (
            <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-300">
              <div>
                <h3 className="font-bold text-text mb-3">Required Skills</h3>
                <div className="flex flex-wrap gap-2">
                  {result.required_skills.map((s: string, i: number) => (
                    <Badge key={i} variant="neutral">{s}</Badge>
                  ))}
                </div>
              </div>
              
              <div>
                <h3 className="font-bold text-text mb-3">Preferred Skills</h3>
                <div className="flex flex-wrap gap-2">
                  {result.preferred_skills?.map((s: string, i: number) => (
                    <Badge key={i} variant="neutral">{s}</Badge>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="font-bold text-text mb-3">Key Responsibilities</h3>
                <ul className="list-disc pl-5 text-text space-y-2">
                  {result.responsibilities?.map((r: string, i: number) => <li key={i} className="leading-relaxed">{r}</li>)}
                </ul>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-surface-alt p-4 rounded-lg border border-border">
                  <h3 className="font-bold text-text mb-1">Domain</h3>
                  <p className="text-text-muted">{result.domain || 'N/A'}</p>
                </div>
                
                <div className="bg-surface-alt p-4 rounded-lg border border-border">
                  <h3 className="font-bold text-text mb-1">Seniority / Experience</h3>
                  <p className="text-text-muted capitalize">
                    {result.experience_min_years !== null ? `${result.experience_min_years} - ${result.experience_max_years} years` : 'N/A'}
                  </p>
                </div>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
