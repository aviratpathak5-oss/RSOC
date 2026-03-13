import React from 'react';

const COLORS = {
  CRITICAL: { bg: '#991b1b', text: '#fff', border: '#dc2626' },
  HIGH: { bg: '#9a3412', text: '#fff', border: '#ea580c' },
  MEDIUM: { bg: '#92400e', text: '#fef3c7', border: '#d97706' },
  LOW: { bg: '#1e3a5f', text: '#bfdbfe', border: '#3b82f6' },
  INFO: { bg: '#374151', text: '#d1d5db', border: '#6b7280' },
};

export default function SeverityBadge({ severity }) {
  const colors = COLORS[severity] || COLORS.INFO;
  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      padding: '0.15rem 0.6rem',
      borderRadius: '999px',
      fontSize: '0.7rem',
      fontWeight: 700,
      fontFamily: "'JetBrains Mono', monospace",
      letterSpacing: '0.05em',
      textTransform: 'uppercase',
      background: colors.bg,
      color: colors.text,
      border: `1px solid ${colors.border}`,
      whiteSpace: 'nowrap',
    }}>
      {severity}
    </span>
  );
}
