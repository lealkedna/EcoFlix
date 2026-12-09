"""Conexão com o SQLite, criação do esquema e carga dos dados de exemplo."""
import json
import sqlite3
from pathlib import Path

SEED_FILE = Path(__file__).resolve().parents[1] / "seed" / "recursos.json"

FORMATOS = ("video", "jogo", "texto", "podcast", "infografico", "simulador")

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS temas (
    id          INTEGER PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE,
    numero_ods  INTEGER NOT NULL UNIQUE,
    nome        TEXT NOT NULL,
    descricao   TEXT NOT NULL,
    cor         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recursos (
    id            INTEGER PRIMARY KEY,
    titulo        TEXT NOT NULL,
    descricao     TEXT NOT NULL,
    tema_id       INTEGER NOT NULL REFERENCES temas(id),
    formato       TEXT NOT NULL CHECK (formato IN {FORMATOS}),
    idade_min     INTEGER NOT NULL,
    idade_max     INTEGER NOT NULL,
    link          TEXT NOT NULL,
    licenca       TEXT NOT NULL,
    area_ciencia  TEXT NOT NULL,
    fonte         TEXT NOT NULL,
    destaque      INTEGER NOT NULL DEFAULT 0,
    CHECK (idade_min <= idade_max)
);

CREATE INDEX IF NOT EXISTS idx_recursos_tema ON recursos(tema_id);
CREATE INDEX IF NOT EXISTS idx_recursos_formato ON recursos(formato);

-- Busca textual: remove_diacritics faz "agua" encontrar "água".
CREATE VIRTUAL TABLE IF NOT EXISTS recursos_fts USING fts5(
    titulo, descricao, area_ciencia,
    content='recursos', content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    # Uma conexão por requisição; o FastAPI pode abrir e usar em threads diferentes do pool.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str) -> None:
    """Cria o esquema e carrega o seed. Idempotente: recria os dados a cada chamada."""
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.execute("DELETE FROM recursos")
        conn.execute("DELETE FROM temas")
        conn.executemany(
            "INSERT INTO temas (id, slug, numero_ods, nome, descricao, cor) "
            "VALUES (:id, :slug, :numero_ods, :nome, :descricao, :cor)",
            data["temas"],
        )
        conn.executemany(
            "INSERT INTO recursos (titulo, descricao, tema_id, formato, idade_min, idade_max, "
            "link, licenca, area_ciencia, fonte, destaque) VALUES (:titulo, :descricao, :tema_id, "
            ":formato, :idade_min, :idade_max, :link, :licenca, :area_ciencia, :fonte, :destaque)",
            data["recursos"],
        )
        conn.execute("INSERT INTO recursos_fts(recursos_fts) VALUES ('rebuild')")
