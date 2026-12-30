const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT_DIR = path.resolve(__dirname);
const ASSETS_DIR = path.resolve(ROOT_DIR, 'assets');
const ALLOWED_ROOT_FILES = new Set(['index.html', 'favicon.png', 'manifest.json', 'sw.js']);
const PORT = Number(process.env.FRONTEND_PORT || process.env.PORT || 8000);

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.wav': 'audio/wav',
  '.mp4': 'video/mp4',
  '.ico': 'image/x-icon',
};

function resolveSafeStaticPath(rawUrl) {
  let decoded;
  try {
    decoded = decodeURIComponent((rawUrl || '/').split('?')[0]);
  } catch {
    return { error: 400 };
  }

  // Normalize slashes and block path traversal / hidden files / backend directory
  const rel = decoded.replace(/^\/+/, '');
  if (rel === '') {
    return { filePath: path.join(ROOT_DIR, 'index.html') };
  }

  if (rel.includes('..') || rel.startsWith('.') || rel.startsWith('backend')) {
    return { error: 403 };
  }

  const candidate = path.resolve(ROOT_DIR, rel);
  if (candidate.startsWith(ASSETS_DIR + path.sep)) {
    return { filePath: candidate };
  }

  if (ALLOWED_ROOT_FILES.has(rel)) {
    return { filePath: candidate };
  }

  // SPA fallback only for extension-less routes (e.g. /dashboard)
  if (!path.extname(rel)) {
    return { filePath: path.join(ROOT_DIR, 'index.html') };
  }

  return { error: 404 };
}

const server = http.createServer((req, res) => {
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Method Not Allowed');
    return;
  }

  const resolved = resolveSafeStaticPath(req.url);
  if (resolved.error) {
    res.writeHead(resolved.error, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end(resolved.error === 403 ? 'Forbidden' : resolved.error === 400 ? 'Bad Request' : 'File not found');
    return;
  }

  const extname = String(path.extname(resolved.filePath)).toLowerCase();
  const contentType = mimeTypes[extname] || 'application/octet-stream';

  fs.readFile(resolved.filePath, (error, content) => {
    if (error) {
      if (error.code === 'ENOENT') {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('File not found');
      } else {
        res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('Internal server error');
      }
    } else {
      res.writeHead(200, { 'Content-Type': contentType, 'Cache-Control': 'no-store' });
      res.end(req.method === 'HEAD' ? undefined : content);
    }
  });
});

server.listen(PORT, () => {
  console.log(`Server running at http://localhost:${PORT}/`);
});
