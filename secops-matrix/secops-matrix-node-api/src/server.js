// Node API = system of record for assets & findings. Asks the Python service for risk scores.
const express = require('express');
const { Pool } = require('pg');

const app = express();
app.use(express.json());
const pool = new Pool({ connectionString: process.env.DATABASE_URL });   // injected from a Secret
const RISK_URL = process.env.RISK_URL || 'http://python-api:8000';

app.get('/healthz', (_req, res) => res.send('ok'));
app.get('/readyz', async (_req, res) => {
  try { await pool.query('select 1'); res.send('ready'); } catch { res.status(503).send('db down'); }
});

app.get('/api/findings', async (_req, res) => {
  const { rows } = await pool.query('select id, title, asset, likelihood, impact, risk_score from findings order by risk_score desc limit 200');
  res.json(rows);
});

app.post('/api/findings', async (req, res) => {
  const { title, asset, likelihood, impact } = req.body || {};
  if (!title || !asset) return res.status(400).json({ error: 'title and asset are required' });
  const r = await fetch(`${RISK_URL}/score`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ likelihood, impact }) });
  if (!r.ok) return res.status(502).json({ error: 'risk engine unavailable' });
  const { score } = await r.json();
  const { rows } = await pool.query(
    'insert into findings (title, asset, likelihood, impact, risk_score) values ($1,$2,$3,$4,$5) returning *',
    [title, asset, likelihood, impact, score]);
  res.status(201).json(rows[0]);
});

// Matrix view proxied from the Python service so the UI has one origin and one contract.
app.get('/api/risk/matrix', async (_req, res) => {
  const { rows } = await pool.query("select likelihood || ':' || impact as cell, count(*)::int as n from findings group by 1");
  res.json(Object.fromEntries(rows.map(r => [r.cell, r.n])));
});

if (require.main === module) app.listen(3000, () => console.log('node-api listening on 3000'));
module.exports = app;
