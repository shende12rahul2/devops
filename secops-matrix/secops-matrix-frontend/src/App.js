import React, { useEffect, useState } from 'react';

// All calls go through the nginx reverse proxy on the SAME origin: no CORS, no hardcoded hosts.
const API = '/api';
const LEVELS = ['low', 'medium', 'high', 'critical'];

export default function App() {
  const [findings, setFindings] = useState([]);
  const [matrix, setMatrix] = useState({});
  const [error, setError] = useState('');

  useEffect(() => {
    fetch(`${API}/findings`).then(r => r.json()).then(setFindings).catch(e => setError(String(e)));
    fetch(`${API}/risk/matrix`).then(r => r.json()).then(setMatrix).catch(e => setError(String(e)));
  }, []);

  return (
    <main style={{ fontFamily: 'system-ui', margin: '2rem auto', maxWidth: 900 }}>
      <h1>Secops-matrix</h1>
      {error && <p role="alert" style={{ color: 'crimson' }}>{error}</p>}
      <h2>Risk matrix (likelihood x impact)</h2>
      <table border="1" cellPadding="8" data-testid="matrix">
        <thead><tr><th></th>{LEVELS.map(i => <th key={i}>impact: {i}</th>)}</tr></thead>
        <tbody>{LEVELS.map(l => (
          <tr key={l}><th>likelihood: {l}</th>{LEVELS.map(i => <td key={i}>{matrix[`${l}:${i}`] ?? 0}</td>)}</tr>
        ))}</tbody>
      </table>
      <h2>Findings</h2>
      <ul>{findings.map(f => <li key={f.id}>[{f.risk_score}] {f.title} ({f.asset})</li>)}</ul>
    </main>
  );
}
