"use strict";
/* Front-end sem dependências. Todo conteúdo vindo do servidor entra via textContent (anti-XSS). */

const STATUS = {
  pendente: { icone: "⏳", texto: "Pendente" },
  em_andamento: { icone: "🔧", texto: "Em andamento" },
  concluida: { icone: "✔", texto: "Concluída" },
};
const $ = (id) => document.getElementById(id);
const telas = ["tela-login", "tela-nova", "tela-painel"];
let equipe = [];

const sessao = {
  get token() { return sessionStorage.getItem("token"); },
  set token(v) { v ? sessionStorage.setItem("token", v) : sessionStorage.removeItem("token"); },
};

async function api(caminho, opcoes = {}) {
  if (opcoes.method && opcoes.method !== "GET") $("banner").hidden = true; // evita mensagem velha na tela
  const resp = await fetch("/api" + caminho, {
    ...opcoes,
    headers: { "Content-Type": "application/json", ...(sessao.token ? { Authorization: "Bearer " + sessao.token } : {}) },
    body: opcoes.body ? JSON.stringify(opcoes.body) : undefined,
  });
  if (resp.status === 401 && caminho !== "/login") { sair(); throw new Error("Sessão expirada. Entre novamente."); }
  const dados = resp.status === 204 ? null : await resp.json();
  if (!resp.ok) throw new Error(dados?.erro || "Falha na requisição.");
  return dados;
}

function mostrar(tela) {
  telas.forEach((t) => ($(t).hidden = t !== tela));
  $("topo").hidden = tela === "tela-login";
  $("principal").focus();
}

function banner(msg, falha = false) {
  const b = $("banner");
  b.textContent = (falha ? "✖ " : "✔ ") + msg;
  b.className = falha ? "falha" : "";
  b.hidden = false;
  clearTimeout(banner.t);
  banner.t = setTimeout(() => (b.hidden = true), 6000);
}

function opcao(valor, texto) {
  const o = document.createElement("option");
  o.value = valor; o.textContent = texto;
  return o;
}

/* ---------- Login (RF01) ---------- */
$("form-login").addEventListener("submit", async (e) => {
  e.preventDefault();
  const erro = $("erro-login");
  erro.hidden = true;
  try {
    const r = await api("/login", { method: "POST", body: { email: $("email").value, senha: $("senha").value } });
    sessao.token = r.token;
    $("senha").value = "";
    await abrirPainel();
  } catch (err) {
    erro.textContent = err.message; erro.hidden = false;
    $("senha").value = ""; $("senha").focus();
  }
});

function sair() {
  sessao.token = null;
  mostrar("tela-login");
}
$("btn-sair").addEventListener("click", sair);

/* ---------- Painel (RF03 / RF04) ---------- */
async function abrirPainel() {
  equipe = await api("/usuarios");
  const f = $("f-resp"), atual = f.value;
  f.replaceChildren(opcao("", "Todos"), ...equipe.map((u) => opcao(u.id, u.nome)));
  f.value = atual;
  mostrar("tela-painel");
  await recarregar();
}

function formatarData(iso) { const [a, m, d] = iso.split("-"); return `${d}/${m}/${a}`; }

async function recarregar() {
  const q = new URLSearchParams();
  if ($("f-status").value) q.set("status", $("f-status").value);
  if ($("f-resp").value) q.set("responsavel_id", $("f-resp").value);
  const [lista, resumo] = await Promise.all([api("/atividades?" + q), api("/resumo")]);
  renderTotais(resumo);
  renderCards(lista);
}

function renderTotais(r) {
  const itens = [["Total", r.total], ["Pendentes", r.pendente], ["Em andamento", r.em_andamento],
                 ["Concluídas", r.concluida], ["⚠ Atrasadas", r.atrasadas]];
  $("totais").replaceChildren(...itens.map(([nome, n]) => {
    const li = document.createElement("li");
    const forte = document.createElement("strong"); forte.textContent = n;
    li.append(forte, nome);
    return li;
  }));
}

function renderCards(lista) {
  $("vazio").hidden = lista.length > 0;
  $("cards").replaceChildren(...lista.map((a) => {
    const li = document.createElement("li"); li.className = "card";
    const h = document.createElement("h3"); h.textContent = a.titulo;
    const badges = document.createElement("p");
    const s = STATUS[a.status];
    badges.append(badge(a.status, `${s.icone} ${s.texto}`));
    if (a.atrasada) badges.append(badge("atrasada", "⚠ Atrasada"));
    const meta = document.createElement("p");
    meta.textContent = `Responsável: ${a.responsavel_nome} · Prazo: ${formatarData(a.prazo)}`;
    li.append(h, badges, meta);
    if (a.descricao) { const d = document.createElement("p"); d.textContent = a.descricao; li.append(d); }

    const linha = document.createElement("div"); linha.className = "linha";
    const bloco = document.createElement("div");
    const lab = document.createElement("label"); lab.htmlFor = "st-" + a.id; lab.textContent = "Atualizar status";
    const sel = document.createElement("select"); sel.id = "st-" + a.id;
    Object.entries(STATUS).forEach(([v, x]) => sel.append(opcao(v, x.texto)));
    sel.value = a.status;
    sel.disabled = !a.pode_alterar;
    sel.addEventListener("change", () =>
      atualizar(a.id, { status: sel.value }, `Status de "${a.titulo}" alterado para ${STATUS[sel.value].texto}.`));
    bloco.append(lab, sel);
    const del = document.createElement("button");
    del.type = "button"; del.className = "btn"; del.textContent = "Excluir";
    del.setAttribute("aria-label", "Excluir atividade " + a.titulo);
    del.disabled = !a.pode_alterar;
    del.addEventListener("click", () => excluir(a));
    linha.append(bloco, del);
    li.append(linha);
    if (!a.pode_alterar) {
      const dica = document.createElement("p"); dica.className = "dica";
      dica.textContent = "Somente o responsável ou a coordenação podem alterar esta atividade.";
      li.append(dica);
    }
    return li;
  }));
}

function badge(classe, texto) {
  const b = document.createElement("span"); b.className = "badge " + classe; b.textContent = texto;
  return b;
}

async function atualizar(id, corpo, msg) {
  try { await api("/atividades/" + id, { method: "PUT", body: corpo }); banner(msg); }
  catch (err) { banner(err.message, true); }
  await recarregar();
}

function excluir(a) {
  $("dlg-texto").textContent = `A atividade "${a.titulo}" será excluída definitivamente. Esta ação não pode ser desfeita.`;
  $("dlg-ok").onclick = async () => {
    $("dlg-excluir").close();
    try { await api("/atividades/" + a.id, { method: "DELETE" }); banner(`Atividade "${a.titulo}" excluída.`); }
    catch (err) { banner(err.message, true); }
    await recarregar();
  };
  $("dlg-excluir").showModal();
}
$("dlg-cancelar").addEventListener("click", () => $("dlg-excluir").close());

["f-status", "f-resp"].forEach((id) => $(id).addEventListener("change", recarregar));

/* ---------- Nova tarefa (RF02) ---------- */
$("btn-nova").addEventListener("click", () => {
  $("form-nova").reset();
  document.querySelectorAll("#form-nova .erro").forEach((p) => (p.hidden = true));
  $("responsavel").replaceChildren(opcao("", "Selecione..."), ...equipe.map((u) => opcao(u.id, u.nome)));
  mostrar("tela-nova");
  $("titulo").focus();
});
$("btn-cancelar").addEventListener("click", () => mostrar("tela-painel"));

function dataParaISO(br) {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(br.trim());
  if (!m) return null;
  const [, d, mes, a] = m;
  const dt = new Date(+a, +mes - 1, +d);
  if (dt.getFullYear() !== +a || dt.getMonth() !== +mes - 1 || dt.getDate() !== +d) return null;
  return `${a}-${mes}-${d}`;
}

["titulo", "prazo", "responsavel"].forEach((campo) => {
  const alvo = { titulo: "e-titulo", prazo: "e-prazo", responsavel: "e-resp" }[campo];
  $(campo).addEventListener("input", () => erroCampo(alvo, ""));
  $(campo).addEventListener("change", () => erroCampo(alvo, ""));
});

function erroCampo(id, msg) { const p = $(id); p.textContent = msg || ""; p.hidden = !msg; return !!msg; }

$("form-nova").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("erro-nova").hidden = true;
  const iso = dataParaISO($("prazo").value);
  const invalido = [
    erroCampo("e-titulo", $("titulo").value.trim() ? "" : "Informe o título."),
    erroCampo("e-prazo", iso ? "" : "Informe uma data válida no formato DD/MM/AAAA."),
    erroCampo("e-resp", $("responsavel").value ? "" : "Selecione o responsável."),
  ].some(Boolean);
  if (invalido) return;
  try {
    await api("/atividades", { method: "POST", body: {
      titulo: $("titulo").value, descricao: $("descricao").value, prazo: iso, responsavel_id: $("responsavel").value } });
    await abrirPainel();
    banner("Atividade cadastrada com sucesso.");
  } catch (err) { $("erro-nova").textContent = err.message; $("erro-nova").hidden = false; }
});

/* ---------- Início ---------- */
if (sessao.token) abrirPainel().catch(sair); else mostrar("tela-login");
