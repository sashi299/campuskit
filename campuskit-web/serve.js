#!/usr/bin/env node
/* Tiny zero-dependency static file server for CampusKit.
 * Usage: node serve.js [port]   (default 4173)
 */
const http = require('http')
const fs = require('fs')
const path = require('path')

const root = __dirname
const port = Number(process.argv[2] || process.env.PORT || 4173)
const types = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.md': 'text/markdown; charset=utf-8'
}

http
  .createServer((req, res) => {
    let rel = decodeURIComponent((req.url || '/').split('?')[0])
    if (rel === '/') rel = '/index.html'
    const file = path.normalize(path.join(root, rel))
    if (!file.startsWith(root)) {
      res.writeHead(403)
      return res.end('Forbidden')
    }
    fs.readFile(file, (err, buf) => {
      if (err) {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' })
        return res.end('Not found')
      }
      res.writeHead(200, {
        'Content-Type': types[path.extname(file).toLowerCase()] || 'application/octet-stream',
        'Cache-Control': 'no-store'
      })
      res.end(buf)
    })
  })
  .listen(port, '127.0.0.1', () => {
    console.log('CampusKit is running at http://localhost:' + port)
  })
