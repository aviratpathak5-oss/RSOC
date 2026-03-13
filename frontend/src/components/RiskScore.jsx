import React from 'react';

const COLORS = {
  CRITICAL: '#dc2626',
  HIGH: '#ea580c',
  MEDIUM: '#d97706',
  LOW: '#3b82f6',
  SAFE: '#16a34a',
};

export default function RiskScore({ score, label }) {
  const color = COLORS[label] || COLORS.SAFE;
  const radius = 58;
  const circumference = 2 * Math.PI * radius;
  const progress = Math.min((score || 0) / 10, 1);
  const dashOffset = circumference * (1 - progress);

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      gap: '0.5rem',
    }}>
      <div style={{ position: 'relative', width: '160px', height: '160px' }}>
        <svg width="160" height="160" viewBox="0 0 160 160" style={{ transform: 'rotate(-90deg)' }}>
          {/* Background ring */}
          <circle
            cx="80" cy="80" r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth="10"
          />
          {/* Progress ring */}
          <circle
            cx="80" cy="80" r={radius}
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            style={{
              transition: 'stroke-dashoffset 1.2s cubic-bezier(0.4, 0, 0.2, 1)',
              filter: `drop-shadow(0 0 8px ${color}40)`,
            }}
          />
        </svg>
        <div style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <span style={{
            fontSize: '2.5rem',
            fontWeight: 800,
            fontFamily: "'JetBrains Mono', monospace",
            color: color,
            lineHeight: 1,
            textShadow: `0 0 20px ${color}30`,
          }}>
            {(score || 0).toFixed(1)}
          </span>
          <span style={{
            fontSize: '0.7rem',
            fontWeight: 500,
            color: 'rgba(255,255,255,0.45)',
            fontFamily: "'Outfit', sans-serif",
            letterSpacing: '0.1em',
            textTransform: 'uppercase',
            marginTop: '2px',
          }}>
            / 10
          </span>
        </div>
      </div>
      <span style={{
        fontSize: '0.9rem',
        fontWeight: 700,
        color: color,
        fontFamily: "'JetBrains Mono', monospace",
        letterSpacing: '0.12em',
        textTransform: 'uppercase',
        background: `${color}18`,
        padding: '0.25rem 1rem',
        borderRadius: '999px',
        border: `1px solid ${color}30`,
      }}>
        {label || 'N/A'}
      </span>
    </div>
  );
}
