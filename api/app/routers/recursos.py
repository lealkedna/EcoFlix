"""Rotas do catálogo. Finas: validam entrada, chamam o repositório e montam a resposta."""
import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request

from .. import repository
from ..database import connect
from ..schemas import Formato, ListaRecursos, Problema, Recurso, TemaComTotal

router = APIRouter(prefix="/api/v1", tags=["Catálogo"])

ERROS = {422: {"model": Problema, "description": "Parâmetro inválido"}}


def get_conn(request: Request):
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


Conn = Annotated[object, Depends(get_conn)]
Page = Annotated[int, Query(ge=1, description="Página, a partir de 1")]
PageSize = Annotated[int, Query(ge=1, le=50, description="Itens por página (máximo 50)")]
TemaQ = Annotated[str | None, Query(description="Slug do ODS, ex.: ods-13", examples=["ods-13"])]
FormatoQ = Annotated[Formato | None, Query(description="Formato do recurso")]
IdadeQ = Annotated[int | None, Query(ge=5, le=25, description="Idade do estudante")]


def _paginar(conn, page, page_size, **filtros) -> dict:
    if filtros.get("tema") and not repository.tema_existe(conn, filtros["tema"]):
        raise HTTPException(422, f"Tema '{filtros['tema']}' não existe. Consulte /api/v1/temas.")
    fmt = filtros.get("formato")
    filtros["formato"] = fmt.value if fmt else None
    items, total = repository.listar(conn, page=page, page_size=page_size, **filtros)
    return {
        "items": items,
        "meta": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": math.ceil(total / page_size) if total else 0,
        },
    }


@router.get("/recursos", response_model=ListaRecursos, responses=ERROS,
            summary="Listar recursos com filtros e paginação")
def listar_recursos(conn: Conn, tema: TemaQ = None, formato: FormatoQ = None,
                    idade: IdadeQ = None, page: Page = 1, page_size: PageSize = 12):
    return _paginar(conn, page, page_size, tema=tema, formato=formato, idade=idade)


@router.get("/recursos/{recurso_id}", response_model=Recurso,
            responses={404: {"model": Problema, "description": "Recurso não encontrado"}},
            summary="Detalhe de um recurso")
def detalhar_recurso(conn: Conn, recurso_id: Annotated[int, Path(ge=1)]):
    recurso = repository.obter(conn, recurso_id)
    if recurso is None:
        raise HTTPException(404, f"Recurso {recurso_id} não encontrado.")
    return recurso


@router.get("/busca", response_model=ListaRecursos, responses=ERROS,
            summary="Buscar por palavra-chave (sem diferenciar acentos)")
def buscar(conn: Conn,
           q: Annotated[str, Query(min_length=2, max_length=100, description="Palavras-chave", examples=["agua"])],
           tema: TemaQ = None, formato: FormatoQ = None, idade: IdadeQ = None,
           page: Page = 1, page_size: PageSize = 12):
    if not repository.fts_query(q):
        raise HTTPException(422, "A busca precisa conter ao menos uma palavra.")
    return _paginar(conn, page, page_size, tema=tema, formato=formato, idade=idade, q=q)


@router.get("/temas", response_model=list[TemaComTotal], summary="Listar os ODS e o total de recursos de cada um")
def listar_temas(conn: Conn):
    return repository.listar_temas(conn)


@router.get("/formatos", response_model=list[str], summary="Listar os formatos aceitos")
def listar_formatos():
    return [f.value for f in Formato]
