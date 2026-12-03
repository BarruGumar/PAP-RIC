// API da secção "Críticas e Feedback" do site privado (Cloudflare Worker + base de dados D1).
// Só corre depois da palavra-passe do site (o worker.js chama isto já com o cookie de acesso
// verificado), por isso tudo o que aqui está é privado da equipa.
//
// Quem escreveu o quê: cada browser recebe um cookie "site_autor" com um número aleatório
// (HttpOnly: o JavaScript da página não o consegue ler). Na base de dados guarda-se só o SHA-256
// desse número. Editar/eliminar só é permitido se o hash do cookie for o mesmo da publicação.
//
// Rotas (todas JSON):
//   GET    /api/feedback                    lista de publicações (+ nº de comentários)
//   POST   /api/feedback                    criar  {seccao, area, funcs[], titulo, texto, nome}
//   GET    /api/feedback/:id                publicação + comentários
//   PUT    /api/feedback/:id                editar a própria {seccao, area, funcs[], titulo, texto}
//   (funcs = pastas das funcionalidades referidas, até 6; na tabela ficam numa coluna, separadas por vírgulas)
//   DELETE /api/feedback/:id                eliminar a própria (e os comentários dela)
//   POST   /api/feedback/:id/comentarios    comentar ou responder {texto, nome, pai}
//   PUT    /api/comentarios/:id             editar o próprio comentário {texto}
//   DELETE /api/comentarios/:id             eliminar o próprio comentário

export const SECCOES = ['gostei', 'melhorar', 'sugestao', 'discussao'];
export const AREAS = ['lembretes', 'voz', 'conversa', 'rosto', 'memoria', 'cuidador',
  'musica', 'historias', 'hardware', 'desempenho', 'outras'];

const COOKIE_AUTOR = 'site_autor';
const MAX = { titulo: 120, texto: 5000, nome: 40, comentario: 3000, func: 60, funcs: 6 };

// Lista de funcionalidades: aceita array ou texto com vírgulas; só nomes de pasta simples, sem repetidos.
function listaFuncs(v) {
  const l = Array.isArray(v) ? v : String(v == null ? '' : v).split(',');
  return [...new Set(l.map(x => texto(x, MAX.func)).filter(x => /^[A-Za-z0-9_-]+$/.test(x)))].slice(0, MAX.funcs);
}

const ESQUEMA = [
  `CREATE TABLE IF NOT EXISTS publicacoes (
     id INTEGER PRIMARY KEY AUTOINCREMENT,
     seccao TEXT NOT NULL, area TEXT NOT NULL, func TEXT NOT NULL DEFAULT '',
     titulo TEXT NOT NULL, texto TEXT NOT NULL,
     autor_nome TEXT NOT NULL, autor_hash TEXT NOT NULL,
     criado INTEGER NOT NULL, editado INTEGER, atividade INTEGER NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS comentarios (
     id INTEGER PRIMARY KEY AUTOINCREMENT,
     pub_id INTEGER NOT NULL, pai_id INTEGER,
     texto TEXT NOT NULL, autor_nome TEXT NOT NULL, autor_hash TEXT NOT NULL,
     criado INTEGER NOT NULL, editado INTEGER, eliminado INTEGER NOT NULL DEFAULT 0)`,
  `CREATE INDEX IF NOT EXISTS ix_com_pub ON comentarios(pub_id)`,
];
let esquemaPronto = false;
async function prepararEsquema(db) {
  if (esquemaPronto) return;
  await db.batch(ESQUEMA.map(s => db.prepare(s)));
  esquemaPronto = true;
}

async function sha256(t) {
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t));
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('');
}
function lerCookie(pedido, nome) {
  const c = pedido.headers.get('Cookie') || '';
  const m = c.split(/;\s*/).find(p => p.startsWith(nome + '='));
  return m ? m.slice(nome.length + 1) : '';
}
function json(dados, status = 200, extra = {}) {
  return new Response(JSON.stringify(dados), { status, headers: Object.assign({
    'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' }, extra) });
}
const erro = (msg, status = 400) => json({ erro: msg }, status);

// Texto limpo: sem caracteres de controlo (menos \n e \t), sem espaços nas pontas, com limite.
function texto(v, max) {
  return String(v == null ? '' : v).replace(/\r\n?/g, '\n').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '').trim().slice(0, max);
}

function validarPublicacao(b) {
  const p = {
    seccao: texto(b.seccao, 20), area: texto(b.area, 20), func: listaFuncs(b.funcs != null ? b.funcs : b.func).join(','),
    titulo: texto(b.titulo, MAX.titulo), texto: texto(b.texto, MAX.texto),
  };
  if (!SECCOES.includes(p.seccao)) return [null, 'Escolhe uma secção.'];
  if (!AREAS.includes(p.area)) return [null, 'Escolhe uma área do projeto.'];
  if (p.titulo.length < 3) return [null, 'O título precisa de pelo menos 3 letras.'];
  if (p.texto.length < 3) return [null, 'Escreve um pouco mais no texto.'];
  return [p, null];
}

function publica(r, eu) {
  return { id: r.id, seccao: r.seccao, area: r.area, funcs: listaFuncs(r.func), titulo: r.titulo, texto: r.texto,
    autor: r.autor_nome, criado: r.criado, editado: r.editado, atividade: r.atividade,
    ncom: r.ncom || 0, meu: r.autor_hash === eu, ctexto: r.ctexto || '' };
}

export async function api(request, env, url) {
  if (!env.DB) return erro('A base de dados do feedback (D1) não está ligada ao site.', 503);
  await prepararEsquema(env.DB);
  const db = env.DB;

  // Pedidos que mudam dados: só da própria página (proteção contra outros sites).
  const metodo = request.method;
  if (metodo !== 'GET') {
    const origem = request.headers.get('Origin');
    if (origem && origem !== url.origin) return erro('Origem não permitida.', 403);
    if (!(request.headers.get('Content-Type') || '').includes('application/json') && metodo !== 'DELETE')
      return erro('Pedido inválido.', 415);
  }

  // Identidade do autor (cookie aleatório, criado na primeira vez).
  let token = lerCookie(request, COOKIE_AUTOR);
  const extra = {};
  if (!/^[0-9a-f]{32,64}$/.test(token)) {
    token = [...crypto.getRandomValues(new Uint8Array(24))].map(b => b.toString(16).padStart(2, '0')).join('');
    extra['Set-Cookie'] = `${COOKIE_AUTOR}=${token}; Path=/; Max-Age=${5 * 365 * 86400}; HttpOnly; Secure; SameSite=Lax`;
  }
  const eu = await sha256('site-autor-v1:' + token);
  const responder = (d, s = 200) => json(d, s, extra);

  let corpo = {};
  if (metodo === 'POST' || metodo === 'PUT') {
    try { corpo = await request.json(); } catch { return erro('JSON inválido.'); }
    if (!corpo || typeof corpo !== 'object') return erro('JSON inválido.');
  }
  const agora = Date.now();
  const partes = url.pathname.replace(/\/+$/, '').split('/').slice(2); // ['feedback', '12', 'comentarios']
  const id = partes[1] ? parseInt(partes[1], 10) : null;
  if (partes[1] && !(id > 0)) return erro('Não encontrado.', 404);

  // ---------- publicações ----------
  if (partes[0] === 'feedback' && !partes[1]) {
    if (metodo === 'GET') {
      // ctexto: o texto dos comentários, só para a pesquisa da página encontrar também o que se disse nas respostas.
      const { results } = await db.prepare(
        `SELECT p.*, (SELECT COUNT(*) FROM comentarios c WHERE c.pub_id = p.id AND c.eliminado = 0) AS ncom,
                (SELECT substr(group_concat(c.autor_nome || ': ' || c.texto, ' · '), 1, 4000) FROM comentarios c
                  WHERE c.pub_id = p.id AND c.eliminado = 0) AS ctexto
           FROM publicacoes p ORDER BY p.atividade DESC LIMIT 1000`).all();
      return responder({ publicacoes: results.map(r => publica(r, eu)) });
    }
    if (metodo === 'POST') {
      const [p, msg] = validarPublicacao(corpo); if (msg) return erro(msg);
      const nome = texto(corpo.nome, MAX.nome); if (nome.length < 2) return erro('Diz o teu nome (pelo menos 2 letras).');
      const r = await db.prepare(
        `INSERT INTO publicacoes (seccao, area, func, titulo, texto, autor_nome, autor_hash, criado, atividade)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING *`)
        .bind(p.seccao, p.area, p.func, p.titulo, p.texto, nome, eu, agora, agora).first();
      return responder({ publicacao: publica(r, eu) }, 201);
    }
    return erro('Método não suportado.', 405);
  }

  if (partes[0] === 'feedback' && id && !partes[2]) {
    const pub = await db.prepare('SELECT * FROM publicacoes WHERE id = ?').bind(id).first();
    if (!pub) return erro('Esta publicação já não existe.', 404);
    if (metodo === 'GET') {
      const { results } = await db.prepare('SELECT * FROM comentarios WHERE pub_id = ? ORDER BY criado ASC').bind(id).all();
      const coms = results.map(c => ({ id: c.id, pai: c.pai_id, criado: c.criado, editado: c.editado, eliminado: !!c.eliminado,
        texto: c.eliminado ? '' : c.texto, autor: c.eliminado ? '' : c.autor_nome, meu: !c.eliminado && c.autor_hash === eu }));
      pub.ncom = coms.filter(c => !c.eliminado).length;
      return responder({ publicacao: publica(pub, eu), comentarios: coms });
    }
    if (pub.autor_hash !== eu) return erro('Só quem escreveu esta publicação a pode alterar.', 403);
    if (metodo === 'PUT') {
      const [p, msg] = validarPublicacao(corpo); if (msg) return erro(msg);
      const r = await db.prepare(
        `UPDATE publicacoes SET seccao = ?, area = ?, func = ?, titulo = ?, texto = ?, editado = ? WHERE id = ? RETURNING *`)
        .bind(p.seccao, p.area, p.func, p.titulo, p.texto, agora, id).first();
      return responder({ publicacao: publica(r, eu) });
    }
    if (metodo === 'DELETE') {
      await db.batch([db.prepare('DELETE FROM comentarios WHERE pub_id = ?').bind(id),
                      db.prepare('DELETE FROM publicacoes WHERE id = ?').bind(id)]);
      return responder({ ok: true });
    }
    return erro('Método não suportado.', 405);
  }

  // ---------- comentários ----------
  if (partes[0] === 'feedback' && id && partes[2] === 'comentarios' && !partes[3]) {
    if (metodo !== 'POST') return erro('Método não suportado.', 405);
    const pub = await db.prepare('SELECT id FROM publicacoes WHERE id = ?').bind(id).first();
    if (!pub) return erro('Esta publicação já não existe.', 404);
    const t = texto(corpo.texto, MAX.comentario); if (t.length < 1) return erro('O comentário está vazio.');
    const nome = texto(corpo.nome, MAX.nome); if (nome.length < 2) return erro('Diz o teu nome (pelo menos 2 letras).');
    let pai = corpo.pai ? parseInt(corpo.pai, 10) : null;
    if (pai) {
      const p = await db.prepare('SELECT id FROM comentarios WHERE id = ? AND pub_id = ?').bind(pai, id).first();
      if (!p) return erro('O comentário a que querias responder já não existe.', 404);
    } else pai = null;
    const [r] = await db.batch([
      db.prepare(`INSERT INTO comentarios (pub_id, pai_id, texto, autor_nome, autor_hash, criado) VALUES (?, ?, ?, ?, ?, ?) RETURNING id`)
        .bind(id, pai, t, nome, eu, agora),
      db.prepare('UPDATE publicacoes SET atividade = ? WHERE id = ?').bind(agora, id),
    ]);
    return responder({ id: r.results[0].id }, 201);
  }

  if (partes[0] === 'comentarios' && id && !partes[2]) {
    const c = await db.prepare('SELECT * FROM comentarios WHERE id = ?').bind(id).first();
    if (!c || c.eliminado) return erro('Este comentário já não existe.', 404);
    if (c.autor_hash !== eu) return erro('Só quem escreveu este comentário o pode alterar.', 403);
    if (metodo === 'PUT') {
      const t = texto(corpo.texto, MAX.comentario); if (t.length < 1) return erro('O comentário está vazio.');
      await db.prepare('UPDATE comentarios SET texto = ?, editado = ? WHERE id = ?').bind(t, agora, id).run();
      return responder({ ok: true });
    }
    if (metodo === 'DELETE') {
      // Com respostas: fica "comentário eliminado" para a conversa continuar a fazer sentido.
      const filho = await db.prepare('SELECT id FROM comentarios WHERE pai_id = ? AND eliminado = 0 LIMIT 1').bind(id).first();
      if (filho) await db.prepare(`UPDATE comentarios SET eliminado = 1, texto = '', editado = ? WHERE id = ?`).bind(agora, id).run();
      else {
        await db.prepare('DELETE FROM comentarios WHERE id = ?').bind(id).run();
        // Se o pai já estava eliminado e ficou sem respostas, sai também (e assim por diante).
        let pai = c.pai_id;
        while (pai) {
          const p = await db.prepare('SELECT id, pai_id, eliminado FROM comentarios WHERE id = ?').bind(pai).first();
          if (!p || !p.eliminado) break;
          const resta = await db.prepare('SELECT id FROM comentarios WHERE pai_id = ? LIMIT 1').bind(pai).first();
          if (resta) break;
          await db.prepare('DELETE FROM comentarios WHERE id = ?').bind(pai).run();
          pai = p.pai_id;
        }
      }
      return responder({ ok: true });
    }
    return erro('Método não suportado.', 405);
  }

  return erro('Não encontrado.', 404);
}
