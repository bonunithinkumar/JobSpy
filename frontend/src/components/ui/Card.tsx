import React from 'react';

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  interactive?: boolean;
}

export const Card: React.FC<CardProps> = ({ children, className = '', interactive = false, ...props }) => {
  const baseClasses = 'bg-surface border border-border rounded-xl p-6';
  const interactiveClasses = interactive 
    ? 'hover:-translate-y-0.5 hover:shadow-md transition-all duration-200 ease-out cursor-pointer' 
    : '';

  return (
    <div className={`${baseClasses} ${interactiveClasses} ${className}`} {...props}>
      {children}
    </div>
  );
};
