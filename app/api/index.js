// Vercel serverless entry: reuses the same Express app; DB schema/seed run once per cold start.
const { createApp } = require('../server');

let ready;
module.exports = async (req, res) => {
  ready = ready || createApp().catch((e) => { ready = null; throw e; });
  const { app } = await ready;
  return app(req, res);
};
