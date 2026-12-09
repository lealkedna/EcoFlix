"""Modelos de saída da API (Pydantic)."""
from enum import Enum

from pydantic import BaseModel, Field


class Formato(str, Enum):
    video = "video"
    jogo = "jogo"
    texto = "texto"
    podcast = "podcast"
    infografico = "infografico"
    simulador = "simulador"


class Tema(BaseModel):
    id: int
    slug: str = Field(examples=["ods-13"])
    numero_ods: int
    nome: str
    descricao: str
    cor: str = Field(description="Cor oficial do ODS, usada só como acento visual")


class TemaComTotal(Tema):
    total_recursos: int


class Recurso(BaseModel):
    id: int
    titulo: str
    descricao: str
    tema: Tema
    formato: Formato
    idade_min: int
    idade_max: int
    link: str
    licenca: str
    area_ciencia: str = Field(description="Área do conhecimento científico do recurso")
    fonte: str = Field(description="Instituição que produziu o recurso")
    destaque: bool


class Meta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class ListaRecursos(BaseModel):
    items: list[Recurso]
    meta: Meta


class Problema(BaseModel):
    """Erro no formato Problem Details (RFC 9457)."""
    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
