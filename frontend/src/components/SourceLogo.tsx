import React from 'react';
import { Globe } from 'lucide-react';

interface SourceLogoProps {
  source: 'LinkedIn' | 'Naukri' | 'Internshala' | 'Career Site' | string;
  size?: number;
  className?: string;
}

export const SourceLogo: React.FC<SourceLogoProps> = ({ source, size = 18, className = '' }) => {
  const norm = source.toLowerCase();

  // LinkedIn
  if (norm.includes('linkedin')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded flex items-center justify-center bg-[#0A66C2] text-white flex-shrink-0 ${className}`}
        title="LinkedIn"
      >
        <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 fill-current">
          <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77z" />
        </svg>
      </div>
    );
  }

  // Naukri
  if (norm.includes('naukri')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded flex items-center justify-center bg-[#0077B5] text-white font-extrabold text-[10px] tracking-tight flex-shrink-0 ${className}`}
        title="Naukri"
      >
        <span>N</span>
      </div>
    );
  }

  // Internshala
  if (norm.includes('internshala')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded flex items-center justify-center bg-[#12957F] text-white font-black text-[10px] flex-shrink-0 ${className}`}
        title="Internshala"
      >
        <span>IS</span>
      </div>
    );
  }

  // Career Site / Direct ATS
  return (
    <div
      style={{ width: size, height: size }}
      className={`rounded flex items-center justify-center bg-[#205244] text-white flex-shrink-0 ${className}`}
      title="Career Site"
    >
      <Globe className="w-3 h-3 text-white" />
    </div>
  );
};
