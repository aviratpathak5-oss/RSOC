import React from 'react';
import { Link } from 'react-router-dom';

const navStyle = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '0 2rem',
  height: '64px',
  background: 'linear-gradient(135deg, #0a0a1a 0%, #1a1a2e 100%)',
  borderBottom: '1px solid rgba(255,255,255,0.06)',
  fontFamily: "'Outfit', sans-serif",
  position: 'sticky',
  top: 0,
  zIndex: 100,
  backdropFilter: 'blur(12px)',
};

const logoStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.5rem',
  textDecoration: 'none',
  color: '#f0f0f0',
  fontSize: '1.25rem',
  fontWeight: 700,
  letterSpacing: '-0.02em',
};

const linksStyle = {
  display: 'flex',
  gap: '1.5rem',
  alignItems: 'center',
};

const linkStyle = {
  color: 'rgba(255,255,255,0.65)',
  textDecoration: 'none',
  fontSize: '0.9rem',
  fontWeight: 500,
  transition: 'color 0.2s',
  fontFamily: "'Outfit', sans-serif",
};

export default function Navbar() {
  return (
    <nav style={navStyle}>
      <Link to="/" style={logoStyle}>
        <span style={{ fontSize: '1.5rem' }}>🔐</span>
        <span>API-Shield</span>
      </Link>
      <div style={linksStyle}>
        <Link to="/" style={linkStyle}
          onMouseEnter={e => e.target.style.color = '#fff'}
          onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.65)'}>
          Home
        </Link>
        <a href="https://github.com" target="_blank" rel="noopener noreferrer" style={linkStyle}
          onMouseEnter={e => e.target.style.color = '#fff'}
          onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.65)'}>
          Docs
        </a>
      </div>
    </nav>
  );
}
