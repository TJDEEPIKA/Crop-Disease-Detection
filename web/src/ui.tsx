import React from 'react';

export function Shell({ children }: { children: React.ReactNode }) {
  return <div className="min-h-full text-slate-900">{children}</div>;
}

export function Container({ children }: { children: React.ReactNode }) {
  return <div className="mx-auto w-full max-w-6xl px-4 md:px-6">{children}</div>;
}

export function Card({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-black/10 bg-white/80 shadow-sm backdrop-blur-sm">
      <div className="p-5 md:p-6">{children}</div>
    </div>
  );
}

export function Button({
  children,
  onClick,
  disabled,
  kind = 'primary',
  type = 'button',
}: {
  children: React.ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  kind?: 'primary' | 'ghost';
  type?: 'button' | 'submit';
}) {
  const base =
    'inline-flex items-center justify-center rounded-xl px-4 py-2 text-sm font-semibold transition active:scale-[0.99] disabled:opacity-60 disabled:cursor-not-allowed';
  const cls =
    kind === 'primary'
      ? `${base} bg-emerald-700 text-white hover:bg-emerald-800`
      : `${base} border border-black/10 bg-white hover:bg-black/[0.03]`;
  return (
    <button type={type} className={cls} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  );
}

export function Pill({ children }: { children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-full border border-black/10 bg-white/60 px-3 py-1 text-xs font-semibold text-slate-700">
      {children}
    </span>
  );
}

export function H1({ children }: { children: React.ReactNode }) {
  return <h1 className="text-3xl font-black tracking-tight md:text-4xl">{children}</h1>;
}

export function Sub({ children }: { children: React.ReactNode }) {
  return <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-700">{children}</p>;
}

