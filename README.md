# EcoFlix

Catálogo de recursos educacionais abertos sobre sustentabilidade para jovens do ensino médio, com experiência inspirada em plataformas de streaming: cada **trilho** é um Objetivo de Desenvolvimento Sustentável (ODS) e cada card mostra **a ciência por trás** do conteúdo.

Atividade prática da seleção PCI-DD – Desenvolvimento Web/API (Ibict).

- **API REST** em Python (FastAPI) com SQLite, filtros, paginação, busca sem acentos e erros padronizados.
- **Página web acessível** (HTML, CSS e JavaScript sem framework), seguindo a WCAG 2.2 nível AA.
- **Documentação** OpenAPI automática em `/docs` e testes automatizados com pytest.

## Como executar

Requisitos: Python 3.11 ou superior.

```bash
cd api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abra:

- Catálogo: http://localhost:8000
- Documentação da API (Swagger): http://localhost:8000/docs

O banco SQLite é criado e populado automaticamente com 14 recursos ao iniciar a API.

### Com Docker (opcional)

```bash
docker compose up --build
```

## Testes

```bash
cd api
pytest
```

Os testes usam um banco temporário e cobrem paginação, filtros, detalhe, 404, validações (422) e busca sem acentos.

## Endpoints

| Método e rota | Descrição | Parâmetros |
| --- | --- | --- |
| `GET /api/v1/recursos` | Lista paginada | `tema`, `formato`, `idade`, `page`, `page_size` (máx. 50) |
| `GET /api/v1/recursos/{id}` | Detalhe de um recurso | — |
| `GET /api/v1/busca` | Busca por palavra-chave | `q` (obrigatório) + os mesmos filtros |
| `GET /api/v1/temas` | ODS com total de recursos | — |
| `GET /api/v1/formatos` | Formatos aceitos | — |
| `GET /api/v1/health` | Verificação de saúde | — |

Exemplos:

```bash
curl "http://localhost:8000/api/v1/recursos?tema=ods-13&formato=simulador&page_size=5"
curl "http://localhost:8000/api/v1/busca?q=agua"
curl "http://localhost:8000/api/v1/recursos/9999"   # 404 em application/problem+json
```

Listas retornam sempre o mesmo envelope:

```json
{ "items": [ ... ], "meta": { "page": 1, "page_size": 12, "total": 14, "total_pages": 2 } }
```

Erros seguem o formato Problem Details (RFC 9457):

```json
{ "type": "about:blank", "title": "Not Found", "status": 404, "detail": "Recurso 9999 não encontrado." }
```

## Estrutura

```text
api/
  app/main.py            criação do app, CORS, tratamento de erros, arquivos estáticos
  app/database.py        esquema SQLite, índice FTS5 e carga do seed
  app/repository.py      todas as consultas SQL (parametrizadas)
  app/routers/recursos.py rotas finas: validação e resposta
  app/schemas.py         modelos Pydantic (documentação OpenAPI)
  seed/recursos.json     ODS e recursos de exemplo
  tests/                 testes com pytest
web/
  index.html             trilhos por ODS, filtros e resultados
  recurso.html           detalhe do recurso
  css/style.css          tema escuro com contraste verificado
  js/app.js              consumo da API
docs/decisoes.pdf        decisões técnicas (até 2 páginas)
```

## Modelo de dados

- `temas`: a taxonomia (ODS 6, 7, 12, 13 e 15), com slug, número, nome, descrição e cor oficial.
- `recursos`: título, descrição, tema, formato, faixa etária (`idade_min`, `idade_max`), link, licença, área da ciência, fonte e destaque.
- `recursos_fts`: índice de busca textual FTS5 com `remove_diacritics`, para que "agua" encontre "água".

## Acessibilidade

- Link para pular ao conteúdo, `lang="pt-BR"`, hierarquia de títulos e landmarks.
- Trilhos são listas semânticas dentro de seções nomeadas; navegação completa por teclado.
- Foco visível de 3 px em amarelo, contraste mínimo de 4,5:1 nos textos e 3:1 nos componentes.
- Resultado dos filtros anunciado em região `role="status"`; na paginação o foco vai ao título dos resultados.
- Alvos de no mínimo 44×44 px, reflow para lista vertical em telas estreitas e zoom de 400%.
- Respeito a `prefers-reduced-motion` e ao modo de alto contraste do Windows.
- Na página de detalhe, o foco vai para o título do recurso ao carregar.

## Recursos de exemplo

Simulações PhET (Universidade do Colorado, licença CC BY 4.0) e páginas dos ODS da ONU Brasil. A curadoria definitiva caberá aos pesquisadores do projeto.

## Uso de inteligência artificial

Usei o Claude (Anthropic) como assistente para gerar a base do código, dos testes e da documentação. Revisei, executei e testei todo o conteúdo, e sou capaz de explicar cada decisão.
