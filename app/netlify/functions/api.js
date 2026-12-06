// Netlify Function entry: reuses the same Express app. DB schema/seed run once per cold start.
const serverless = require('serverless-http');
const { createApp } = require('../../server');

let handler;
exports.handler = async (event, context) => {
  if (!handler) {
    const { app } = await createApp();
    handler = serverless(app, { binary: ['multipart/form-data'] });
  }
  // Requests arrive via the /api/* rewrite; normalise the function path back to /api/...
  event.path = (event.path || '').replace(/^\/\.netlify\/functions\/api/, '/api');
  return handler(event, context);
};
