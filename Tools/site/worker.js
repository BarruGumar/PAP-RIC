// Porta de entrada do site de provas (Cloudflare Worker com ficheiros estáticos, run_worker_first).
// Todos os pedidos (página, vídeos, fotos) passam por aqui. Sem o cookie certo, mostra o formulário
// da palavra-passe. A palavra-passe NÃO está no código: é um segredo do projeto no Cloudflare
// (SITE_PASSWORD), definido com Tools/scripts/PublicarSite.ps1 -NovaPalavraPasse. Os ficheiros vêm de env.ASSETS.
// /api/... (secção Críticas e Feedback) é tratado em feedback.js, com a base de dados D1 (env.DB).

import { api } from './feedback.js';

const COOKIE = 'site_acesso';
const DIAS = 30;

async function assinatura(segredo) {
  const chave = await crypto.subtle.importKey('raw', new TextEncoder().encode(segredo),
    { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign('HMAC', chave, new TextEncoder().encode('site-provas-v1'));
  return [...new Uint8Array(sig)].map(b => b.toString(16).padStart(2, '0')).join('');
}

function iguais(a, b) {            // comparação em tempo constante
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

function lerCookie(pedido, nome) {
  const c = pedido.headers.get('Cookie') || '';
  const m = c.split(/;\s*/).find(p => p.startsWith(nome + '='));
  return m ? m.slice(nome.length + 1) : '';
}

function formulario(erro) {
  const html = `<!doctype html><html lang="pt"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>RIC · Provas da PAP</title><style>
:root{color-scheme:dark;--f:#0b1018;--t:#f0f4f8;--m:#9aa7b6;--c:#111a28;--b:#223047;--a:#6ee9ff;--e:#ffb35c}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:radial-gradient(ellipse 120% 70% at 50% 0%,#111a28 0%,var(--f) 70%) var(--f);color:var(--t);font:16px "Segoe UI",system-ui,sans-serif;padding:16px;box-sizing:border-box}
form{background:var(--c);border:1px solid var(--b);border-radius:6px;padding:28px;width:100%;max-width:340px;box-sizing:border-box}
.m{display:flex;align-items:center;gap:12px;margin:0 0 6px}.m svg{width:54px;filter:drop-shadow(0 0 6px rgba(110,233,255,.35))}
.m b{font-size:26px;font-weight:800;letter-spacing:.14em}
h1{font-size:15px;font-weight:500;color:var(--m);margin:0 0 20px}
input,button{width:100%;box-sizing:border-box;font:inherit;padding:10px 12px;border-radius:4px}
input{border:1px solid var(--b);background:var(--f);color:inherit;margin-bottom:12px;caret-color:var(--a)}
input:focus{outline:2px solid var(--a);outline-offset:1px}
button{border:0;background:var(--a);color:#062028;font-weight:700;cursor:pointer}button:hover{background:#8ef0ff}
button:focus-visible{outline:2px solid var(--a);outline-offset:2px}
p{color:var(--e);margin:0 0 12px;font-size:14px}
</style></head><body><form method="post" action="/__entrar">
<div class="m"><svg viewBox="30 24 140 72" aria-hidden="true"><defs><radialGradient id="o" cx="42%" cy="36%" r="70%"><stop offset="0%" stop-color="#f2ffff"/><stop offset="35%" stop-color="#6ee9ff"/><stop offset="78%" stop-color="#2bb8d6"/><stop offset="100%" stop-color="#178aa8"/></radialGradient></defs><ellipse cx="62" cy="60" rx="26" ry="32" fill="url(#o)"/><ellipse cx="138" cy="60" rx="26" ry="32" fill="url(#o)"/></svg><b>RIC</b></div><h1>Provas da PAP · Pedro Albuquerque</h1>${erro ? '<p>Palavra-passe errada.</p>' : ''}
<input type="password" name="pw" placeholder="Palavra-passe" autofocus required>
<button>Entrar</button></form></body></html>`;
  return new Response(html, { status: 401, headers: { 'Content-Type': 'text/html; charset=utf-8',
    'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });
}

export default { async fetch(request, env) {
  const segredo = env.SITE_PASSWORD;
  if (!segredo) return new Response('Site sem palavra-passe definida (SITE_PASSWORD).', { status: 503 });
  const esperado = await assinatura(segredo);
  const url = new URL(request.url);

  if (url.pathname === '/__entrar' && request.method === 'POST') {
    const dados = await request.formData();
    if (!iguais(String(dados.get('pw') || ''), segredo)) return formulario(true);
    return new Response(null, { status: 303, headers: { Location: '/',
      'Set-Cookie': `${COOKIE}=${esperado}; Path=/; Max-Age=${DIAS * 86400}; HttpOnly; Secure; SameSite=Lax` } });
  }
  if (url.pathname === '/__sair') {
    return new Response(null, { status: 303, headers: { Location: '/',
      'Set-Cookie': `${COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax` } });
  }

  if (!iguais(lerCookie(request, COOKIE), esperado)) {
    if (url.pathname.startsWith('/api/')) return new Response(JSON.stringify({ erro: 'Sessão terminada: volta a entrar com a palavra-passe.' }),
      { status: 401, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });
    return formulario(false);
  }

  if (url.pathname.startsWith('/api/')) {
    try { return await api(request, env, url); }
    catch (e) { return new Response(JSON.stringify({ erro: 'Erro no servidor: ' + (e && e.message || e) }),
      { status: 500, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } }); }
  }

  const resposta = await env.ASSETS.fetch(request);
  const r = new Response(resposta.body, resposta);
  r.headers.set('X-Robots-Tag', 'noindex');
  // Logs do auto-teste: abrir no browser como texto (com acentos), em vez de descarregar.
  if (url.pathname.endsWith('.log') && resposta.ok) r.headers.set('Content-Type', 'text/plain; charset=utf-8');
  r.headers.set('Cache-Control', 'private, max-age=3600');   // nunca guardar em caches partilhadas
  return r;
} };
