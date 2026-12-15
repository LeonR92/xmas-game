// Serves the built frontend and proxies /api, /ws and /test to the backend, like Caddy will.
import { existsSync, statSync } from 'node:fs'
import { join, normalize } from 'node:path'
import type { ServerWebSocket } from 'bun'

const BACKEND = process.env.E2E_BACKEND ?? 'http://127.0.0.1:8765'
const PORT = Number(process.env.E2E_WEB_PORT ?? 4173)
const ROOT = join(import.meta.dir, '..', '.output', 'public')

interface Data {
  path: string
  client: string
  upstream?: WebSocket
  queue: Array<string | Buffer | ArrayBuffer>
}

const open = new Set<ServerWebSocket<Data>>()

const server = Bun.serve<Data>({
  port: PORT,
  async fetch(req, srv) {
    const url = new URL(req.url)
    if (url.pathname.startsWith('/ws/')) {
      const client = req.headers.get('x-e2e-client') ?? ''
      if (srv.upgrade(req, { data: { path: url.pathname, client, queue: [] } })) return undefined
      return new Response('upgrade failed', { status: 400 })
    }
    if (url.pathname === '/__e2e/drop') {
      // Simulates a dropped network for one client: closes its sockets abnormally.
      const client = url.searchParams.get('client') ?? ''
      let closed = 0
      for (const ws of open) {
        if (ws.data.client === client) {
          ws.close(1001, 'e2e drop')
          closed++
        }
      }
      return Response.json({ closed })
    }
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/test/')) {
      const upstream = await fetch(BACKEND + url.pathname + url.search, {
        method: req.method,
        headers: req.headers,
        body: req.method === 'GET' || req.method === 'HEAD' ? undefined : await req.arrayBuffer(),
      })
      return new Response(upstream.body, { status: upstream.status, headers: upstream.headers })
    }
    const safe = normalize(url.pathname).replace(/^(\.\.[/\\])+/, '')
    const file = join(ROOT, safe)
    if (file.startsWith(ROOT) && existsSync(file) && statSync(file).isFile()) return new Response(Bun.file(file))
    // Every other path is a client side route, for example /room/ABCD.
    return new Response(Bun.file(join(ROOT, '200.html')), { headers: { 'content-type': 'text/html' } })
  },
  websocket: {
    open(ws) {
      open.add(ws)
      const upstream = new WebSocket(BACKEND.replace(/^http/, 'ws') + ws.data.path)
      ws.data.upstream = upstream
      upstream.addEventListener('open', () => {
        for (const message of ws.data.queue) upstream.send(message)
        ws.data.queue = []
      })
      upstream.addEventListener('message', (event) => ws.send(event.data as string))
      upstream.addEventListener('close', (event) => {
        const code = event.code >= 3000 && event.code <= 4999 ? event.code : 1011
        ws.close(code, event.reason)
      })
    },
    message(ws, message) {
      const upstream = ws.data.upstream
      if (upstream && upstream.readyState === WebSocket.OPEN) upstream.send(message)
      else ws.data.queue.push(message)
    },
    close(ws) {
      open.delete(ws)
      ws.data.upstream?.close()
    },
  },
})

console.log(`e2e web server on http://localhost:${server.port}`)
