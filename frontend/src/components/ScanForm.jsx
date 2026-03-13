import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { submitScan, uploadSpec, getDemoScan } from '../api';

function validateTarget(url) {
  if (!url.trim()) {
    return { valid: false, error: 'Please enter a URL.' };
  }
  if (url.includes(' ')) {
    return { valid: false, error: 'URL cannot contain spaces.' };
  }
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    return { valid: false, error: 'URL must start with https:// or http://' };
  }
  try {
    const parsed = new URL(url);
    if (!parsed.hostname.includes('.') && parsed.hostname !== 'localhost') {
      return { valid: false, error: 'Invalid domain. Use a full URL like https://api.example.com' };
    }
    const isSpec = url.endsWith('.json') || url.endsWith('.yaml') || url.endsWith('.yml');
    return { valid: true, isSpec };
  } catch {
    return { valid: false, error: 'Invalid URL format. Example: https://api.example.com/openapi.json' };
  }
}

const EXAMPLES = [
  { label: 'Petstore API', url: 'https://petstore3.swagger.io/api/v3/openapi.json' },
  { label: 'JSONPlaceholder', url: 'https://jsonplaceholder.typicode.com' },
  { label: 'GitHub API', url: 'https://api.github.com' },
  { label: 'ReqRes', url: 'https://reqres.in/api' },
];

export default function ScanForm() {
  const [tab, setTab] = useState('url');
  const [url, setUrl] = useState('');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [hint, setHint] = useState(null); // { type: 'success' | 'warning', text }
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef(null);
  const navigate = useNavigate();

  const handleUrlChange = (val) => {
    setUrl(val);
    setError('');
    setHint(null);
    if (!val.trim()) return;

    const result = validateTarget(val.trim());
    if (!result.valid) {
      setError(result.error);
    } else if (result.isSpec) {
      setHint({ type: 'success', text: 'OpenAPI spec URL detected ✓' });
    } else {
      setHint({
        type: 'warning',
        text: 'No OpenAPI spec found at root. Scanner will automatically search for API endpoints.',
      });
    }
  };

  const handleUrlSubmit = async () => {
    const result = validateTarget(url.trim());
    if (!result.valid) {
      setError(result.error);
      return;
    }
    setError('');
    setLoading(true);
    try {
      const res = await submitScan(url.trim());
      navigate(`/scan/${res.job_id}`);
    } catch (e) {
      const detail = e?.response?.data?.detail;
      setError(typeof detail === 'object' ? detail.message || JSON.stringify(detail) : detail || 'Failed to start scan.');
    }
    setLoading(false);
  };

  const handleFileSubmit = async () => {
    if (!file) return setError('Please select a file.');
    setError('');
    setLoading(true);
    try {
      const res = await uploadSpec(file);
      navigate(`/scan/${res.job_id}`);
    } catch (e) {
      const detail = e?.response?.data?.detail;
      setError(typeof detail === 'object' ? detail.message || JSON.stringify(detail) : detail || 'Failed to upload spec.');
    }
    setLoading(false);
  };

  const handleDemo = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await getDemoScan();
      navigate(`/scan/${res.job_id}`);
    } catch {
      setError('Failed to load demo.');
    }
    setLoading(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f && (f.name.endsWith('.json') || f.name.endsWith('.yaml') || f.name.endsWith('.yml'))) {
      setFile(f);
      setError('');
    } else {
      setError('Only .json and .yaml files are accepted.');
    }
  };

  const isUrlValid = url.trim() && validateTarget(url.trim()).valid;

  return (
    <div style={{
      background: 'rgba(255,255,255,0.03)',
      border: '1px solid rgba(255,255,255,0.06)',
      borderRadius: '16px',
      padding: '2rem',
      maxWidth: '600px',
      width: '100%',
      fontFamily: "'Outfit', sans-serif",
      backdropFilter: 'blur(6px)',
    }}>
      {/* Tabs */}
      <div style={{
        display: 'flex',
        gap: '0.25rem',
        marginBottom: '1.5rem',
        background: 'rgba(255,255,255,0.04)',
        borderRadius: '10px',
        padding: '0.25rem',
      }}>
        {[
          { key: 'url', label: '🌐 Scan URL' },
          { key: 'upload', label: '📄 Upload Spec' },
        ].map(t => (
          <button key={t.key} onClick={() => { setTab(t.key); setError(''); setHint(null); }} style={{
            flex: 1,
            padding: '0.6rem 1rem',
            borderRadius: '8px',
            border: 'none',
            background: tab === t.key ? 'rgba(255,255,255,0.1)' : 'transparent',
            color: tab === t.key ? '#fff' : 'rgba(255,255,255,0.5)',
            fontSize: '0.85rem',
            fontWeight: 600,
            cursor: 'pointer',
            fontFamily: "'Outfit', sans-serif",
            transition: 'all 0.2s',
          }}>
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      {tab === 'url' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <input
            type="text"
            placeholder="https://api.example.com/openapi.json"
            value={url}
            onChange={e => handleUrlChange(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && isUrlValid && handleUrlSubmit()}
            style={{
              padding: '0.8rem 1rem',
              borderRadius: '10px',
              border: `1px solid ${error ? 'rgba(220,38,38,0.4)' : 'rgba(255,255,255,0.1)'}`,
              background: 'rgba(0,0,0,0.2)',
              color: '#e0e0e0',
              fontSize: '0.9rem',
              fontFamily: "'JetBrains Mono', monospace",
              outline: 'none',
              transition: 'border-color 0.2s',
            }}
            onFocus={e => { if (!error) e.target.style.borderColor = 'rgba(99,102,241,0.5)'; }}
            onBlur={e => { if (!error) e.target.style.borderColor = 'rgba(255,255,255,0.1)'; }}
          />

          {/* Helper text */}
          <div style={{
            fontSize: '0.72rem',
            color: 'rgba(255,255,255,0.3)',
            lineHeight: 1.4,
            fontFamily: "'Outfit', sans-serif",
          }}>
            Enter the base URL of the API or an OpenAPI/Swagger spec URL (.json/.yaml). Must start with https://
          </div>

          {/* Hint (success/warning) */}
          {hint && !error && (
            <div style={{
              padding: '0.5rem 0.75rem',
              borderRadius: '6px',
              fontSize: '0.78rem',
              lineHeight: 1.4,
              background: hint.type === 'success' ? 'rgba(22,163,106,0.08)' : 'rgba(217,119,6,0.08)',
              border: `1px solid ${hint.type === 'success' ? 'rgba(22,163,106,0.2)' : 'rgba(217,119,6,0.2)'}`,
              color: hint.type === 'success' ? '#4ade80' : '#fbbf24',
            }}>
              {hint.text}
            </div>
          )}

          {/* Example chips */}
          <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
            {EXAMPLES.map(ex => (
              <button
                key={ex.label}
                onClick={() => handleUrlChange(ex.url)}
                style={{
                  padding: '0.3rem 0.7rem',
                  borderRadius: '6px',
                  border: '1px solid rgba(255,255,255,0.08)',
                  background: 'rgba(255,255,255,0.03)',
                  color: 'rgba(255,255,255,0.45)',
                  fontSize: '0.7rem',
                  fontWeight: 500,
                  cursor: 'pointer',
                  fontFamily: "'Outfit', sans-serif",
                  transition: 'all 0.15s',
                }}
                onMouseEnter={e => { e.target.style.background = 'rgba(99,102,241,0.1)'; e.target.style.color = '#a5b4fc'; e.target.style.borderColor = 'rgba(99,102,241,0.2)'; }}
                onMouseLeave={e => { e.target.style.background = 'rgba(255,255,255,0.03)'; e.target.style.color = 'rgba(255,255,255,0.45)'; e.target.style.borderColor = 'rgba(255,255,255,0.08)'; }}
              >
                {ex.label}
              </button>
            ))}
          </div>

          <button
            onClick={handleUrlSubmit}
            disabled={loading || !isUrlValid}
            style={{
              padding: '0.8rem 2rem',
              borderRadius: '10px',
              border: 'none',
              background: (loading || !isUrlValid) ? '#374151' : 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
              color: (loading || !isUrlValid) ? 'rgba(255,255,255,0.4)' : '#fff',
              fontSize: '0.95rem',
              fontWeight: 700,
              cursor: (loading || !isUrlValid) ? 'not-allowed' : 'pointer',
              fontFamily: "'Outfit', sans-serif",
              transition: 'all 0.2s',
              letterSpacing: '0.02em',
            }}
          >
            {loading ? '⏳ Scanning...' : '🚀 Start Scan'}
          </button>
        </div>
      )}

      {tab === 'upload' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div
            onClick={() => fileRef.current?.click()}
            onDrop={handleDrop}
            onDragOver={e => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            style={{
              padding: '2rem',
              borderRadius: '10px',
              border: `2px dashed ${dragOver ? '#6366f1' : 'rgba(255,255,255,0.12)'}`,
              background: dragOver ? 'rgba(99,102,241,0.06)' : 'rgba(0,0,0,0.15)',
              color: 'rgba(255,255,255,0.5)',
              fontSize: '0.85rem',
              textAlign: 'center',
              cursor: 'pointer',
              transition: 'all 0.2s',
              fontFamily: "'Outfit', sans-serif",
            }}
          >
            <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>📁</div>
            {file ? (
              <span style={{ color: '#8b5cf6', fontWeight: 600 }}>{file.name}</span>
            ) : (
              <span>Drag & drop a .json or .yaml OpenAPI spec, or click to browse</span>
            )}
            <input
              ref={fileRef}
              type="file"
              accept=".json,.yaml,.yml"
              style={{ display: 'none' }}
              onChange={e => { setFile(e.target.files[0] || null); setError(''); }}
            />
          </div>
          <button
            onClick={handleFileSubmit}
            disabled={loading}
            style={{
              padding: '0.8rem 2rem',
              borderRadius: '10px',
              border: 'none',
              background: loading ? '#374151' : 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
              color: '#fff',
              fontSize: '0.95rem',
              fontWeight: 700,
              cursor: loading ? 'not-allowed' : 'pointer',
              fontFamily: "'Outfit', sans-serif",
              transition: 'all 0.2s',
            }}
          >
            {loading ? '⏳ Processing...' : '📤 Upload & Scan'}
          </button>
        </div>
      )}

      {/* Error */}
      {error && (
        <div style={{
          marginTop: '0.75rem',
          padding: '0.6rem 1rem',
          background: 'rgba(220,38,38,0.1)',
          border: '1px solid rgba(220,38,38,0.2)',
          borderRadius: '8px',
          color: '#fca5a5',
          fontSize: '0.82rem',
        }}>
          {error}
        </div>
      )}

      {/* Demo */}
      <div style={{
        marginTop: '1.25rem',
        paddingTop: '1rem',
        borderTop: '1px solid rgba(255,255,255,0.06)',
        textAlign: 'center',
      }}>
        <button
          onClick={handleDemo}
          disabled={loading}
          style={{
            padding: '0.5rem 1.5rem',
            borderRadius: '8px',
            border: '1px solid rgba(255,255,255,0.1)',
            background: 'transparent',
            color: 'rgba(255,255,255,0.55)',
            fontSize: '0.82rem',
            fontWeight: 500,
            cursor: loading ? 'not-allowed' : 'pointer',
            fontFamily: "'Outfit', sans-serif",
            transition: 'all 0.2s',
          }}
          onMouseEnter={e => { e.target.style.color = '#fff'; e.target.style.borderColor = 'rgba(255,255,255,0.2)'; }}
          onMouseLeave={e => { e.target.style.color = 'rgba(255,255,255,0.55)'; e.target.style.borderColor = 'rgba(255,255,255,0.1)'; }}
        >
          ⚡ Try Demo Scan
        </button>
      </div>
    </div>
  );
}
