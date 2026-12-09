// EcoFlix – front-end sem framework. Todo texto vindo da API entra via textContent (sem innerHTML).
const API = "/api/v1";
const PAGE_SIZE = 12;

const FORMATOS = {
  video: "Vídeo", jogo: "Jogo", texto: "Texto", podcast: "Podcast",
  infografico: "Infográfico", simulador: "Simulador",
};

let temas = [];

// ---------- utilidades ----------
// Custom properties (--cor-ods) só funcionam com setProperty, não com Object.assign.
function aplicarEstilo(node, estilos) {
  for (const [k, v] of Object.entries(estilos)) node.style.setProperty(k, v);
}

function el(tag, attrs = {}, ...filhos) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style") aplicarEstilo(node, v);
    else if (k === "class") node.className = v;
    else node.setAttribute(k, v);
  }
  for (const f of filhos) if (f != null) node.append(f);
  return node;
}

async function getJSON(caminho, params = {}) {
  const url = new URL(API + caminho, location.origin);
  for (const [k, v] of Object.entries(params)) if (v !== "" && v != null) url.searchParams.set(k, v);
  const resp = await fetch(url);
  const corpo = await resp.json();
  if (!resp.ok) throw Object.assign(new Error(corpo.detail || corpo.title), { status: resp.status });
  return corpo;
}

const anunciar = (msg) => { document.getElementById("status").textContent = msg; };
const plural = (n, s, p) => `${n} ${n === 1 ? s : p}`;
const corOds = (tema) => ({ "--cor-ods": tema.cor });

function etiquetas(r) {
  return el("ul", { class: "etiquetas", "aria-label": "Características" },
    el("li", {}, FORMATOS[r.formato] || r.formato),
    el("li", {}, `${r.idade_min} a ${r.idade_max} anos`),
    el("li", { class: "ciencia" }, r.area_ciencia),
  );
}

function card(r) {
  return el("li", {},
    el("div", { class: "card", style: corOds(r.tema) },
      el("span", { class: "selo-ods" }, `ODS ${r.tema.numero_ods}`),
      el("h3", {}, el("a", { href: `recurso.html?id=${r.id}` }, r.titulo)),
      el("p", {}, r.descricao),
      etiquetas(r),
    ),
  );
}

// ---------- página inicial ----------
async function iniciarCatalogo() {
  const form = document.getElementById("filtros");
  try {
    const [listaTemas, formatos] = await Promise.all([getJSON("/temas"), getJSON("/formatos")]);
    temas = listaTemas;
    const selTema = form.tema;
    for (const t of temas) selTema.append(el("option", { value: t.slug }, `ODS ${t.numero_ods} – ${t.nome}`));
    for (const f of formatos) form.formato.append(el("option", { value: f }, FORMATOS[f] || f));
  } catch (erro) {
    console.error(erro);
    anunciar("Não foi possível carregar o catálogo. Verifique se a API está em execução.");
    return;
  }

  // Restaura filtros vindos da URL (permite compartilhar e voltar do detalhe)
  const params = new URLSearchParams(location.search);
  for (const campo of ["q", "tema", "formato", "idade"]) if (params.get(campo)) form[campo].value = params.get(campo);

  form.addEventListener("submit", (e) => { e.preventDefault(); aplicarFiltros(1); });
  form.addEventListener("reset", () => setTimeout(() => {
    history.replaceState(null, "", location.pathname);
    mostrarTrilhos("Filtros limpos. Mostrando todos os ODS.");
  }));

  if (["q", "tema", "formato", "idade"].some((c) => params.get(c))) aplicarFiltros(Number(params.get("page")) || 1);
  else mostrarTrilhos();
}

async function mostrarDestaque() {
  const secao = document.getElementById("destaque");
  const { items } = await getJSON("/recursos", { page_size: 1 });
  if (!items.length) return;
  const r = items[0];
  secao.replaceChildren(
    el("span", { class: "selo-ods" }, `Em destaque · ODS ${r.tema.numero_ods} · ${r.area_ciencia}`),
    el("h2", { id: "destaque-titulo" }, r.titulo),
    el("p", {}, r.descricao),
    el("a", { class: "botao", href: `recurso.html?id=${r.id}` }, "Ver detalhes", el("span", { class: "visualmente-oculto" }, ` de ${r.titulo}`)),
  );
  aplicarEstilo(secao, corOds(r.tema));
  secao.hidden = false;
}

async function mostrarTrilhos(mensagem) {
  document.getElementById("resultados").hidden = true;
  const container = document.getElementById("trilhos");
  container.hidden = false;
  try {
    await mostrarDestaque();
    const listas = await Promise.all(temas.map((t) => getJSON("/recursos", { tema: t.slug, page_size: PAGE_SIZE })));
    container.replaceChildren(...temas.map((t, i) => trilho(t, listas[i].items)));
    if (mensagem) anunciar(mensagem);
  } catch {
    anunciar("Não foi possível carregar os trilhos. Tente novamente.");
  }
}

function trilho(tema, itens) {
  const idTitulo = `trilho-${tema.slug}`;
  const idLista = `${idTitulo}-lista`;
  const lista = el("ul", { class: "trilho-lista", id: idLista }, ...itens.map(card));
  const rolar = (dir) => lista.scrollBy({ left: dir * lista.clientWidth * 0.8 });
  const seta = (dir, texto, simbolo) => {
    const b = el("button", { type: "button", class: "seta", "aria-controls": idLista, "aria-label": `${texto} no trilho ODS ${tema.numero_ods}` }, simbolo);
    b.addEventListener("click", () => rolar(dir));
    return b;
  };
  return el("section", { class: "trilho", "aria-labelledby": idTitulo, style: corOds(tema) },
    el("div", { class: "trilho-cabecalho" },
      el("h2", { id: idTitulo }, el("span", { class: "num" }, `ODS ${tema.numero_ods}`), tema.nome,
        el("span", { class: "visualmente-oculto" }, `, ${plural(itens.length, "recurso", "recursos")}`)),
      el("div", { class: "setas" }, seta(-1, "Voltar", "‹"), seta(1, "Avançar", "›")),
    ),
    lista,
  );
}

function descreverFiltros(f) {
  const partes = [];
  if (f.q) partes.push(`busca “${f.q}”`);
  if (f.tema) { const t = temas.find((x) => x.slug === f.tema); partes.push(t ? `ODS ${t.numero_ods}` : f.tema); }
  if (f.formato) partes.push(`formato ${FORMATOS[f.formato].toLowerCase()}`);
  if (f.idade) partes.push(`${f.idade} anos`);
  return partes.join(", ");
}

async function aplicarFiltros(page, focarTitulo = false) {
  const form = document.getElementById("filtros");
  const f = { q: form.q.value.trim(), tema: form.tema.value, formato: form.formato.value, idade: form.idade.value };
  if (!f.q && !f.tema && !f.formato && !f.idade) return mostrarTrilhos("Nenhum filtro escolhido. Mostrando todos os ODS.");
  if (f.q && f.q.length < 2) { anunciar("Digite ao menos 2 letras para buscar."); form.q.focus(); return; }

  anunciar("Carregando resultados…");
  const params = { ...f, page, page_size: PAGE_SIZE };
  try {
    const { items, meta } = await getJSON(f.q ? "/busca" : "/recursos", params);
    const qs = new URLSearchParams(Object.entries({ ...f, page }).filter(([, v]) => v !== "" && v !== 1));
    history.replaceState(null, "", qs.toString() ? `?${qs}` : location.pathname);

    document.getElementById("destaque").hidden = true;
    document.getElementById("trilhos").hidden = true;
    const secao = document.getElementById("resultados");
    secao.hidden = false;
    document.getElementById("lista-resultados").replaceChildren(...items.map(card));
    renderPaginacao(meta);

    const desc = descreverFiltros(f);
    anunciar(meta.total === 0
      ? `Nenhum recurso encontrado para ${desc}. Tente outros filtros.`
      : `${plural(meta.total, "recurso encontrado", "recursos encontrados")} para ${desc}.` +
        (meta.total_pages > 1 ? ` Página ${meta.page} de ${meta.total_pages}.` : ""));
    if (focarTitulo) document.getElementById("resultados-titulo").focus();
  } catch (erro) {
    anunciar(`Não foi possível filtrar: ${erro.message}`);
  }
}

function renderPaginacao({ page, total_pages }) {
  const nav = document.getElementById("paginacao");
  nav.replaceChildren();
  if (total_pages <= 1) return;
  const botao = (texto, destino, rotulo) => {
    const b = el("button", { type: "button", class: "botao botao-secundario", "aria-label": rotulo }, texto);
    b.addEventListener("click", () => aplicarFiltros(destino, true));
    return b;
  };
  if (page > 1) nav.append(botao("‹ Anterior", page - 1, `Página anterior, ${page - 1}`));
  nav.append(el("span", { "aria-current": "page" }, `Página ${page} de ${total_pages}`));
  if (page < total_pages) nav.append(botao("Próxima ›", page + 1, `Próxima página, ${page + 1}`));
}

// ---------- página de detalhe ----------
async function iniciarDetalhe() {
  const artigo = document.getElementById("detalhe");
  const id = new URLSearchParams(location.search).get("id");
  let h1;
  try {
    if (!/^\d+$/.test(id || "")) throw Object.assign(new Error(), { status: 404 });
    const r = await getJSON(`/recursos/${id}`);
    document.title = `${r.titulo} – EcoFlix`;
    aplicarEstilo(artigo, corOds(r.tema));
    h1 = el("h1", { tabindex: "-1" }, r.titulo);
    artigo.replaceChildren(
      el("span", { class: "selo-ods" }, `ODS ${r.tema.numero_ods} · ${r.tema.nome}`),
      h1,
      el("p", {}, r.descricao),
      el("dl", { class: "ficha" },
        el("dt", {}, "Ciência por trás"), el("dd", {}, r.area_ciencia),
        el("dt", {}, "Formato"), el("dd", {}, FORMATOS[r.formato] || r.formato),
        el("dt", {}, "Faixa etária"), el("dd", {}, `${r.idade_min} a ${r.idade_max} anos`),
        el("dt", {}, "Fonte"), el("dd", {}, r.fonte),
        el("dt", {}, "Licença"), el("dd", {}, r.licenca),
      ),
      el("p", {}, el("a", { class: "botao", href: r.link }, "Acessar o recurso no site da fonte")),
      el("p", { class: "dica" }, `Sobre o ODS ${r.tema.numero_ods}: ${r.tema.descricao}`),
    );
  } catch (erro) {
    document.title = "Recurso não encontrado – EcoFlix";
    h1 = el("h1", { tabindex: "-1" }, erro.status === 404 ? "Recurso não encontrado" : "Não foi possível carregar o recurso");
    artigo.replaceChildren(h1, el("p", {}, "Volte ao catálogo e escolha outro recurso."));
  }
  artigo.removeAttribute("aria-busy");
  h1.focus(); // leitor de tela começa pelo título do recurso
}

if (document.getElementById("detalhe")) iniciarDetalhe();
else iniciarCatalogo();
