const express = require('express');
const { Pool } = require('pg');
const app = express();
const pool = new Pool({ connectionString: process.env.DATABASE_URL });
app.use(express.json());
app.get('/tasks', async (req, res) => {
  const { rows } = await pool.query('select * from tasks where owner_id = $1', [req.user.id]);
  res.json(rows);
});
app.post('/tasks', async (req, res) => {
  await pool.query('insert into tasks(owner_id, title) values ($1, $2)', [req.user.id, req.body.title]);
  res.status(201).end();
});
app.listen(3000);
