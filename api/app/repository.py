"""Consultas SQL. As rotas não escrevem SQL; tudo passa por aqui."""
import re
import sqlite3

SELECT_RECURSO = """
SELECT r.*, t.slug AS t_slug, t.numero_ods AS t_numero_ods, t.nome AS t_nome,
       t.descricao AS t_descricao, t.cor AS t_cor
FROM recursos r JOIN temas t ON t.id = r.tema_id
"""


def _to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "titulo": row["titulo"],
        "descricao": row["descricao"],
        "formato": row["formato"],
        "idade_min": row["idade_min"],
        "idade_max": row["idade_max"],
        "link": row["link"],
        "licenca": row["licenca"],
        "area_ciencia": row["area_ciencia"],
        "fonte": row["fonte"],
        "destaque": bool(row["destaque"]),
        "tema": {
            "id": row["tema_id"],
            "slug": row["t_slug"],
            "numero_ods": row["t_numero_ods"],
            "nome": row["t_nome"],
            "descricao": row["t_descricao"],
            "cor": row["t_cor"],
        },
    }


def fts_query(q: str) -> str:
    """Transforma o texto do usuário em consulta FTS5 segura: cada palavra vira prefixo entre aspas."""
    palavras = re.findall(r"\w+", q, flags=re.UNICODE)
    return " ".join(f'"{p}"*' for p in palavras)


def listar(conn, *, tema=None, formato=None, idade=None, q=None, page=1, page_size=12):
    where, params = [], []
    if tema:
        where.append("t.slug = ?")
        params.append(tema)
    if formato:
        where.append("r.formato = ?")
        params.append(formato)
    if idade is not None:
        where.append("? BETWEEN r.idade_min AND r.idade_max")
        params.append(idade)
    if q:
        where.append("r.id IN (SELECT rowid FROM recursos_fts WHERE recursos_fts MATCH ?)")
        params.append(fts_query(q))

    clausula = f"WHERE {' AND '.join(where)}" if where else ""
    total = conn.execute(
        f"SELECT COUNT(*) FROM recursos r JOIN temas t ON t.id = r.tema_id {clausula}", params
    ).fetchone()[0]
    rows = conn.execute(
        f"{SELECT_RECURSO} {clausula} ORDER BY r.destaque DESC, r.titulo LIMIT ? OFFSET ?",
        [*params, page_size, (page - 1) * page_size],
    ).fetchall()
    return [_to_dict(r) for r in rows], total


def obter(conn, recurso_id: int):
    row = conn.execute(f"{SELECT_RECURSO} WHERE r.id = ?", (recurso_id,)).fetchone()
    return _to_dict(row) if row else None


def tema_existe(conn, slug: str) -> bool:
    return conn.execute("SELECT 1 FROM temas WHERE slug = ?", (slug,)).fetchone() is not None


def listar_temas(conn):
    rows = conn.execute(
        """SELECT t.*, COUNT(r.id) AS total_recursos
           FROM temas t LEFT JOIN recursos r ON r.tema_id = t.id
           GROUP BY t.id ORDER BY t.numero_ods"""
    ).fetchall()
    return [dict(r) for r in rows]
