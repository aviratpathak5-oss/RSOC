import axios from 'axios';

const BASE_URL = 'http://localhost:8000/api';

const client = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

export const submitScan = (targetUrl, specText) =>
  client.post('/scan', { target_url: targetUrl, spec_text: specText || null }).then(r => r.data);

export const uploadSpec = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return client.post('/scan/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }).then(r => r.data);
};

export const getScanResult = (jobId) =>
  client.get(`/scan/${jobId}`).then(r => r.data);

export const getRecentScans = () =>
  client.get('/scans').then(r => r.data);

export const deleteScan = (jobId) =>
  client.delete(`/scan/${jobId}`).then(r => r.data);

export const getDemoScan = () =>
  client.get('/demo').then(r => r.data);

export const getJsonReport = (jobId) =>
  client.get(`/report/${jobId}?format=json`).then(r => r.data);

export const getPdfReportUrl = (jobId) =>
  `${BASE_URL}/report/${jobId}?format=pdf`;
