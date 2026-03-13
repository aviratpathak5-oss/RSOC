import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import HomePage from './pages/HomePage';
import ScanResultsPage from './pages/ScanResultsPage';

export default function App() {
  return (
    <BrowserRouter>
      <div style={{
        minHeight: '100vh',
        background: '#0a0a14',
        margin: 0,
        padding: 0,
      }}>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/scan/:jobId" element={<ScanResultsPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
