import React, { useMemo } from 'react';

const SEVERITY_CFG = [
  { key: 'CRITICAL', label: 'Critical', color: '#dc2626', accent: '#991b1b' },
  { key: 'HIGH', label: 'High', color: '#ea580c', accent: '#9a3412' },
  { key: 'MEDIUM', label: 'Medium', color: '#d97706', accent: '#92400e' },
  { key: 'LOW', label: 'Low', color: '#3b82f6', accent: '#1e3a5f' },
  { key: 'INFO', label: 'Info', color: '#6b7280', accent: '#374151' },
];

export default function SummaryCards({ findings }) {
  const counts = useMemo(() => {
    const c = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0, INFO: 0 };
    (findings || []).forEach(f => {
      const s = (f.severity || '').toUpperCase();
      if (s in c) c[s]++;
    });
    return c;
  }, [findings]);

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(5, 1fr)',
      gap: '1rem',
      width: '100%',
    }}>
      {SEVERITY_CFG.map(({ key, label, color, accent }) => (
        <div key={key} style={{
          background: 'rgba(255,255,255,0.03)',
          borderRadius: '12px',
          padding: '1.25rem 1rem',
          textAlign: 'center',
          borderTop: `3px solid ${color}`,
          border: '1px solid rgba(255,255,255,0.06)',
          cursor: 'default',
          transition: 'transform 0.2s, box-shadow 0.2s',
          fontFamily: "'Outfit', sans-serif",
        }}
          onMouseEnter={e => {
            e.currentTarget.style.transform = 'translateY(-3px)';
            e.currentTarget.style.boxShadow = `0 8px 24px ${color}15`;
          }}
          onMouseLeave={e => {
            e.currentTarget.style.transform = 'translateY(0)';
            e.currentTarget.style.boxShadow = 'none';
          }}
        >
          <div style={{
            fontSize: '2rem',
            fontWeight: 800,
            color: color,
            fontFamily: "'JetBrains Mono', monospace",
            lineHeight: 1.2,
          }}>
            {counts[key]}
          </div>
          <div style={{
            fontSize: '0.75rem',
            fontWeight: 600,
            color: 'rgba(255,255,255,0.5)',
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
            marginTop: '0.3rem',
          }}>
            {label}
          </div>
        </div>
      ))}
    </div>
  );
}
