import React from 'react';

interface CompanyLogoProps {
  company?: string;
  className?: string;
  size?: number;
}

// Generate consistent background color based on company name
function getMonogramColors(name: string): { bg: string; text: string } {
  const palettes = [
    { bg: 'bg-[#F0FDF4]', text: 'text-[#166534]' }, // emerald
    { bg: 'bg-[#EFF6FF]', text: 'text-[#1E40AF]' }, // blue
    { bg: 'bg-[#FAF5FF]', text: 'text-[#6B21A8]' }, // purple
    { bg: 'bg-[#FFF7ED]', text: 'text-[#9A3412]' }, // amber/orange
    { bg: 'bg-[#FDF2F8]', text: 'text-[#9D174D]' }, // pink/rose
    { bg: 'bg-[#F0FDFA]', text: 'text-[#115E59]' }, // teal
    { bg: 'bg-[#F8FAFC]', text: 'text-[#334155]' }, // slate
  ];
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  const index = Math.abs(hash) % palettes.length;
  return palettes[index];
}

export const CompanyLogo: React.FC<CompanyLogoProps> = ({ company = '', className = '', size = 28 }) => {
  const norm = company.toLowerCase().trim();

  // 1. Google
  if (norm.includes('google') || norm.includes('alphabet')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-white shadow-2xs border border-[#E5E2DC] flex items-center justify-center p-1 flex-shrink-0 ${className}`}
      >
        <svg viewBox="0 0 24 24" className="w-full h-full">
          <path
            fill="#4285F4"
            d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
          />
          <path
            fill="#34A853"
            d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
          />
          <path
            fill="#FBBC05"
            d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
          />
          <path
            fill="#EA4335"
            d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
          />
        </svg>
      </div>
    );
  }

  // 2. Microsoft
  if (norm.includes('microsoft')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-white shadow-2xs border border-[#E5E2DC] flex items-center justify-center p-1.5 flex-shrink-0 ${className}`}
      >
        <svg viewBox="0 0 24 24" className="w-full h-full">
          <rect x="1" y="1" width="10" height="10" fill="#F25022" rx="1" />
          <rect x="13" y="1" width="10" height="10" fill="#7FBA00" rx="1" />
          <rect x="1" y="13" width="10" height="10" fill="#00A4EF" rx="1" />
          <rect x="13" y="13" width="10" height="10" fill="#FFB900" rx="1" />
        </svg>
      </div>
    );
  }

  // 3. Amazon
  if (norm.includes('amazon') || norm === 'aws') {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-white shadow-2xs border border-[#E5E2DC] flex items-center justify-center p-1 flex-shrink-0 ${className}`}
      >
        <svg viewBox="0 0 24 24" className="w-full h-full">
          <path
            fill="#131921"
            d="M13.6 15.2c-.2.2-.5.3-.8.3-.4 0-.8-.2-.9-.6l-.3-1.1c-1.3 1.3-2.6 1.8-3.9 1.8-1.5 0-2.8-.7-2.8-2.6 0-2.3 2.1-3 4.8-3v-.3c0-.8-.5-1.3-1.6-1.3-.9 0-1.8.3-2.5.8-.2.1-.4 0-.5-.2l-.6-.9c-.1-.2 0-.4.2-.5 1-.8 2.3-1.2 3.8-1.2 2.4 0 3.6 1.2 3.6 3.4v3.5c0 .7.3.9.7.9.2 0 .4-.1.5-.2.2-.1.4 0 .5.2l.6.9c.1.2 0 .4-.2.6l-.4.3zm-2-3.1c-1.6.1-2.9.4-2.9 1.8 0 .9.6 1.4 1.4 1.4.9 0 1.9-.7 2-1.9l-.5-1.3z"
          />
          <path
            fill="#FF9900"
            d="M18.8 19.3c-2.4 1.7-5.9 2.4-9.3 2.4-4.8 0-8.9-1.8-9.4-2-.2-.1-.2-.3-.1-.5.1-.1.2-.2.4-.1.4.2 4.3 1.9 8.9 1.9 3.1 0 6.3-.7 8.5-2.2.3-.2.6.1.4.4l-1.3.1zm1.2-1.4c-.1.3-.4.3-.6.1-.8-.8-2.6-1.1-2.9-1.1-.3 0-.3-.3 0-.5.4-.2 2.6-.2 3.4.9.1.2.2.4.1.6z"
          />
        </svg>
      </div>
    );
  }

  // 4. Infosys
  if (norm.includes('infosys')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-[#0070AD] shadow-2xs flex items-center justify-center p-1 text-white font-extrabold text-[11px] tracking-tighter flex-shrink-0 ${className}`}
      >
        <span className="leading-none">infy</span>
      </div>
    );
  }

  // 5. TCS / Tata
  if (norm.includes('tcs') || norm.includes('tata consultancy')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-[#E21A22] shadow-2xs flex items-center justify-center p-1 text-white font-black text-[10px] tracking-tight flex-shrink-0 ${className}`}
      >
        <span>TCS</span>
      </div>
    );
  }

  // 6. Wipro
  if (norm.includes('wipro')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-white shadow-2xs border border-[#E5E2DC] flex items-center justify-center p-1 flex-shrink-0 ${className}`}
      >
        <svg viewBox="0 0 24 24" className="w-full h-full">
          <circle cx="8" cy="8" r="3.5" fill="#E65100" />
          <circle cx="16" cy="8" r="3.5" fill="#00838F" />
          <circle cx="8" cy="16" r="3.5" fill="#4E342E" />
          <circle cx="16" cy="16" r="3.5" fill="#6A1B9A" />
        </svg>
      </div>
    );
  }

  // 7. Accenture
  if (norm.includes('accenture')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-white shadow-2xs border border-[#E5E2DC] flex items-center justify-center p-1 flex-shrink-0 ${className}`}
      >
        <span className="text-[#A100FF] font-black text-sm leading-none">{'>'}</span>
      </div>
    );
  }

  // 8. Apple
  if (norm.includes('apple')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-black shadow-2xs flex items-center justify-center p-1 text-white flex-shrink-0 ${className}`}
      >
        <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 fill-current">
          <path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.97 6.37c.63-.77 1.06-1.84.94-2.91-.91.04-2.02.61-2.67 1.37-.58.67-1.09 1.76-.95 2.81 1.02.08 2.05-.5 2.68-1.27z" />
        </svg>
      </div>
    );
  }

  // 9. Meta / Facebook
  if (norm.includes('meta') || norm.includes('facebook')) {
    return (
      <div
        style={{ width: size, height: size }}
        className={`rounded-lg bg-[#0668E1] shadow-2xs flex items-center justify-center p-1 text-white font-bold text-xs flex-shrink-0 ${className}`}
      >
        <span>M</span>
      </div>
    );
  }

  // 10. Default Elegant Monogram Avatar
  const cleanName = company.trim() || 'Job';
  const initial = cleanName.charAt(0).toUpperCase();
  const colors = getMonogramColors(cleanName);

  return (
    <div
      style={{ width: size, height: size }}
      className={`rounded-lg ${colors.bg} ${colors.text} font-bold text-xs shadow-2xs border border-[#E5E2DC]/60 flex items-center justify-center select-none flex-shrink-0 ${className}`}
    >
      <span>{initial}</span>
    </div>
  );
};
