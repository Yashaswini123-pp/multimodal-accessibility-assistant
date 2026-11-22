import React from 'react';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  as?: 'section' | 'div' | 'article';
  title?: string;
  subtitle?: string;
  action?: React.ReactNode;
  headerBorder?: boolean;
}

export const Card: React.FC<CardProps> = ({
  as: Component = 'div',
  title,
  subtitle,
  action,
  headerBorder = false,
  children,
  className = '',
  ...props
}) => {
  return (
    <Component
      className={`bg-slate-900/90 border border-slate-800 rounded-2xl shadow-xl backdrop-blur-sm overflow-hidden ${className}`}
      {...props}
    >
      {(title || action) && (
        <div
          className={`px-5 py-4 flex items-center justify-between gap-4 ${
            headerBorder ? 'border-b border-slate-800' : ''
          }`}
        >
          <div>
            {title && (
              <h2 className="text-lg font-bold text-slate-100 tracking-tight flex items-center gap-2">
                {title}
              </h2>
            )}
            {subtitle && (
              <p className="text-sm text-slate-400 mt-0.5">{subtitle}</p>
            )}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </Component>
  );
};
