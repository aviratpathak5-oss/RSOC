import React, { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import RiskScore from '../components/RiskScore';
import SummaryCards from '../components/SummaryCards';
import FindingsTable from '../components/FindingsTable';
import { getScanResult, getPdfReportUrl, getJsonReport, submitScan } from '../api';

export default function ScanResultsPage() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const [scan, setScan] = useState(null);
  const [loading, setLoading] = useState(true);
  const intervalRef = useRef(null);

  useEffect(() => {
    let active = true;

    const fetchData = async () => {
      try {
        const data = await getScanResult(jobId);
        if (active) {
          setScan(data);
          setLoading(false);

          if (data.status === 'complete' || data.status === 'failed') {
            if (intervalRef.current) {
              clearInterval(intervalRef.current);
              intervalRef.current = null;
            }
          }
        }
      } catch (e) {
        if (active) setLoading(false);
      }
    };

    fetchData();
    intervalRef.current = setInterval(fetchData, 2000);

    return () => {
      active = false;
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [jobId]);

  const handleJsonDownload = async () => {
    try {
      const data = await getJsonReport(jobId);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `security-report-${jobId}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch { }
  };

  const [startingExample, setStartingExample] = useState('');
  const handleTryExample = async (exampleUrl) => {
    setStartingExample(exampleUrl);
    try {
      const res = await submitScan(exampleUrl);
      navigate(`/scan/${res.job_id}`);
    } catch (e) {
      alert('Failed to start example scan');
    }
    setStartingExample('');
  };

  const isRunning = scan && (scan.status === 'queued' || scan.status === 'running');
  const isFailed = scan && scan.status === 'failed';
  const isComplete = scan && scan.status === 'complete';

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(160deg, #0a0a14 0%, #0f0f23 40%, #1a1024 100%)',
      color: '#e0e0e0',
    }}>
      <Navbar />

      <div style={{
        maxWidth: '960px',
        margin: '0 auto',
        padding: '2rem',
      }}>
        {loading ? (
          <div style={{
            textAlign: 'center',
            padding: '4rem',
            color: 'rgba(255,255,255,0.4)',
            fontSize: '1rem',
            fontFamily: "'Outfit', sans-serif",
          }}>
            Loading scan results...
          </div>
        ) : !scan ? (
          <div style={{
            textAlign: 'center',
            padding: '4rem',
            color: 'rgba(255,255,255,0.4)',
          }}>
            Scan not found.
          </div>
        ) : (
          <>
            {/* Header */}
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              flexWrap: 'wrap',
              gap: '1rem',
              marginBottom: '2rem',
            }}>
              <div>
                <div style={{
                  fontSize: '0.7rem',
                  fontWeight: 600,
                  fontFamily: "'JetBrains Mono', monospace",
                  color: 'rgba(255,255,255,0.4)',
                  textTransform: 'uppercase',
                  letterSpacing: '0.1em',
                  marginBottom: '0.3rem',
                }}>
                  Target
                </div>
                <div style={{
                  fontSize: '1.1rem',
                  fontWeight: 600,
                  fontFamily: "'JetBrains Mono', monospace",
                  color: 'rgba(255,255,255,0.8)',
                  wordBreak: 'break-all',
                }}>
                  {scan.target_url || 'N/A'}
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <span style={{
                  display: 'inline-block',
                  fontSize: '0.7rem',
                  fontWeight: 700,
                  fontFamily: "'JetBrains Mono', monospace",
                  color: scan.status === 'complete' ? '#16a34a'
                    : scan.status === 'failed' ? '#dc2626'
                    : '#d97706',
                  textTransform: 'uppercase',
                  letterSpacing: '0.08em',
                  background: scan.status === 'complete' ? 'rgba(22,163,106,0.1)'
                    : scan.status === 'failed' ? 'rgba(220,38,38,0.1)'
                    : 'rgba(217,119,6,0.1)',
                  padding: '0.3rem 0.75rem',
                  borderRadius: '6px',
                }}>
                  {scan.status}
                </span>
                <div style={{
                  fontSize: '0.72rem',
                  color: 'rgba(255,255,255,0.3)',
                  fontFamily: "'JetBrains Mono', monospace",
                  marginTop: '0.3rem',
                }}>
                  {new Date(scan.created_at).toLocaleString()}
                </div>
              </div>
            </div>

            {/* Premium Running state */}
            {isRunning && (
              <div style={{
                position: 'relative',
                padding: '2.5rem',
                background: 'rgba(15, 23, 42, 0.4)', 
                border: '1px solid rgba(99, 102, 241, 0.2)',
                borderRadius: '16px',
                overflow: 'hidden',
                marginBottom: '2.5rem',
                boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4), inset 0 0 20px rgba(99, 102, 241, 0.05)',
                backdropFilter: 'blur(16px)',
              }}>
                {/* CRT Scanline Overlay */}
                <div style={{
                  position: 'absolute',
                  top: 0, left: 0, width: '100%', height: '100%',
                  background: 'repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(99, 102, 241, 0.03) 2px, rgba(99, 102, 241, 0.03) 4px)',
                  zIndex: 0,
                  pointerEvents: 'none',
                }} />
                {/* Sweeping Laser */}
                <div style={{
                  position: 'absolute',
                  top: '-20%', left: 0, width: '100%', height: '20%',
                  background: 'linear-gradient(to bottom, transparent, rgba(6, 182, 212, 0.15))',
                  animation: 'scanSweep 2.5s cubic-bezier(0.4, 0, 0.2, 1) infinite',
                  zIndex: 1,
                  pointerEvents: 'none',
                  borderBottom: '1px solid rgba(6, 182, 212, 0.4)',
                  boxShadow: '0 2px 15px rgba(6, 182, 212, 0.3)'
                }} />

                <div style={{ position: 'relative', zIndex: 2, display: 'flex', flexDirection: 'column', gap: '2rem' }}>
                  {/* Header Row */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                       <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#06b6d4', animation: 'activeBlink 1.5s ease-in-out infinite', boxShadow: '0 0 10px #06b6d4' }} />
                       <span style={{ color: '#06b6d4', fontFamily: "'JetBrains Mono', monospace", fontSize: '0.85rem', fontWeight: 600, letterSpacing: '0.15em', textTransform: 'uppercase' }}>
                         System Analysis Active
                       </span>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ color: 'rgba(255,255,255,0.4)', fontFamily: "'JetBrains Mono', monospace", fontSize: '0.7rem', letterSpacing: '0.05em' }}>TARGET_HOST</div>
                      <div style={{ color: '#fff', fontFamily: "'JetBrains Mono', monospace", fontSize: '0.85rem', fontWeight: 500 }}>
                        {scan.target_url ? (() => { try { return new URL(scan.target_url).hostname; } catch { return scan.target_url; } })() : 'UNKNOWN'}
                      </div>
                    </div>
                  </div>

                  {/* Gigantic Percentage & Stats */}
                  <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
                    <div style={{ display: 'flex', alignItems: 'baseline' }}>
                      <div style={{ fontSize: '5rem', fontWeight: 800, fontFamily: "'Outfit', sans-serif", color: '#fff', lineHeight: 0.9, letterSpacing: '-0.03em', textShadow: '0 0 30px rgba(255,255,255,0.1)' }}>
                        {scan.progress_percent || 0}
                      </div>
                      <div style={{ fontSize: '2rem', fontWeight: 600, fontFamily: "'Outfit', sans-serif", color: '#8b5cf6', marginLeft: '0.2rem' }}>%</div>
                    </div>
                    <div style={{ textAlign: 'right', fontFamily: "'JetBrains Mono', monospace", paddingBottom: '0.5rem' }}>
                       <div style={{ color: '#fff', fontSize: '1.5rem', fontWeight: 600 }}>{scan.scanned_endpoints}<span style={{ color: 'rgba(255,255,255,0.3)' }}> / {scan.total_endpoints || '...'}</span></div>
                       <div style={{ color: '#8b5cf6', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', marginTop: '0.2rem' }}>Endpoints Parsed</div>
                    </div>
                  </div>

                  {/* Advanced Segmented Progress Bar */}
                  <div style={{
                    height: '6px',
                    background: 'rgba(0,0,0,0.5)',
                    borderRadius: '999px',
                    overflow: 'hidden',
                    position: 'relative',
                    border: '1px solid rgba(255,255,255,0.05)',
                  }}>
                    <div style={{
                      position: 'absolute',
                      top: 0, left: 0, bottom: 0,
                      width: `${scan.progress_percent || 0}%`,
                      background: 'linear-gradient(90deg, #3b82f6, #8b5cf6, #06b6d4, #3b82f6)',
                      backgroundSize: '200% 100%',
                      animation: 'gradientShift 2s linear infinite',
                      boxShadow: '0 0 20px rgba(6, 182, 212, 0.6)',
                      transition: 'width 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
                      borderRadius: '999px',
                    }} />
                  </div>
                  
                  {/* Console Output */}
                  <div style={{
                    background: 'rgba(0,0,0,0.4)',
                    border: '1px solid rgba(255,255,255,0.05)',
                    borderRadius: '8px',
                    padding: '1rem',
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: '0.75rem',
                    lineHeight: 1.6,
                    color: 'rgba(255,255,255,0.5)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.4rem',
                    boxShadow: 'inset 0 0 20px rgba(0,0,0,0.5)',
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span>&gt; Initializing security probing engines...</span>
                      <span style={{ color: '#10b981' }}>[COMPLETED]</span>
                    </div>
                    {scan.total_endpoints > 0 && (
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span>&gt; Mapping API surface & routes...</span>
                        <span style={{ color: '#10b981' }}>[DETECTED {scan.total_endpoints}]</span>
                      </div>
                    )}
                    <div style={{ display: 'flex', justifyContent: 'space-between', opacity: 0.8 }}>
                      <span style={{ animation: 'terminalPulse 1.5s infinite' }}>
                        &gt; Conducting vulnerability assessment on endpoint {scan.total_endpoints > 0 ? Math.min(scan.scanned_endpoints + 1, scan.total_endpoints) : 1}...
                      </span>
                      <span style={{ color: '#06b6d4' }}>[TESTING]</span>
                    </div>
                  </div>
                </div>

                <style>{`
                  @keyframes scanSweep {
                    0% { top: '-20%'; opacity: 0; }
                    10% { opacity: 1; }
                    90% { opacity: 1; }
                    100% { top: '100%'; opacity: 0; }
                  }
                  @keyframes activeBlink {
                    0%, 100% { opacity: 1; box-shadow: 0 0 12px #06b6d4; }
                    50% { opacity: 0.4; box-shadow: 0 0 2px #06b6d4; }
                  }
                  @keyframes gradientShift {
                    0% { background-position: 100% 0; }
                    100% { background-position: -100% 0; }
                  }
                  @keyframes terminalPulse {
                    0%, 100% { opacity: 0.7; }
                    50% { opacity: 1; color: #fff; }
                  }
                `}</style>
              </div>
            )}

            {/* Failed state */}
            {isFailed && (
              <div style={{
                padding: '1.5rem 2rem',
                background: 'rgba(220,38,38,0.06)',
                border: '1px solid rgba(220,38,38,0.2)',
                borderRadius: '12px',
                marginBottom: '2rem',
              }}>
                <div style={{
                  fontSize: '1.1rem',
                  fontWeight: 700,
                  color: '#dc2626',
                  marginBottom: '0.75rem',
                  fontFamily: "'Outfit', sans-serif",
                }}>
                  ❌ Scan Failed
                </div>
                <div style={{
                  fontSize: '0.85rem',
                  color: '#fca5a5',
                  fontFamily: "'JetBrains Mono', monospace",
                  background: 'rgba(0,0,0,0.2)',
                  padding: '1rem',
                  borderRadius: '6px',
                  marginBottom: '1.5rem',
                  border: '1px solid rgba(220,38,38,0.1)',
                  whiteSpace: 'pre-wrap',
                }}>
                  {scan.error_message || 'An unexpected error occurred during the scan.'}
                </div>
                <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center' }}>
                  <button
                    onClick={() => navigate('/')}
                    style={{
                      padding: '0.6rem 1.5rem',
                      borderRadius: '8px',
                      border: '1px solid rgba(220,38,38,0.3)',
                      background: 'rgba(220,38,38,0.1)',
                      color: '#fca5a5',
                      fontSize: '0.85rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      fontFamily: "'Outfit', sans-serif",
                      transition: 'all 0.2s',
                    }}
                  >
                    ← Try Again
                  </button>
                  <div style={{ width: '1px', height: '24px', background: 'rgba(255,255,255,0.1)', margin: '0 0.5rem' }} />
                  {[
                    { label: 'Try Petstore API', url: 'https://petstore3.swagger.io/api/v3/openapi.json' },
                    { label: 'Try JSONPlaceholder', url: 'https://jsonplaceholder.typicode.com' },
                    { label: 'Try GitHub API', url: 'https://api.github.com' },
                    { label: 'Try ReqRes', url: 'https://reqres.in/api' }
                  ].map(ex => (
                    <button
                      key={ex.label}
                      onClick={() => handleTryExample(ex.url)}
                      disabled={!!startingExample}
                      style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '6px',
                        border: '1px solid rgba(99,102,241,0.3)',
                        background: startingExample === ex.url ? 'rgba(99,102,241,0.2)' : 'rgba(99,102,241,0.1)',
                        color: '#a5b4fc',
                        fontSize: '0.8rem',
                        fontWeight: 500,
                        cursor: startingExample ? 'not-allowed' : 'pointer',
                        fontFamily: "'Outfit', sans-serif",
                        transition: 'all 0.2s',
                      }}
                      onMouseEnter={e => { if(!startingExample) e.target.style.background = 'rgba(99,102,241,0.2)'; }}
                      onMouseLeave={e => { if(!startingExample) e.target.style.background = 'rgba(99,102,241,0.1)'; }}
                    >
                      {startingExample === ex.url ? 'Starting...' : ex.label}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Complete state */}
            {isComplete && (
              <>
                {/* Risk score + summary */}
                <div style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '2rem',
                  marginBottom: '2.5rem',
                }}>
                  <RiskScore score={scan.overall_risk_score} label={scan.risk_label} />
                  <SummaryCards findings={scan.findings} />
                </div>

                {/* Download buttons */}
                <div style={{
                  display: 'flex',
                  gap: '0.75rem',
                  justifyContent: 'center',
                  marginBottom: '2rem',
                  flexWrap: 'wrap',
                }}>
                  <a
                    href={getPdfReportUrl(jobId)}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      padding: '0.6rem 1.25rem',
                      borderRadius: '8px',
                      border: '1px solid rgba(220,38,38,0.3)',
                      background: 'rgba(220,38,38,0.08)',
                      color: '#fca5a5',
                      fontSize: '0.82rem',
                      fontWeight: 600,
                      fontFamily: "'Outfit', sans-serif",
                      textDecoration: 'none',
                      transition: 'all 0.2s',
                    }}
                  >
                    📄 Download PDF Report
                  </a>
                  <button
                    onClick={handleJsonDownload}
                    style={{
                      padding: '0.6rem 1.25rem',
                      borderRadius: '8px',
                      border: '1px solid rgba(99,102,241,0.3)',
                      background: 'rgba(99,102,241,0.08)',
                      color: '#a5b4fc',
                      fontSize: '0.82rem',
                      fontWeight: 600,
                      fontFamily: "'Outfit', sans-serif",
                      cursor: 'pointer',
                      transition: 'all 0.2s',
                    }}
                  >
                    📋 Download JSON Report
                  </button>
                </div>

                {/* Findings */}
                {scan.findings?.length === 0 ? (
                  <div style={{
                    textAlign: 'center',
                    padding: '2.5rem',
                    background: 'rgba(22,163,106,0.06)',
                    border: '1px solid rgba(22,163,106,0.15)',
                    borderRadius: '12px',
                  }}>
                    <div style={{ fontSize: '2.5rem', marginBottom: '0.75rem' }}>✅</div>
                    <div style={{
                      fontSize: '1.2rem',
                      fontWeight: 700,
                      color: '#16a34a',
                      fontFamily: "'Outfit', sans-serif",
                      marginBottom: '0.5rem',
                    }}>
                      No Vulnerabilities Detected
                    </div>
                    <div style={{
                      fontSize: '0.9rem',
                      color: 'rgba(255,255,255,0.45)',
                      fontFamily: "'Outfit', sans-serif",
                    }}>
                      Your API looks secure! No issues were found during this scan.
                    </div>
                  </div>
                ) : (
                  <div>
                    <h2 style={{
                      fontSize: '1rem',
                      fontWeight: 700,
                      fontFamily: "'Outfit', sans-serif",
                      color: 'rgba(255,255,255,0.6)',
                      textTransform: 'uppercase',
                      letterSpacing: '0.08em',
                      marginBottom: '1rem',
                    }}>
                      Findings ({scan.findings.length})
                    </h2>
                    <FindingsTable findings={scan.findings} loading={false} />
                  </div>
                )}
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}
