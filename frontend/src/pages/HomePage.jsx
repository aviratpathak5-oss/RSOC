import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Navbar from '../components/Navbar';
import ScanForm from '../components/ScanForm';
import SeverityBadge from '../components/SeverityBadge';
import { getRecentScans, deleteScan } from '../api';

const STATUS_COLORS = {
  complete: '#16a34a',
  running: '#d97706',
  queued: '#6366f1',
  failed: '#dc2626',
};

export default function HomePage() {
  const [scans, setScans] = useState([]);

  const fetchScans = async () => {
    try {
      const data = await getRecentScans();
      setScans(data.slice(0, 10));
    } catch { }
  };

  useEffect(() => { fetchScans(); }, []);

  const handleDelete = async (jobId) => {
    try {
      await deleteScan(jobId);
      setScans(prev => prev.filter(s => s.job_id !== jobId));
    } catch { }
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(160deg, #0a0a14 0%, #0f0f23 40%, #1a1024 100%)',
      color: '#e0e0e0',
    }}>
      <Navbar />

      {/* Hero */}
      <div style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        padding: '4rem 2rem 2rem',
        textAlign: 'center',
        position: 'relative',
      }}>
        {/* Ambient glow */}
        <div style={{
          position: 'absolute',
          top: '0',
          left: '50%',
          transform: 'translateX(-50%)',
          width: '600px',
          height: '400px',
          background: 'radial-gradient(ellipse, rgba(99,102,241,0.08) 0%, transparent 70%)',
          pointerEvents: 'none',
        }} />

        <div style={{
          fontSize: '0.7rem',
          fontWeight: 600,
          fontFamily: "'JetBrains Mono', monospace",
          color: '#6366f1',
          textTransform: 'uppercase',
          letterSpacing: '0.2em',
          marginBottom: '1rem',
          background: 'rgba(99,102,241,0.1)',
          padding: '0.35rem 1rem',
          borderRadius: '999px',
          border: '1px solid rgba(99,102,241,0.15)',
        }}>
          Automated Security Testing
        </div>

        <h1 style={{
          fontSize: '3.5rem',
          fontWeight: 900,
          margin: '0 0 1rem 0',
          background: 'linear-gradient(to right, #fff, #9ca3af)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          lineHeight: 1.2,
          fontFamily: "'Outfit', sans-serif",
          letterSpacing: '-0.02em',
        }}>
          API-Shield
        </h1>

        <p style={{
          fontSize: '1.1rem',
          color: 'rgba(255,255,255,0.45)',
          fontFamily: "'Outfit', sans-serif",
          fontWeight: 300,
          maxWidth: '500px',
          lineHeight: 1.5,
          marginBottom: '2.5rem',
        }}>
          Detect vulnerabilities before attackers do. Test authentication, authorization, injection flaws, and data exposure in your APIs.
        </p>

        <ScanForm />
      </div>

      {/* Recent Scans */}
      <div style={{
        maxWidth: '700px',
        margin: '2rem auto',
        padding: '0 2rem 4rem',
      }}>
        <h2 style={{
          fontSize: '1rem',
          fontWeight: 700,
          fontFamily: "'Outfit', sans-serif",
          color: 'rgba(255,255,255,0.6)',
          textTransform: 'uppercase',
          letterSpacing: '0.08em',
          marginBottom: '1rem',
        }}>
          Recent Scans
        </h2>

        {scans.length === 0 ? (
          <div style={{
            textAlign: 'center',
            padding: '2.5rem',
            color: 'rgba(255,255,255,0.25)',
            background: 'rgba(255,255,255,0.02)',
            borderRadius: '12px',
            border: '1px solid rgba(255,255,255,0.04)',
            fontSize: '0.9rem',
          }}>
            No scans yet. Start your first scan above!
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {scans.map(s => (
              <div key={s.job_id} style={{
                display: 'grid',
                gridTemplateColumns: '1fr auto auto auto auto',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '0.75rem 1rem',
                background: 'rgba(255,255,255,0.02)',
                borderRadius: '10px',
                border: '1px solid rgba(255,255,255,0.04)',
                transition: 'background 0.15s',
              }}
                onMouseEnter={e => e.currentTarget.style.background = 'rgba(255,255,255,0.04)'}
                onMouseLeave={e => e.currentTarget.style.background = 'rgba(255,255,255,0.02)'}
              >
                <span style={{
                  fontSize: '0.82rem',
                  fontFamily: "'JetBrains Mono', monospace",
                  color: 'rgba(255,255,255,0.65)',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap',
                }}>
                  {s.target_url || 'N/A'}
                </span>

                <span style={{
                  fontSize: '0.7rem',
                  fontWeight: 600,
                  color: STATUS_COLORS[s.status] || '#999',
                  textTransform: 'uppercase',
                  fontFamily: "'JetBrains Mono', monospace",
                }}>
                  {s.status}
                </span>

                {s.risk_label && s.status === 'complete' && (
                  <SeverityBadge severity={s.risk_label} />
                )}
                {(!s.risk_label || s.status !== 'complete') && <span />}

                <span style={{
                  fontSize: '0.72rem',
                  color: 'rgba(255,255,255,0.3)',
                  fontFamily: "'JetBrains Mono', monospace",
                  whiteSpace: 'nowrap',
                }}>
                  {new Date(s.created_at).toLocaleDateString()}
                </span>

                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                  <Link to={`/scan/${s.job_id}`} style={{
                    fontSize: '0.75rem',
                    fontWeight: 600,
                    color: '#6366f1',
                    textDecoration: 'none',
                    fontFamily: "'Outfit', sans-serif",
                  }}>
                    View →
                  </Link>
                  <button
                    onClick={() => handleDelete(s.job_id)}
                    style={{
                      background: 'none',
                      border: 'none',
                      color: 'rgba(255,255,255,0.2)',
                      cursor: 'pointer',
                      fontSize: '0.9rem',
                      padding: '0.15rem',
                      lineHeight: 1,
                      transition: 'color 0.2s',
                    }}
                    onMouseEnter={e => e.target.style.color = '#dc2626'}
                    onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.2)'}
                    title="Delete scan"
                  >
                    🗑
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
