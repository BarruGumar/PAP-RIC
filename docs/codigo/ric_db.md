# `ric/db/`

SQLite local-first. `Database` abre `ric.db` sob `RIC_DATA_DIR` e cria o schema.

Tabelas:

- `lembretes` — schema A: tipo, crítico, diário, estado, `proximo_em`, `criado_por`, `avisos_feitos` (sem dose estruturada).
- `confirmacoes` — histórico leve confirmar/adiar.
- `perfil` — reservado chave/valor (etapa 2+).
- `gostos` — preferências (`categoria`, `valor`, `criado_em`); categorias: `musica`, `historia`, `comida`, `outro`.

`GostosStore` (`ric/db/gostos.py`): `add` / `listar`. Usado pelas tools LLM `guardar_gosto` / `listar_gostos`.

Sem rede; sem LLM no acesso à BD.
