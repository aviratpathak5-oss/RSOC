import React, { useState, useMemo } from 'react';
import SeverityBadge from './SeverityBadge';

const METHOD_COLORS = {
  GET: '#16a34a',
  POST: '#3b82f6',
  PUT: '#d97706',
  DELETE: '#dc2626',
  PATCH: '#8b5cf6',
};

const SEVERITY_ORDER = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3, INFO: 4 };

export default function FindingsTable({ findings, loading }) {
  const [sortBy, setSortBy] = useState('severity');
  const [filterSeverity, setFilterSeverity] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedRow, setExpandedRow] = useState(null);

  const filtered = useMemo(() => {
    let data = findings || [];
    if (filterSeverity !== 'ALL') {
      data = data.filter(f => f.severity === filterSeverity);
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      data = data.filter(f =>
        (f.endpoint || '').toLowerCase().includes(q) ||
        (f.vulnerability_type || '').toLowerCase().includes(q) ||
        (f.title || '').toLowerCase().includes(q)
      );
    }
    return [...data].sort((a, b) => {
      if (sortBy === 'severity') return (SEVERITY_ORDER[a.severity] || 5) - (SEVERITY_ORDER[b.severity] || 5);
      if (sortBy === 'cvss') return (b.cvss_score || 0) - (a.cvss_score || 0);
      if (sortBy === 'endpoint') return (a.endpoint || '').localeCompare(b.endpoint || '');
      return 0;
    });
  }, [findings, sortBy, filterSeverity, searchQuery]);

  if (loading) {
    return (
      <div style={{ width: '100%' }}>
        {[...Array(5)].map((_, i) => (
          <div key={i} style={{
            height: '48px',
            background: 'rgba(255,255,255,0.03)',
            borderRadius: '8px',
            marginBottom: '0.5rem',
            animation: 'pulse 1.5s infinite',
          }} />
        ))}
        <style>{`@keyframes pulse { 0%,100% { opacity: 0.4; } 50% { opacity: 0.8; } }`}</style>
      </div>
    );
  }

  return (
    <div style={{ width: '100%', fontFamily: "'Outfit', sans-serif" }}>
      {/* Controls */}
      <div style={{
        display: 'flex',
        gap: '0.75rem',
        marginBottom: '1rem',
        flexWrap: 'wrap',
        alignItems: 'center',
      }}>
        <input
          type="text"
          placeholder="Search endpoints or vulnerabilities..."
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
          style={{
            flex: 1,
            minWidth: '200px',
            padding: '0.6rem 1rem',
            borderRadius: '8px',
            border: '1px solid rgba(255,255,255,0.1)',
            background: 'rgba(255,255,255,0.04)',
            color: '#e0e0e0',
            fontSize: '0.85rem',
            fontFamily: "'Outfit', sans-serif",
            outline: 'none',
          }}
        />
        <select
          value={filterSeverity}
          onChange={e => setFilterSeverity(e.target.value)}
          style={{
            padding: '0.6rem 1rem',
            borderRadius: '8px',
            border: '1px solid rgba(255,255,255,0.1)',
            background: '#1a1a2e',
            color: '#e0e0e0',
            fontSize: '0.85rem',
            fontFamily: "'Outfit', sans-serif",
            cursor: 'pointer',
          }}
        >
          <option value="ALL">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
          <option value="INFO">Info</option>
        </select>
        <div style={{
          display: 'flex',
          gap: '0.25rem',
          background: 'rgba(255,255,255,0.04)',
          borderRadius: '8px',
          padding: '0.2rem',
          border: '1px solid rgba(255,255,255,0.06)',
        }}>
          {['severity', 'cvss', 'endpoint'].map(s => (
            <button key={s} onClick={() => setSortBy(s)} style={{
              padding: '0.4rem 0.8rem',
              borderRadius: '6px',
              border: 'none',
              background: sortBy === s ? 'rgba(255,255,255,0.12)' : 'transparent',
              color: sortBy === s ? '#fff' : 'rgba(255,255,255,0.5)',
              fontSize: '0.75rem',
              fontWeight: 600,
              cursor: 'pointer',
              fontFamily: "'Outfit', sans-serif",
              textTransform: 'capitalize',
              transition: 'all 0.15s',
            }}>
              {s === 'cvss' ? 'CVSS' : s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      {filtered.length === 0 ? (
        <div style={{
          textAlign: 'center',
          padding: '3rem',
          color: 'rgba(255,255,255,0.35)',
          fontSize: '0.9rem',
        }}>
          No findings match your filters.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
          {filtered.map((f, i) => {
            const isExpanded = expandedRow === i;
            return (
              <div key={f.id || i}>
                <div
                  onClick={() => setExpandedRow(isExpanded ? null : i)}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '100px 70px 1fr 1.2fr 70px',
                    alignItems: 'center',
                    gap: '0.75rem',
                    padding: '0.75rem 1rem',
                    background: isExpanded ? 'rgba(255,255,255,0.06)' : 'rgba(255,255,255,0.02)',
                    borderRadius: isExpanded ? '8px 8px 0 0' : '8px',
                    cursor: 'pointer',
                    transition: 'background 0.15s',
                    border: '1px solid rgba(255,255,255,0.04)',
                    borderBottom: isExpanded ? '1px solid rgba(255,255,255,0.04)' : undefined,
                  }}
                  onMouseEnter={e => {
                    if (!isExpanded) e.currentTarget.style.background = 'rgba(255,255,255,0.05)';
                  }}
                  onMouseLeave={e => {
                    if (!isExpanded) e.currentTarget.style.background = 'rgba(255,255,255,0.02)';
                  }}
                >
                  <SeverityBadge severity={f.severity} />
                  <span style={{
                    fontSize: '0.7rem',
                    fontWeight: 700,
                    fontFamily: "'JetBrains Mono', monospace",
                    color: METHOD_COLORS[f.method] || '#aaa',
                    background: `${METHOD_COLORS[f.method] || '#aaa'}18`,
                    padding: '0.2rem 0.5rem',
                    borderRadius: '4px',
                    textAlign: 'center',
                  }}>
                    {f.method}
                  </span>
                  <span style={{
                    fontSize: '0.82rem',
                    color: 'rgba(255,255,255,0.7)',
                    fontFamily: "'JetBrains Mono', monospace",
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}>
                    {f.endpoint}
                  </span>
                  <span style={{
                    fontSize: '0.82rem',
                    color: 'rgba(255,255,255,0.55)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}>
                    {f.title}
                  </span>
                  <span style={{
                    fontSize: '0.85rem',
                    fontWeight: 700,
                    fontFamily: "'JetBrains Mono', monospace",
                    color: f.cvss_score >= 9 ? '#dc2626' : f.cvss_score >= 7 ? '#ea580c' : f.cvss_score >= 4 ? '#d97706' : '#3b82f6',
                    textAlign: 'right',
                  }}>
                    {f.cvss_score}
                  </span>
                </div>

                {/* Expanded detail */}
                {isExpanded && (
                  <div style={{
                    padding: '1rem 1.5rem',
                    background: 'rgba(255,255,255,0.04)',
                    borderRadius: '0 0 8px 8px',
                    border: '1px solid rgba(255,255,255,0.04)',
                    borderTop: 'none',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.75rem',
                  }}>
                    <div>
                      <div style={{ fontSize: '0.7rem', color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.3rem', fontWeight: 600 }}>Description</div>
                      <div style={{ fontSize: '0.85rem', color: 'rgba(255,255,255,0.7)', lineHeight: 1.5 }}>{f.description}</div>
                    </div>
                    {f.evidence && (
                      <div>
                        <div style={{ fontSize: '0.7rem', color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.3rem', fontWeight: 600 }}>Evidence</div>
                        <div style={{
                          fontFamily: "'JetBrains Mono', monospace",
                          fontSize: '0.78rem',
                          color: '#e0e0e0',
                          background: 'rgba(0,0,0,0.3)',
                          padding: '0.75rem 1rem',
                          borderRadius: '6px',
                          border: '1px solid rgba(255,255,255,0.06)',
                          lineHeight: 1.5,
                          wordBreak: 'break-all',
                        }}>
                          {f.evidence}
                        </div>
                      </div>
                    )}
                    <div>
                      <div style={{ fontSize: '0.7rem', color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.3rem', fontWeight: 600 }}>Remediation</div>
                      <div style={{
                        fontSize: '0.85rem',
                        color: '#16a34a',
                        lineHeight: 1.5,
                        background: 'rgba(22,163,106,0.06)',
                        padding: '0.5rem 0.75rem',
                        borderRadius: '6px',
                        border: '1px solid rgba(22,163,106,0.12)',
                      }}>
                        {f.remediation}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
