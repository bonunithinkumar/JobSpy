import React from 'react';

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  children: React.ReactNode;
  variant?: 'neutral' | 'success' | 'warning' | 'danger' | 'accent' | 'outline';
  animate?: boolean;
}

export const Badge: React.FC<BadgeProps> = ({ 
  children, 
  variant = 'neutral', 
  animate = false,
  className = '', 
  ...props 
}) => {
  const baseClasses = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold';
  
  const variants = {
    neutral: 'bg-surface-alt text-text-muted',
    success: 'bg-success/15 text-success',
    warning: 'bg-warning/15 text-warning',
    danger: 'bg-danger/15 text-danger',
    accent: 'bg-accent/15 text-accent',
    outline: 'border border-border text-text-muted bg-transparent',
  };
  
  const animationClasses = animate ? 'animate-in fade-in zoom-in-95 duration-300' : '';

  return (
    <span className={`${baseClasses} ${variants[variant]} ${animationClasses} ${className}`} {...props}>
      {children}
    </span>
  );
};
