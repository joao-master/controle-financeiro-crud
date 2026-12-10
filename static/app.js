// Controle Financeiro — JavaScript puro, sem framework.
// Fala com a API do Flask (/api/transacoes e /api/resumo).

const form = document.getElementById("form-transacao");
const lista = document.getElementById("lista-transacoes");
const mensagem = document.getElementById("mensagem");
const carregando = document.getElementById("carregando");
const vazio = document.getElementById("vazio");
const tituloForm = document.getElementById("form-titulo");
const botaoCancelar = document.getElementById("cancelar-edicao");
const filtroTipo = document.getElementById("filtro-tipo");
const filtroCategoria = document.getElementById("filtro-categoria");

function formatarReal(valor) {
  return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatarData(dataIso) {
  const [ano, mes, dia] = dataIso.split("-");
  return `${dia}/${mes}/${ano}`;
}

function mostrarErro(texto) {
  mensagem.textContent = texto;
  mensagem.hidden = false;
}

function limparErro() {
  mensagem.textContent = "";
  mensagem.hidden = true;
}

async function lerResposta(resposta) {
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) {
    throw new Error(dados.erro || "Ocorreu um erro. Tente de novo.");
  }
  return dados;
}

async function carregarResumo() {
  const resumo = await lerResposta(await fetch("/api/resumo"));
  document.getElementById("total-receitas").textContent = formatarReal(resumo.receitas);
  document.getElementById("total-despesas").textContent = formatarReal(resumo.despesas);
  document.getElementById("total-saldo").textContent = formatarReal(resumo.saldo);
}

async function carregarTransacoes() {
  carregando.hidden = false;
  try {
    const params = new URLSearchParams();
    if (filtroTipo.value) params.set("tipo", filtroTipo.value);
    if (filtroCategoria.value) params.set("categoria", filtroCategoria.value);
    const query = params.toString();
    const transacoes = await lerResposta(
      await fetch(`/api/transacoes${query ? `?${query}` : ""}`)
    );
    lista.innerHTML = "";
    vazio.hidden = transacoes.length > 0;

    transacoes.forEach((t) => {
      const item = document.createElement("li");

      const info = document.createElement("div");
      info.className = "info";
      const descricao = document.createElement("strong");
      descricao.textContent = t.descricao;
      const detalhe = document.createElement("small");
      detalhe.textContent = `${t.categoria} • ${formatarData(t.data)}`;
      info.append(descricao, detalhe);

      const valor = document.createElement("span");
      valor.className = `valor ${t.tipo}`;
      valor.textContent = `${t.tipo === "receita" ? "+" : "-"} ${formatarReal(t.valor)}`;

      const acoes = document.createElement("div");
      acoes.className = "acoes";
      const editar = document.createElement("button");
      editar.type = "button";
      editar.textContent = "Editar";
      editar.addEventListener("click", () => preencherFormulario(t));
      const excluir = document.createElement("button");
      excluir.type = "button";
      excluir.className = "excluir";
      excluir.textContent = "Excluir";
      excluir.addEventListener("click", () => excluirTransacao(t));
      acoes.append(editar, excluir);

      item.append(info, valor, acoes);
      lista.append(item);
    });
  } catch (erro) {
    mostrarErro(erro.message);
  } finally {
    carregando.hidden = true;
  }
}

function preencherFormulario(t) {
  document.getElementById("transacao-id").value = t.id;
  document.getElementById("tipo").value = t.tipo;
  document.getElementById("descricao").value = t.descricao;
  document.getElementById("categoria").value = t.categoria;
  document.getElementById("valor").value = t.valor;
  document.getElementById("data").value = t.data;
  tituloForm.textContent = "Editar transação";
  botaoCancelar.hidden = false;
  limparErro();
  document.getElementById("descricao").focus();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function limparFormulario() {
  form.reset();
  document.getElementById("transacao-id").value = "";
  tituloForm.textContent = "Nova transação";
  botaoCancelar.hidden = true;
}

async function excluirTransacao(t) {
  if (!confirm(`Excluir "${t.descricao}"? Essa ação não pode ser desfeita.`)) {
    return;
  }
  try {
    await lerResposta(await fetch(`/api/transacoes/${t.id}`, { method: "DELETE" }));
    await atualizarTudo();
  } catch (erro) {
    mostrarErro(erro.message);
  }
}

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  limparErro();

  const id = document.getElementById("transacao-id").value;
  const dados = {
    tipo: document.getElementById("tipo").value,
    descricao: document.getElementById("descricao").value.trim(),
    categoria: document.getElementById("categoria").value,
    valor: parseFloat(document.getElementById("valor").value),
    data: document.getElementById("data").value,
  };

  // Validação rápida no navegador (o servidor valida de novo).
  if (!dados.descricao) return mostrarErro("Informe a descrição.");
  if (!dados.valor || dados.valor <= 0) {
    return mostrarErro("O valor precisa ser maior que zero.");
  }
  if (!dados.data) return mostrarErro("Informe a data.");

  try {
    if (id) {
      await lerResposta(await fetch(`/api/transacoes/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
      }));
    } else {
      await lerResposta(await fetch("/api/transacoes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
      }));
    }
    limparFormulario();
    await atualizarTudo();
  } catch (erro) {
    mostrarErro(erro.message);
  }
});

botaoCancelar.addEventListener("click", () => {
  limparFormulario();
  limparErro();
});

filtroTipo.addEventListener("change", carregarTransacoes);
filtroCategoria.addEventListener("change", carregarTransacoes);

async function atualizarTudo() {
  await carregarResumo();
  await carregarTransacoes();
}

// Carrega os dados ao abrir o painel.
atualizarTudo();
