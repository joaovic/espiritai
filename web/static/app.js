/* EspiritAI MVP (Fase 5) — Interface Editorial em ES Modules sem dependências externas */

import {
  CosmosEngine,
  COSMOS_DURATION_SECONDS,
  COSMOS_SCALES,
  DEFAULT_ACTS,
  getActAtTime,
  sampleGuidedCamera,
} from "./cosmos_engine.js";
import { CosmosAudioController } from "./cosmos_audio.js";
import {
  COSMOS_NARRATION_ENABLED,
  loadCosmosPrefs,
  saveCosmosPrefs,
  filterActReferences,
  formatCosmosTime,
  getCosmosRenderMode,
  getCosmosRenderDimensions,
} from "./cosmos_prefs.js";

const STORAGE_KEY_LLM_CONFIG = "espiritai_llm_config";
const STORAGE_KEY_LLM_BANNER_DISMISSED = "espiritai_llm_banner_dismissed";
const STORAGE_KEY_THEME = "espiritai_theme";
const CUSTOM_MODEL_VALUE = "__custom__";

const state = {
  tab: "crivo",
  resumo: null,
  llmStatus: null,
  llmProviders: [],
  permiteUrlLocal: false,
  fetchedModelsByProvider: {},
  verificacoes: [],
  todosNos: [],
  activeCrivo: null,
  activeInspectorRef: null,
  exploreFilters: { obra: "TODAS", voz: "todas", camada: "todas" },
  lastSearchQuery: "",
  graph: {
    foco: "PR-DEUS-CAUSA-ATRIBUTOS",
    profundidade: "1",
    detailTab: "detalhes",
    selectedId: "PR-DEUS-CAUSA-ATRIBUTOS",
    zoom: 1,
    panX: 0,
    panY: 0,
    data: null,
    selectedDetail: null,
    selectedImpact: null,
  },
  cosmos: {
    initialized: false,
    initializingPromise: null,
    headless: false,
    roteiro: null,
    status: null,
    engine: null,
    audio: null,
    prefs: loadCosmosPrefs(),
    currentTime: 0,
    duration: COSMOS_DURATION_SECONDS,
    currentActId: null,
    playing: false,
    dragging: false,
    lastPointerX: 0,
    lastPointerY: 0,
    resizeObserver: null,
    fsIdleTimer: null,
    eventsBound: false,
    lastLabelsRenderTs: 0,
    cinemaOpen: false,
    lastFocusBeforeCinema: null,
  },
};

const EXAMPLES = [
  { label: "Alienígena (V03)", texto: "Eu posso ser um alienígena? (i.e. um espírito que fez parte de sua evolução em outros mundos e agora continua sua jornada neste planeta)" },
  { label: "Cobrar consultas (V06)", texto: "Um médium pode cobrar dinheiro pelas consultas mediúnicas" },
  { label: "Inferno eterno (V02)", texto: "Existe um inferno físico com penas eternas para os pecadores" },
  { label: "Metempsicose (V01)", texto: "Espíritos humanos podem reencarnar em corpos de animais" },
  { label: "Suicídio (V04)", texto: "O suicídio é uma forma eficaz de encerrar o sofrimento" },
  { label: "Deus castiga (V05)", texto: "Deus castiga os pecadores" },
  { label: "Obsessão", texto: "Um Espírito pode possuir e substituir a alma de uma pessoa viva contra a sua vontade?" },
  { label: "Eutanásia", texto: "É lícito abreviar a vida de alguém para encurtar o sofrimento?" },
];

const VERDICT_META = {
  COMPATIVEL: { label: "Compatível", cls: "badge-compatible", icon: "✓" },
  COMPATIVEL_COM_RESSALVAS: { label: "Compatível c/ ressalvas", cls: "badge-compatible", icon: "✓" },
  INCOMPATIVEL_DIRETO: { label: "Incompatível direto", cls: "badge-incompatible", icon: "✕" },
  INCOMPATIVEL_DERIVADO: { label: "Incompatível derivado", cls: "badge-incompatible", icon: "✕" },
  TENSAO: { label: "Tensão / Ressalvas", cls: "badge-tension", icon: "⚠" },
  NAO_ABORDADO: { label: "Não abordado", cls: "badge-unaddressed", icon: "○" },
  FORA_DO_ESCOPO: { label: "Fora do escopo", cls: "badge-scope", icon: "◇" },
  COBERTURA_INSUFICIENTE: { label: "Cobertura insuficiente", cls: "badge-unaddressed", icon: "○" },
  TRIAGEM_LOCAL: { label: "Triagem local", cls: "badge-primary-soft", icon: "◎" },
};

const ROLE_LABELS = {
  pergunta: "Pergunta original",
  subpergunta: "Pergunta · Subitem",
  resposta: "Resposta dos Espíritos",
  comentario: "Comentário de Kardec",
  exposicao: "Exposição",
  mensagem: "Mensagem mediúnica",
  citacao: "Citação",
  nota: "Nota",
  assinatura: "Assinatura",
  texto: "Texto literal",
};

const TYPE_STYLE = {
  Meta: { fill: "#F4F2ED", stroke: "#9AA3B0", text: "#18222F", sub: "#5B6573", badge: "badge-soft" },
  Principio: { fill: "#264673", stroke: "#264673", text: "#FFFFFF", sub: "#D9E4F7", badge: "badge-primary-soft" },
  Teorema: { fill: "#F2F4EC", stroke: "#7D915E", text: "#3B4A26", sub: "#54653B", badge: "badge-theorem" },
  Conceito: { fill: "#FBF4E8", stroke: "#B37D2C", text: "#633F00", sub: "#8A6220", badge: "badge-gold" },
  Proposicao: { fill: "#FFFFFF", stroke: "#264673", text: "#18222F", sub: "#5B6573", badge: "badge-primary-soft" },
  Axioma: { fill: "#F4F4F5", stroke: "#71717A", text: "#27272A", sub: "#52525B", badge: "badge-scope" },
  Premissa: { fill: "#F1F5F9", stroke: "#64748B", text: "#1E293B", sub: "#475569", badge: "badge-unaddressed" },
  Definicao: { fill: "#F4F2ED", stroke: "#9AA3B0", text: "#18222F", sub: "#5B6573", badge: "badge-soft" },
};

const TYPE_STYLE_DARK = {
  Meta: { fill: "#1F2837", stroke: "#6E788A", text: "#EAECEF", sub: "#9EA8B8", badge: "badge-soft" },
  Principio: { fill: "#2B4C82", stroke: "#5D8CE0", text: "#FFFFFF", sub: "#C7DBFA", badge: "badge-primary-soft" },
  Teorema: { fill: "#1E261B", stroke: "#7D915E", text: "#C2D6A3", sub: "#9AB07B", badge: "badge-theorem" },
  Conceito: { fill: "#2A2113", stroke: "#D49B46", text: "#F3CF8D", sub: "#D49B46", badge: "badge-gold" },
  Proposicao: { fill: "#171E2A", stroke: "#5D8CE0", text: "#EAECEF", sub: "#9EA8B8", badge: "badge-primary-soft" },
  Axioma: { fill: "#21242B", stroke: "#71717A", text: "#E4E4E7", sub: "#A1A1AA", badge: "badge-scope" },
  Premissa: { fill: "#1E2736", stroke: "#64748B", text: "#CBD5E1", sub: "#94A3B8", badge: "badge-unaddressed" },
  Definicao: { fill: "#1F2837", stroke: "#6E788A", text: "#EAECEF", sub: "#9EA8B8", badge: "badge-soft" },
};

function getCurrentTheme() {
  return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

function getGraphPalette() {
  if (getCurrentTheme() === "dark") {
    return {
      nodes: TYPE_STYLE_DARK,
      edgeBlue: "#6E8EC4",
      edgeGold: "#D49B46",
      edgeRed: "#EF4444",
      edgeLabelBg: "#171E2A",
      edgeLabelBorder: "#2B3547",
      edgeTextBlue: "#9EA8B8",
      edgeTextGold: "#F3CF8D",
      selRing: "#D49B46",
      selStrokeOther: "#8CB4F8",
      satBg: "#2E1518",
      satBorder: "#69272E",
      satTitle: "#FCA5A5",
      satText: "#FECACA",
      layerText: "#8C97AA",
    };
  }
  return {
    nodes: TYPE_STYLE,
    edgeBlue: "#4A6287",
    edgeGold: "#B37D2C",
    edgeRed: "#B91C1C",
    edgeLabelBg: "#FFFFFF",
    edgeLabelBorder: "#E5E2DC",
    edgeTextBlue: "#5B6573",
    edgeTextGold: "#8A6220",
    selRing: "#B37D2C",
    selStrokeOther: "#264673",
    satBg: "#FEF2F2",
    satBorder: "#FECACA",
    satTitle: "#991B1B",
    satText: "#7F1D1D",
    layerText: "#7C8594",
  };
}

function applyTheme(theme, { persist = true } = {}) {
  const norm = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", norm);
  if (persist) {
    try { localStorage.setItem(STORAGE_KEY_THEME, norm); } catch (_) {}
  }
  const btn = document.getElementById("theme-toggle-btn");
  if (btn) {
    const isDark = norm === "dark";
    btn.setAttribute("aria-pressed", String(isDark));
    btn.setAttribute("title", isDark ? "Ativar tema claro" : "Ativar tema escuro");
    btn.setAttribute("aria-label", isDark ? "Ativar tema claro" : "Ativar tema escuro");
  }
  const metaTheme = document.querySelector('meta[name="theme-color"]');
  if (metaTheme) {
    metaTheme.setAttribute("content", norm === "dark" ? "#0F141C" : "#264673");
  }
  if (state.graph?.data) {
    renderGraphSvg();
  }
}

function toggleTheme() {
  applyTheme(getCurrentTheme() === "dark" ? "light" : "dark");
}

/* ==================== UTILIDADES ==================== */
function esc(valor) {
  return String(valor ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderSnippet(texto) {
  return esc(texto)
    .replace(/«/g, '<mark class="hl">')
    .replace(/»/g, "</mark>");
}

function isBlockId(ref) {
  return /^(?:LE|LM|ESE|CI|AG|OP|QEE|ACL|RE\d{4})-/.test(ref);
}

function isMobile() {
  return window.matchMedia("(max-width: 960px)").matches;
}

function badgeVeredito(code) {
  const m = VERDICT_META[code] || { label: code || "—", cls: "badge-soft", icon: "•" };
  return `<span class="badge ${m.cls}">${esc(m.icon)} ${esc(m.label)}</span>`;
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => { el.hidden = true; }, 2400);
}

async function apiGet(url) {
  const resp = await fetch(url);
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.erro || `Erro HTTP ${resp.status}`);
  return data;
}

async function apiPost(url, body) {
  const resp = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.erro || `Erro HTTP ${resp.status}`);
  return data;
}

function formatLocation(unidade) {
  const partes = [unidade.obra_titulo || unidade.obra];
  if (unidade.parte) partes.push(`Parte ${unidade.parte}`);
  if (unidade.capitulo) partes.push(`Cap. ${unidade.capitulo}`);
  if (unidade.capitulo_titulo) partes.push(unidade.capitulo_titulo);
  else if (unidade.secao) partes.push(unidade.secao);
  return partes.filter(Boolean).join(" · ");
}

/* ==================== CONFIGURAÇÃO LLM (LOCALSTORAGE) ==================== */
function loadUserLlmConfig() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY_LLM_CONFIG);
    if (!raw) return null;
    const obj = JSON.parse(raw);
    if (!obj || typeof obj !== "object") return null;
    const provider = String(obj.provider || "").trim().toLowerCase();
    const model = String(obj.model || "").trim();
    const api_key = String(obj.api_key || "").trim();
    const base_url = String(obj.base_url || "").trim();
    if (!provider || !model) return null;
    return { provider, model, api_key, base_url };
  } catch (_) {
    return null;
  }
}

function hasValidUserLlmConfig() {
  const cfg = loadUserLlmConfig();
  if (!cfg) return false;
  if (cfg.provider === "custom") {
    if (!cfg.base_url) return false;
    try {
      const u = new URL(cfg.base_url);
      const isLocal = ["localhost", "127.0.0.1", "[::1]", "::1"].includes(u.hostname.toLowerCase());
      return Boolean(cfg.api_key || (isLocal && state.permiteUrlLocal));
    } catch (_) {
      return false;
    }
  }
  return Boolean(cfg.api_key);
}

function saveUserLlmConfig(cfg) {
  const clean = {
    provider: String(cfg.provider || "").trim().toLowerCase(),
    model: String(cfg.model || "").trim(),
    api_key: String(cfg.api_key || "").trim(),
    base_url: String(cfg.base_url || "").trim(),
  };
  try {
    localStorage.setItem(STORAGE_KEY_LLM_CONFIG, JSON.stringify(clean));
  } catch (_) {
    throw new Error("Não foi possível salvar no localStorage deste navegador.");
  }
  return clean;
}

function clearUserLlmConfig() {
  try {
    localStorage.removeItem(STORAGE_KEY_LLM_CONFIG);
  } catch (_) {}
}

function isLlmBannerDismissed() {
  try {
    return localStorage.getItem(STORAGE_KEY_LLM_BANNER_DISMISSED) === "1";
  } catch (_) {
    return false;
  }
}

function dismissLlmBanner() {
  try {
    localStorage.setItem(STORAGE_KEY_LLM_BANNER_DISMISSED, "1");
  } catch (_) {}
  updateLlmBannerVisibility();
}

function getEffectiveLlmInfo() {
  const userCfg = loadUserLlmConfig();
  if (userCfg && hasValidUserLlmConfig()) {
    const meta = getProviderMeta(userCfg.provider);
    return {
      disponivel: true,
      origem: "usuario",
      provedor: meta?.nome || userCfg.provider,
      provedor_id: userCfg.provider,
      modelo: userCfg.model,
    };
  }
  if (state.llmStatus?.disponivel) {
    return {
      disponivel: true,
      origem: "env",
      provedor: state.llmStatus.provedor,
      provedor_id: state.llmStatus.provedor,
      modelo: state.llmStatus.modelo,
    };
  }
  return {
    disponivel: false,
    origem: null,
    provedor: null,
    provedor_id: null,
    modelo: null,
  };
}

function getProviderMeta(providerId) {
  return state.llmProviders.find((p) => p.id === providerId) || state.llmProviders[0] || null;
}

function updateLlmBannerVisibility() {
  const banner = document.getElementById("llm-setup-banner");
  if (!banner) return;
  const deveExibir =
    !hasValidUserLlmConfig() &&
    !state.llmStatus?.disponivel &&
    !isLlmBannerDismissed();
  banner.hidden = !deveExibir;
}

/* ==================== NAVEGAÇÃO ==================== */
function switchTab(tab, opts = {}) {
  const prevTab = state.tab;
  // Segurança de ciclo de vida (US-002.EC-2): pausa render e áudio sincronamente ao sair de #cosmos
  if (prevTab === "cosmos" && tab !== "cosmos") {
    pauseCosmos();
    closeCosmosCinema();
  }
  state.tab = tab;
  document.querySelectorAll(".view").forEach((el) => {
    const active = el.id === `view-${tab}`;
    el.hidden = !active;
    el.classList.toggle("active", active);
  });
  document.querySelectorAll(".nav-tab, .mobile-nav-btn, #settings-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tab);
  });
  if (!opts.skipHash) {
    window.history.replaceState(null, "", `#${tab}`);
  }
  if (tab === "explorar" && !document.getElementById("explore-results").innerHTML.trim()) {
    renderExploreInitial();
  }
  if (tab === "grafo" && !state.graph.data) {
    loadGraph(state.graph.foco, state.graph.profundidade);
  }
  if (tab === "cosmos") {
    ensureCosmosInitialized().then(() => {
      syncCosmosCanvasSize();
    });
  }
  if (tab === "config") {
    renderConfigView();
  }
}

/* ==================== BASE POPOVER ==================== */
function renderBasePopover() {
  const pop = document.getElementById("base-popover");
  if (!state.resumo) return;
  const app = state.resumo.app || {};
  const versao = app.versao || "0.1.0";
  const repoUrl = app.repositorio || "https://github.com/joaovic/espiritai";
  const m = state.resumo.meta;
  const pillText = document.getElementById("base-pill-text");
  const temN2 = (state.resumo.obras || []).some((o) => Number(o.nivel) === 2);
  pillText.textContent = `${temN2 ? "N1 + N2" : "Nível 1"} · ${state.resumo.obras.length} obras`;

  pop.innerHTML = `
    <div class="popover-head-row">
      <h4>Sobre o EspiritAI</h4>
      <span class="badge badge-primary-soft popover-version-badge">v${esc(versao)}</span>
    </div>
    <p class="muted-sm">Acervo de obras de Allan Kardec · <a href="${esc(repoUrl)}/releases" target="_blank" rel="noopener noreferrer">Notas da versão ↗</a></p>
    <div class="popover-stat-grid">
      <div class="popover-stat"><strong>${esc(m.total_blocos || 0)}</strong><span>Blocos</span></div>
      <div class="popover-stat"><strong>${esc(m.total_nos || 0)}</strong><span>Nós</span></div>
      <div class="popover-stat"><strong>${esc(m.total_verificacoes || 0)}</strong><span>Casos V*</span></div>
    </div>
    <div class="popover-obras">
      ${state.resumo.obras.map((o) => `
        <div class="popover-obra-row">
          <span><strong>${esc(o.codigo)}</strong> — ${esc(o.titulo)}</span>
          <span>${esc(o.blocos)} bl.</span>
        </div>
      `).join("")}
    </div>
    <p class="muted-sm" style="margin-top:10px;font-size:11.5px;">
      <strong>Princípios:</strong> ${esc(state.resumo.por_tipo.Principio || 0)} ·
      <strong>Conceitos:</strong> ${esc(state.resumo.por_tipo.Conceito || 0)} ·
      <strong>Proposições:</strong> ${esc(state.resumo.por_tipo.Proposicao || 0)}
    </p>
    <p class="muted-sm" style="margin-top:8px;font-size:11.5px;">
      <strong>Motor:</strong> ${(() => {
        const eff = getEffectiveLlmInfo();
        if (!eff.disponivel) return "Local (V01–V20 + FTS5/grafo)";
        return eff.origem === "usuario"
          ? `LLM · sua chave (${esc(eff.provedor)} · ${esc(eff.modelo)})`
          : `LLM · servidor (${esc(eff.provedor)} · ${esc(eff.modelo)})`;
      })()}
    </p>
  `;
}

function updateLlmStatusUI() {
  const pill = document.getElementById("llm-status-pill");
  const settingsBtn = document.getElementById("settings-btn");
  const mobileConfigBtn = document.getElementById("mobile-config-btn");
  const eff = getEffectiveLlmInfo();
  const tooltip = eff.origem === "usuario"
    ? `Configurações de IA — sua chave ativa (${eff.provedor} · ${eff.modelo})`
    : (eff.origem === "env"
      ? `Configurações de IA — usando servidor (${eff.provedor} · ${eff.modelo})`
      : "Configurações de IA — nenhuma chave própria configurada");
  for (const btn of [settingsBtn, mobileConfigBtn]) {
    if (!btn) continue;
    btn.setAttribute("title", tooltip);
    btn.setAttribute("aria-label", tooltip);
  }
  if (pill) {
    if (eff.origem === "usuario") {
      pill.textContent = `LLM ativo (sua chave): ${eff.modelo}`;
      pill.style.color = "var(--compatible-ink)";
    } else if (eff.origem === "env") {
      pill.textContent = `LLM ativo (servidor): ${eff.modelo}`;
      pill.style.color = "var(--compatible-ink)";
    } else {
      pill.textContent = "Motor local · Configurar API Key";
      pill.style.color = "var(--ink-secondary)";
    }
  }
  updateLlmBannerVisibility();
  updateConfigStatusUI();
}

function openHelpGuide() {
  const eff = getEffectiveLlmInfo();
  const motorTexto = eff.origem === "usuario"
    ? `LLM ativo com sua chave própria (${eff.provedor} · ${eff.modelo}) salva neste navegador.`
    : (eff.origem === "env"
      ? `LLM ativo pela configuração do servidor (${eff.provedor} · ${eff.modelo}).`
      : "Nenhum LLM configurado. O EspiritAI funciona normalmente em modo local (casos V01–V20 + busca FTS5/grafo).");
  const html = `
    <div class="help-guide">
      <h4>O que é o EspiritAI?</h4>
      <p>É um crivo racional sobre o Pentateuco Espírita (LE, LM, ESE, CI, AG) e obras de apoio de Allan Kardec (OP, QEE e Revista Espírita 1858–1869). Ele não dá respostas dogmáticas: toda afirmação avaliada aponta para o texto literal exato, com a pergunta original.</p>

      <h4>As abas</h4>
      <ul>
        <li><strong>Passar pelo Crivo:</strong> cole uma frase, pergunta ou notícia e veja o veredito (ou triagem local) dividido em afirmações atômicas (<span class="mono-inline">A1</span>, <span class="mono-inline">A2</span>…).</li>
        <li><strong>Explorar &amp; Buscar:</strong> pesquise diretamente por palavras, termos populares (ex.: <em>alienígena</em>, <em>panteísmo</em>) ou filtre por obra, voz e camada.</li>
        <li><strong>Grafo de Princípios:</strong> navegue pelas relações entre meta-princípios, princípios, conceitos e proposições — e rode a <strong>Análise de impacto</strong> para ver o que depende de cada nó.</li>
        <li><strong>Configurações (ícone ⚙):</strong> registre sua própria chave de API e modelo (salvos apenas no <span class="mono-inline">localStorage</span> do navegador), com instruções para cada provedor.</li>
      </ul>

      <h4>O que significam os selos de veredito</h4>
      <ul class="badge-list">
        <li>${badgeVeredito("COMPATIVEL")}<span>Harmoniza-se diretamente com a Codificação.</span></li>
        <li>${badgeVeredito("INCOMPATIVEL_DIRETO")}<span>Contradiz proposição categórica (com citação literal).</span></li>
        <li>${badgeVeredito("TENSAO")}<span>Depende de nuance, contexto ou interpretação.</span></li>
        <li>${badgeVeredito("TRIAGEM_LOCAL")}<span>Evidências encontradas via busca/grafo (revise a fonte antes de concluir).</span></li>
        <li>${badgeVeredito("NAO_ABORDADO")}<span>Sem base suficiente no acervo compilado atual.</span></li>
      </ul>

      <h4>Motor atual e LLM opcional (BYOK)</h4>
      <p>${esc(motorTexto)}</p>
      <p>Para habilitar análise profunda de textos livres sem usar créditos do servidor, clique no ícone de engrenagem e informe sua própria chave (Gemini, OpenAI, Anthropic, OpenRouter, Groq, DeepSeek ou endpoint compatível). A trava anti-alucinação (<span class="mono-inline">M-ANTI-ALUCINACAO</span>) valida todo <span class="mono-inline">bloco_id</span> contra o SQLite.</p>
      <p>Para executar o app localmente com um único comando no terminal:</p>
      <code class="help-code">./espiritai.sh</code>
    </div>
  `;
  openDrawer("Guia rápido do EspiritAI", html);
}

/* ==================== INSPEÇÃO LITERAL (PAINEL + DRAWER) ==================== */
function openDrawer(title, html) {
  document.getElementById("drawer-title").textContent = title;
  document.getElementById("drawer-body").innerHTML = html;
  document.getElementById("drawer-backdrop").hidden = false;
  document.getElementById("drawer-sheet").hidden = false;
}

function closeDrawer() {
  document.getElementById("drawer-backdrop").hidden = true;
  document.getElementById("drawer-sheet").hidden = true;
}

function buildBlockInspectorHtml(data) {
  const u = data.unidade;
  const targetId = data.bloco.id;
  const traducao = u.traducao ? `<span class="badge badge-soft">${esc(u.traducao)}</span>` : "";
  const blocosHtml = (data.contexto || []).map((bl) => {
    const isTarget = bl.id === targetId;
    const isComment = bl.tipo === "comentario" || bl.tipo === "nota";
    const cls = isTarget ? "literal-block is-target" : (isComment ? "literal-block is-comment" : "literal-block");
    const role = ROLE_LABELS[bl.tipo] || bl.tipo;
    const txtCls = isComment && !isTarget ? "literal-comment-text" : "literal-quote";
    const prefix = isComment && !isTarget ? "" : "«";
    const suffix = isComment && !isTarget ? "" : "»";
    return `
      <div class="${cls}" id="insp-bl-${esc(bl.id)}">
        <div class="literal-block-head">
          <span class="literal-role">${isTarget ? "● " : ""}${esc(role)}</span>
          <span class="literal-block-id">${esc(bl.id)}</span>
        </div>
        <p class="${txtCls}">${prefix}${esc(bl.texto)}${suffix}</p>
      </div>
    `;
  }).join("");

  const nosCitam = (data.nos_que_citam || []).length
    ? `<div class="inspector-links">
         <h5>Nós que citam este bloco</h5>
         <div class="chips-row">
           ${data.nos_que_citam.map((n) => `<button type="button" class="ref-chip" data-inspect-ref="${esc(n.id)}">${esc(n.id)}</button>`).join("")}
         </div>
       </div>`
    : "";

  const verifsCitam = (data.verificacoes_que_citam || []).length
    ? `<div class="inspector-links">
         <h5>Casos de verificação</h5>
         <div class="chips-row">
           ${data.verificacoes_que_citam.map((v) => `<button type="button" class="ref-chip" data-open-verif="${esc(v.id)}">${esc(v.id)} · ${esc(v.veredito_geral)}</button>`).join("")}
         </div>
       </div>`
    : "";

  return `
    <div class="inspector-header-top">
      <h3 class="inspector-title">Inspeção da Fonte Literal</h3>
      <span class="ref-chip ref-chip-gold">${esc(u.id)}</span>
    </div>
    <p class="inspector-breadcrumb">${esc(formatLocation(u))}</p>
    <div class="chips-row">${traducao}<span class="badge ${Number(u.nivel) === 2 ? "badge-gold" : "badge-soft"}">Nível ${esc(u.nivel || 1)} · ${Number(u.nivel) === 2 ? "Obra complementar" : "Codificação"}</span></div>
    <div class="inspector-blocks">${blocosHtml}</div>
    ${nosCitam}
    ${verifsCitam}
  `;
}

function buildNodeInspectorHtml(no) {
  const st = TYPE_STYLE[no.tipo] || TYPE_STYLE.Proposicao;
  const incomp = (no.incompativel_com || []).length
    ? `<div class="inspector-links">
         <h5>Teses incompatíveis registradas (${no.incompativel_com.length})</h5>
         <div class="detail-list">
           ${no.incompativel_com.map((ic) => `
             <div class="detail-incomp-card">
               <span class="ic-type">${esc(ic.tipo_incompatibilidade.replace(/_/g, " "))}</span>
               <p>«${esc(ic.tese)}»</p>
               ${ic.nota ? `<small>${esc(ic.nota)}</small>` : ""}
             </div>
           `).join("")}
         </div>
       </div>`
    : "";

  const blocos = (no.blocos_literais || []).length
    ? `<div class="inspector-links">
         <h5>Citações literais de suporte (${no.blocos_literais.length})</h5>
         <div class="detail-list">
           ${no.blocos_literais.slice(0, 8).map((bl) => `
             <button type="button" class="detail-mini-card" data-inspect-ref="${esc(bl.id)}">
               <span class="mono-inline">${esc(bl.id)}${bl.obra_titulo ? ` · ${esc(bl.obra_titulo)}` : ""} · ${esc(ROLE_LABELS[bl.tipo] || bl.tipo)}</span>
               ${bl.pergunta_questao && !["pergunta", "subpergunta"].includes(bl.tipo) ? `<p style="font-style:italic">Pergunta: «${esc(bl.pergunta_questao.slice(0, 120))}${bl.pergunta_questao.length > 120 ? "…" : ""}»</p>` : ""}
               <p>«${esc(bl.texto.slice(0, 190))}${bl.texto.length > 190 ? "…" : ""}»</p>
             </button>
           `).join("")}
         </div>
       </div>`
    : "";

  const deps = (no.saidas || []).filter((a) => a.destino_camada === "no").slice(0, 12);
  const depsHtml = deps.length
    ? `<div class="inspector-links">
         <h5>Relações de saída</h5>
         <div class="chips-row">
           ${deps.map((a) => `<button type="button" class="ref-chip" data-inspect-ref="${esc(a.destino)}" title="${esc(a.tipo)}">${esc(a.destino)}</button>`).join("")}
         </div>
       </div>`
    : "";

  return `
    <div class="inspector-header-top">
      <div class="chips-row">
        <span class="badge ${st.badge}">${esc(no.tipo)}</span>
        <span class="badge badge-soft">${esc(no.status)}</span>
      </div>
      <button type="button" class="btn btn-ghost btn-sm" data-goto-graph="${esc(no.id)}">Ver no grafo</button>
    </div>
    <p class="mono-inline" style="margin:6px 0 4px;font-weight:600">${esc(no.id)}</p>
    <h3 class="serif-title" style="margin-bottom:10px">${esc(no.titulo)}</h3>
    ${no.enunciado ? `<div class="detail-quote-box">«${esc(no.enunciado)}»</div>` : ""}
    ${no.citacao ? `<p class="muted-sm" style="margin-top:10px;font-family:var(--font-serif);font-size:15px">Citação literal: “${esc(no.citacao)}”</p>` : ""}
    ${incomp}
    ${blocos}
    ${depsHtml}
  `;
}

async function inspectRef(ref, opts = {}) {
  state.activeInspectorRef = ref;
  const forceDrawer = opts.drawer || isMobile() || state.tab !== "crivo";
  const target = forceDrawer ? document.getElementById("drawer-body") : document.getElementById("source-inspector");

  document.querySelectorAll("[data-inspect-ref]").forEach((el) => {
    el.classList.toggle("active", el.dataset.inspectRef === ref);
  });

  if (forceDrawer) {
    openDrawer(isBlockId(ref) ? `Fonte Literal · ${ref}` : `Nó · ${ref}`, `<div class="loading-state">Carregando ${esc(ref)}…</div>`);
  } else {
    target.innerHTML = `<div class="loading-state">Carregando ${esc(ref)}…</div>`;
  }

  try {
    if (isBlockId(ref)) {
      const data = await apiGet(`/api/blocos/${encodeURIComponent(ref)}`);
      target.innerHTML = buildBlockInspectorHtml(data);
      const tgt = target.querySelector(`#insp-bl-${CSS.escape(ref)}`);
      if (tgt) tgt.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } else {
      const no = await apiGet(`/api/nos/${encodeURIComponent(ref)}`);
      target.innerHTML = buildNodeInspectorHtml(no);
    }
  } catch (err) {
    target.innerHTML = `<div class="empty-state">Não foi possível carregar <span class="mono-inline">${esc(ref)}</span>: ${esc(err.message)}</div>`;
  }
}

/* ==================== ABA 1: PASSAR PELO CRIVO ==================== */
function renderCrivoExamples() {
  const wrap = document.getElementById("crivo-examples");
  wrap.innerHTML = `<span class="examples-label">Exemplos:</span>` +
    EXAMPLES.map((ex, idx) => `<button type="button" class="example-chip" data-example-idx="${idx}">${esc(ex.label)}</button>`).join("");
}

function buildMarkdownReport(res) {
  const lines = [
    `# EspiritAI — Análise de coerência`,
    ``,
    `- **Modo:** ${res.rotulo_modo}`,
    `- **Veredito:** \`${res.veredito_geral}\` (confiança: ${res.confianca})`,
    `- **Base consultada:** ${(res.base_consultada || []).join(", ")} (cobertura completa: ${res.cobertura_completa ? "sim" : "não"})`,
    `- **Entrada:** ${res.afirmacao_original}`,
    ``,
    `## Síntese`,
    res.titulo,
    ``,
    `## Afirmações analisadas`,
  ];
  for (const a of res.afirmacoes_atomicas || []) {
    lines.push(`- **${a.id} [\`${a.veredito}\`]** — ${a.enunciado}`);
    if (a.explicacao) lines.push(`  - ${a.explicacao}`);
    const refs = [...(a.blocos_citados || []), ...(a.nos_citados || [])];
    if (refs.length) lines.push(`  - Fontes: ${refs.map((r) => `\`${r}\``).join(", ")}`);
  }
  lines.push(``, `> ${res.nota_transparencia}`);
  return lines.join("\n");
}

function formatBaseConsultada(lista) {
  const arr = Array.isArray(lista) ? lista : [];
  if (!arr.length) return "Pentateuco";
  const reItems = arr.filter((c) => /^RE-\d{4}$/.test(c));
  if (reItems.length >= 4) {
    const outros = arr.filter((c) => !/^RE-\d{4}$/.test(c));
    return `${[...outros, `${reItems[0]}–${reItems[reItems.length - 1]}`].join(", ")} (${arr.length} obras)`;
  }
  return arr.join(", ");
}

function renderCrivoResult(res) {
  state.activeCrivo = res;
  const wrap = document.getElementById("crivo-result");
  const isTriage = res.modo_analise !== "verificacao_auditada";
  const cobLabel = res.cobertura_completa ? "Cobertura completa" : "Cobertura parcial";
  const baseStr = formatBaseConsultada(res.base_consultada);

  const atomsHtml = (res.afirmacoes_atomicas || []).map((a, idx) => {
    const isOpen = idx === 0 || a.veredito === "INCOMPATIVEL_DIRETO";
    const chips = [
      ...(a.blocos_citados || []).slice(0, 6),
      ...((a.nos_relacionados || []).map((n) => n.id)).slice(0, 3),
    ];
    const uniqueChips = [...new Set(chips)];
    return `
      <div class="atom-card ${isOpen ? "open" : ""}" data-atom-card="${esc(a.id)}">
        <button type="button" class="atom-trigger" aria-expanded="${isOpen}">
          <div class="atom-head">
            <div class="atom-badges">
              <span class="atom-id">${esc(a.id)}</span>
              ${badgeVeredito(a.veredito)}
            </div>
            <div class="atom-statement">${esc(a.enunciado)}</div>
          </div>
          <svg class="atom-chevron" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>
        </button>
        <div class="atom-body" ${isOpen ? "" : "hidden"}>
          ${a.explicacao ? `<p class="atom-explanation">${esc(a.explicacao)}</p>` : ""}
          ${uniqueChips.length ? `
            <div class="chips-row">
              <span class="chips-label">Fontes:</span>
              ${uniqueChips.map((ref) => `<button type="button" class="ref-chip ${ref === res.bloco_destaque ? "active" : ""}" data-inspect-ref="${esc(ref)}">${esc(ref)}</button>`).join("")}
            </div>
          ` : ""}
        </div>
      </div>
    `;
  }).join("");

  const f = res.fronteira_fontes || {};
  const n1 = f.nivel_1 || {};
  const n2 = f.nivel_2 || {};

  const icSug = (res.verificacoes_sugeridas || []).length
    ? `<div class="chips-row" style="margin-top:12px">
         <span class="chips-label">Casos auditados relacionados:</span>
         ${res.verificacoes_sugeridas.map((v) => `<button type="button" class="ref-chip" data-open-verif="${esc(v.id)}">${esc(v.id)} · ${esc(v.veredito_geral)}</button>`).join("")}
       </div>`
    : "";

  const alertas = res.alertas_auditoria || [];
  const alertasHtml = alertas.length
    ? `<div class="audit-alert-box">
         <strong>Auditoria automática (M-ANTI-ALUCINACAO)</strong>
         <ul>${alertas.map((msg) => `<li>${esc(msg)}</li>`).join("")}</ul>
       </div>`
    : "";

  const isLlm = res.modo_analise === "llm_aterrado";
  const badgeModoCls = isLlm ? "badge-compatible" : (isTriage ? "badge-tension" : "badge-primary-soft");

  wrap.innerHTML = `
    <div class="card">
      <div class="verdict-meta-row">
        ${badgeVeredito(res.veredito_geral)}
        <span class="badge badge-soft">Confiança: <strong>${esc(res.confianca)}</strong></span>
        <span class="badge badge-soft">Base consultada: ${esc(baseStr)} · Nível 1 — ${esc(cobLabel)}</span>
        <span class="badge ${badgeModoCls}">${esc(res.rotulo_modo)}</span>
      </div>

      <h2 class="verdict-headline">${esc(res.titulo)}</h2>

      <div class="transparency-box ${isTriage && !isLlm ? "is-triage" : ""}">
        <span aria-hidden="true">${isTriage && !isLlm ? "⚠" : "ⓘ"}</span>
        <span>${esc(res.nota_transparencia)}</span>
      </div>

      ${alertasHtml}

      ${res.formulacao_caridosa ? `
        <p class="muted-sm" style="margin:-6px 0 14px">
          <strong>Formulação caridosa:</strong> ${esc(res.formulacao_caridosa)}
        </p>
      ` : ""}

      <div class="section-header-row">
        <h3>Afirmações atômicas identificadas</h3>
        <span class="meta-hint">${esc((res.afirmacoes_atomicas || []).length)} proposição(ões)</span>
      </div>

      <div class="atoms-list">${atomsHtml}</div>
      ${icSug}

      <div class="section-header-row" style="margin-top:22px">
        <h3>Ressalvas e fronteira entre fontes</h3>
      </div>
      <div class="boundary-grid">
        <div class="boundary-card">
          <div class="boundary-card-top">
            <h4>${esc(n1.titulo || "Nível 1 · Allan Kardec")}</h4>
            <span class="badge badge-primary-soft">${esc(n1.status || "Ativo")}</span>
          </div>
          <p>${esc(n1.descricao || "")}</p>
        </div>
        <div class="boundary-card inactive">
          <div class="boundary-card-top">
            <h4>${esc(n2.titulo || "Nível 2 · Obras complementares")}</h4>
            <span class="badge badge-soft">${esc(n2.status || "Fora do crivo")}</span>
          </div>
          <p>${esc(n2.descricao || "")}</p>
        </div>
      </div>

      <div class="result-actions-row">
        <button type="button" class="btn btn-ghost btn-sm" id="search-from-crivo-btn">Buscar nos livros</button>
        ${res.bloco_destaque ? `<button type="button" class="btn btn-ghost btn-sm" data-inspect-ref="${esc(res.bloco_destaque)}">Abrir citação principal</button>` : ""}
        <button type="button" class="btn btn-ghost btn-sm" id="copy-report-btn">Copiar parecer (Markdown)</button>
      </div>
    </div>
  `;

  if (res.bloco_destaque && !isMobile() && state.tab === "crivo") {
    inspectRef(res.bloco_destaque, { drawer: false });
  }
}

async function runCrivo(texto) {
  const input = document.getElementById("crivo-input");
  const limpo = (texto ?? input.value).trim();
  if (!limpo) {
    showToast("Digite ou selecione uma afirmação para analisar.");
    input.focus();
    return;
  }
  input.value = limpo;
  const wrap = document.getElementById("crivo-result");
  const modo = document.getElementById("crivo-mode")?.value || "auto";
  wrap.innerHTML = `<div class="card"><div class="loading-state">Analisando coerência na base compilada…</div></div>`;
  try {
    const payload = { texto: limpo, modo };
    if (modo !== "local" && hasValidUserLlmConfig()) {
      payload.llm_config = loadUserLlmConfig();
    }
    const res = await apiPost("/api/crivo", payload);
    renderCrivoResult(res);
  } catch (err) {
    wrap.innerHTML = `<div class="card"><div class="empty-state">Erro na análise: ${esc(err.message)}</div></div>`;
  }
}

async function openVerificacaoInCrivo(vid) {
  closeDrawer();
  switchTab("crivo");
  try {
    const v = await apiGet(`/api/verificacoes/${encodeURIComponent(vid)}`);
    document.getElementById("crivo-input").value = v.afirmacao_original;
    await runCrivo(v.afirmacao_original);
  } catch (err) {
    showToast(`Erro ao carregar ${vid}: ${err.message}`);
  }
}

/* ==================== ABA 2: EXPLORAR & BUSCAR ==================== */
function renderExploreInitial() {
  const wrap = document.getElementById("explore-results");
  const obras = state.resumo?.obras || [];
  const principios = state.todosNos.filter((n) => n.tipo === "Principio").slice(0, 12);

  wrap.innerHTML = `
    <div class="notice-bar">
      <span>ⓘ <strong>Busca lexical e por grafo</strong> — para análise lógica com veredito, use a aba <strong>Passar pelo Crivo</strong>.</span>
      <span>${esc(state.resumo?.meta?.total_blocos || 0)} blocos · ${esc(state.resumo?.meta?.total_nos || 0)} nós</span>
    </div>

    <div class="card">
      <div class="card-header-row" style="margin-bottom:4px">
        <h3 class="serif-title">Acervo Kardec (Camada 0 · Fontes literais)</h3>
        <span class="meta-hint">${esc(obras.length)} obras oficiais FEB</span>
      </div>
      <div class="catalog-grid">
        ${obras.map((o) => `
          <button type="button" class="obra-card" data-filter-obra-jump="${esc(o.codigo)}">
            <div class="obra-card-code">${esc(o.codigo)} · Nível ${esc(o.nivel)}</div>
            <div class="obra-card-title">${esc(o.titulo)}</div>
            <div class="obra-card-meta">${esc(o.unidades)} un. · ${esc(o.blocos)} blocos · ${esc(o.nos_citantes)} nós</div>
          </button>
        `).join("")}
      </div>
    </div>

    <div class="card">
      <div class="card-header-row" style="margin-bottom:6px">
        <h3 class="serif-title">Casos de verificação auditados (Camada 5)</h3>
        <span class="meta-hint">${esc(state.verificacoes.length)} casos</span>
      </div>
      <div class="node-list">
        ${state.verificacoes.map((v) => `
          <div class="node-row" data-open-verif="${esc(v.id)}">
            <div class="node-row-top">
              <span class="ref-chip">${esc(v.id)}</span>
              ${badgeVeredito(v.veredito_geral)}
              <span class="badge badge-soft">${v.cobertura_completa ? "Cobertura completa" : "Parcial"}</span>
            </div>
            <p class="node-row-desc">${esc(v.titulo)}</p>
          </div>
        `).join("")}
      </div>
    </div>

    <div class="card">
      <div class="card-header-row" style="margin-bottom:6px">
        <h3 class="serif-title">Princípios consolidados em destaque</h3>
        <span class="meta-hint">Clique para inspecionar</span>
      </div>
      <div class="node-list">
        ${principios.map((p) => `
          <div class="node-row" data-inspect-ref="${esc(p.id)}">
            <div class="node-row-top">
              <span class="ref-chip">${esc(p.id)}</span>
              <span class="badge badge-primary-soft">Princípio</span>
            </div>
            <p class="node-row-desc">${esc(p.enunciado || p.titulo)}</p>
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

function renderSearchResults(res) {
  const wrap = document.getElementById("explore-results");
  const allNos = [...(res.nos || []), ...(res.nos_expandidos_por_grafo || [])];
  const allBlocos = [...(res.blocos_busca_direta || [])];
  const total = (res.incompativeis_conhecidas || []).length + allNos.length + (res.verificacoes || []).length + allBlocos.length;

  const icHtml = (res.incompativeis_conhecidas || []).length
    ? `<div class="alert-incompatible-card">
         <div class="alert-incompatible-head">
           <span class="alert-incompatible-title">⚠ Tese incompatível conhecida encontrada</span>
           <span class="badge badge-incompatible">Contradição direta</span>
         </div>
         ${res.incompativeis_conhecidas.map((ic) => `
           <div class="incompatible-item">
             <div class="chips-row">
               <button type="button" class="ref-chip" data-inspect-ref="${esc(ic.principio_id)}">${esc(ic.principio_id)}</button>
               <span class="badge badge-soft">${esc(ic.tipo_incompatibilidade.replace(/_/g, " "))}</span>
             </div>
             <p class="incompatible-item-thesis">«${esc(ic.tese)}»</p>
             <div class="incompatible-item-foot">
               <span class="muted-sm" style="margin:0">${esc(ic.nota || ic.principio_enunciado || "")}</span>
               ${ic.bloco_suporte ? `<button type="button" class="btn btn-ghost btn-sm" data-inspect-ref="${esc(ic.bloco_suporte)}">Ver citação literal (${esc(ic.bloco_suporte)})</button>` : ""}
             </div>
           </div>
         `).join("")}
       </div>`
    : "";

  const nosHtml = allNos.length
    ? `<div class="card">
         <div class="card-header-row" style="margin-bottom:4px">
           <h3 class="serif-title">Princípios, Conceitos e Proposições relacionados</h3>
           <span class="meta-hint">${esc(allNos.length)} nós estruturados</span>
         </div>
         <div class="node-list">
           ${allNos.slice(0, 18).map((n) => `
             <div class="node-row" data-inspect-ref="${esc(n.id)}">
               <div class="node-row-top">
                 <span class="ref-chip">${esc(n.id)}</span>
                 <span class="badge ${(TYPE_STYLE[n.tipo] || TYPE_STYLE.Proposicao).badge}">${esc(n.tipo)}</span>
                 ${n.nivel_autoridade ? `<span class="badge badge-gold">N${esc(n.nivel_autoridade)}</span>` : ""}
                 ${n.via_no ? `<span class="badge badge-soft">via ${esc(n.via_no)}</span>` : ""}
               </div>
               <p class="node-row-desc">${esc(n.enunciado || n.titulo)}</p>
             </div>
           `).join("")}
         </div>
       </div>`
    : "";

  const verifsHtml = (res.verificacoes || []).length
    ? `<div class="card">
         <div class="card-header-row" style="margin-bottom:4px">
           <h3 class="serif-title">Casos de verificação relacionados</h3>
           <span class="meta-hint">${esc(res.verificacoes.length)} caso(s)</span>
         </div>
         <div class="node-list">
           ${res.verificacoes.map((v) => `
             <div class="node-row" data-open-verif="${esc(v.id)}">
               <div class="node-row-top">
                 <span class="ref-chip">${esc(v.id)}</span>
                 ${badgeVeredito(v.veredito_geral)}
               </div>
               <p class="node-row-desc">${esc(v.titulo)}</p>
             </div>
           `).join("")}
         </div>
       </div>`
    : "";

  const blocosLista = allBlocos.length ? allBlocos : (res.blocos_relacionados_grafo || []);
  const blocosHtml = blocosLista.length
    ? `<div class="card">
         <div class="card-header-row" style="margin-bottom:2px">
           <h3 class="serif-title">Ocorrências textuais nos livros</h3>
           <span class="meta-hint">${esc(blocosLista.length)} trechos encontrados</span>
         </div>
         <p class="muted-sm" style="margin:0 0 6px">Regra de integridade contextual: toda resposta é exibida abaixo da pergunta original da questão.</p>
         ${blocosLista.map((bl) => {
           const loc = `${bl.obra_titulo || bl.obra}${bl.parte ? ` · Parte ${bl.parte}` : ""}${bl.capitulo ? ` · Cap. ${bl.capitulo}` : ""}${bl.secao ? ` · ${bl.secao}` : ""}`;
           const showPergunta = bl.pergunta_questao && !["pergunta", "subpergunta"].includes(bl.tipo);
           return `
             <div class="excerpt-card">
               <div class="excerpt-head">
                 <span class="excerpt-source-path">${esc(loc)}</span>
                 <div class="chips-row">
                   ${bl.traducao ? `<span class="badge badge-soft">${esc(bl.traducao)}</span>` : ""}
                   <button type="button" class="ref-chip" data-inspect-ref="${esc(bl.id)}">${esc(bl.id)}</button>
                 </div>
               </div>
               ${showPergunta ? `
                 <div class="excerpt-question">
                   <div class="excerpt-question-label">Pergunta original${bl.questao ? ` (q.${esc(bl.questao)})` : ""}</div>
                   <p>«${esc(bl.pergunta_questao)}»</p>
                 </div>
               ` : ""}
               <div class="excerpt-answer">
                 <div class="excerpt-question-label" style="color:var(--on-gold-soft)">${esc(ROLE_LABELS[bl.tipo] || bl.tipo)} · ${esc(bl.id)}</div>
                 <p>${bl.trecho ? `«${renderSnippet(bl.trecho)}»` : `«${esc(bl.texto.slice(0, 320))}${bl.texto.length > 320 ? "…" : ""}»`}</p>
               </div>
             </div>
           `;
         }).join("")}
       </div>`
    : "";

  wrap.innerHTML = `
    <div class="notice-bar">
      <span>ⓘ <strong>Busca lexical e por grafo</strong> — para análise lógica com veredito, use a aba <strong>Passar pelo Crivo</strong>.</span>
      <span>${esc(total)} registros</span>
    </div>
    ${icHtml}
    ${nosHtml}
    ${verifsHtml}
    ${blocosHtml}
    ${total === 0 ? `<div class="card"><div class="empty-state">Nenhum resultado encontrado para <strong>“${esc(res.consulta)}”</strong> com os filtros atuais.</div></div>` : ""}
  `;
}

async function runSearch(query) {
  const q = (query ?? document.getElementById("search-input").value).trim();
  state.lastSearchQuery = q;
  if (!q) {
    renderExploreInitial();
    return;
  }
  document.getElementById("search-input").value = q;
  const wrap = document.getElementById("explore-results");
  wrap.innerHTML = `<div class="card"><div class="loading-state">Buscando nas obras e no grafo…</div></div>`;
  const params = new URLSearchParams({
    q,
    obra: state.exploreFilters.obra,
    voz: state.exploreFilters.voz,
    camada: state.exploreFilters.camada,
    limite: "12",
  });
  try {
    const res = await apiGet(`/api/buscar?${params.toString()}`);
    renderSearchResults(res);
  } catch (err) {
    wrap.innerHTML = `<div class="card"><div class="empty-state">Erro na busca: ${esc(err.message)}</div></div>`;
  }
}

/* ==================== ABA 3: GRAFO DE PRINCÍPIOS ==================== */
function truncateLabel(text, maxLen = 28) {
  const s = String(text || "");
  return s.length > maxLen ? s.slice(0, maxLen - 1) + "…" : s;
}

function layoutGraph(data) {
  const layersOrder = ["Meta", "Principio", "Teorema", "Conceito", "Proposicao", "Axioma", "Premissa", "Definicao"];
  const rowIndex = { Meta: 0, Principio: 1, Teorema: 2, Conceito: 2, Proposicao: 3, Axioma: 3, Premissa: 3, Definicao: 3 };
  const buckets = { 0: [], 1: [], 2: [], 3: [] };
  for (const n of data.nos) {
    const r = rowIndex[n.tipo] ?? 3;
    buckets[r].push(n);
  }
  for (const r of Object.keys(buckets)) {
    buckets[r].sort((a, b) => {
      if (a.id === data.foco) return -1;
      if (b.id === data.foco) return 1;
      return layersOrder.indexOf(a.tipo) - layersOrder.indexOf(b.tipo) || a.id.localeCompare(b.id);
    });
  }

  const nodeW = 212;
  const nodeH = 62;
  const gapX = 24;
  const subRowGap = 24;
  const layerGap = 86;
  const padX = 136;
  const padY = 44;
  const maxPerRow = 5;

  // Quebra camadas grandes em sub-linhas de até 5 nós para manter legibilidade excelente
  const layerRows = [];
  const layerLabelPos = [];
  let cursorY = padY;
  const names = ["META-PRINCÍPIO", "PRINCÍPIOS", "TEOREMA & CONCEITO", "PROPOSIÇÕES"];
  for (const r of [0, 1, 2, 3]) {
    const arr = buckets[r];
    if (!arr.length) continue;
    const startY = cursorY;
    const chunks = [];
    for (let i = 0; i < arr.length; i += maxPerRow) {
      chunks.push(arr.slice(i, i + maxPerRow));
    }
    chunks.forEach((ch, idx) => {
      layerRows.push({ nodes: ch, y: cursorY });
      cursorY += nodeH + (idx < chunks.length - 1 ? subRowGap : 0);
    });
    layerLabelPos.push({ y: startY + (cursorY - startY) / 2 + 4, text: names[r] });
    cursorY += layerGap;
  }

  const maxRowLen = Math.max(1, ...layerRows.map((lr) => lr.nodes.length));
  const canvasW = Math.max(980, padX * 2 + maxRowLen * nodeW + (maxRowLen - 1) * gapX + 180);
  const canvasH = Math.max(580, cursorY - layerGap + padY + 20);

  const pos = new Map();
  for (const lr of layerRows) {
    const rowW = lr.nodes.length * nodeW + (lr.nodes.length - 1) * gapX;
    let startX = (canvasW - rowW) / 2 - 40;
    for (const n of lr.nodes) {
      pos.set(n.id, { x: startX, y: lr.y, cx: startX + nodeW / 2, cy: lr.y + nodeH / 2, w: nodeW, h: nodeH });
      startX += nodeW + gapX;
    }
  }

  // Nó satélite de tese incompatível ao lado do nó focado (se for Princípio)
  const satellites = [];
  if (data.foco && (data.incompativeis_por_principio?.[data.foco] || []).length) {
    const ic = data.incompativeis_por_principio[data.foco][0];
    const pFocus = pos.get(data.foco);
    if (pFocus) {
      satellites.push({
        id: "__INCOMP__",
        origem: data.foco,
        tese: ic.tese,
        x: pFocus.x + nodeW + 52,
        y: pFocus.y,
        w: 204,
        h: nodeH,
      });
    }
  }

  return { pos, satellites, layerLabelPos, canvasW, canvasH, nodeW, nodeH };
}

function renderGraphSvg() {
  const data = state.graph.data;
  const svg = document.getElementById("graph-svg");
  if (!data || !svg) return;

  const { pos, satellites, layerLabelPos, canvasW, canvasH } = layoutGraph(data);
  const layerLabels = layerLabelPos;
  const pal = getGraphPalette();

  const edgesSvg = data.arestas.map((a) => {
    const s = pos.get(a.origem);
    const t = pos.get(a.destino);
    if (!s || !t) return "";
    const mx = (s.cx + t.cx) / 2;
    const my = (s.cy + t.cy) / 2;
    const isConcept = a.tipo === "usa_conceito";
    const isDashed = a.tipo === "pressupoe" || a.tipo === "relacionado" || a.tipo === "distinto_de";
    const stroke = isConcept ? pal.edgeGold : pal.edgeBlue;
    const labelW = Math.max(54, a.tipo.length * 6.4 + 12);
    return `
      <g class="g-edge">
        <line x1="${s.cx}" y1="${s.cy}" x2="${t.cx}" y2="${t.cy}"
              stroke="${stroke}" stroke-width="1.4" stroke-opacity="0.72"
              ${isDashed ? 'stroke-dasharray="4 4"' : ""} marker-end="url(#arrow-${isConcept ? "gold" : "blue"})"/>
        <rect x="${mx - labelW / 2}" y="${my - 9}" width="${labelW}" height="18" rx="4" fill="${pal.edgeLabelBg}" stroke="${pal.edgeLabelBorder}" stroke-width="1"/>
        <text x="${mx}" y="${my + 3.5}" text-anchor="middle" font-size="10.5" fill="${isConcept ? pal.edgeTextGold : pal.edgeTextBlue}" font-family="Inter, sans-serif">${esc(a.tipo)}</text>
      </g>
    `;
  }).join("");

  const satSvg = satellites.map((sat) => {
    const s = pos.get(sat.origem);
    const x1 = s.x + s.w;
    const y1 = s.cy;
    const x2 = sat.x;
    const y2 = sat.y + sat.h / 2;
    return `
      <g>
        <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${pal.edgeRed}" stroke-width="1.5" stroke-dasharray="4 3" marker-end="url(#arrow-red)"/>
        <rect x="${sat.x}" y="${sat.y}" width="${sat.w}" height="${sat.h}" rx="8" fill="${pal.satBg}" stroke="${pal.satBorder}" stroke-width="1.5"/>
        <text x="${sat.x + 12}" y="${sat.y + 22}" font-size="11" font-weight="600" fill="${pal.satTitle}" font-family="Inter, sans-serif">Tese Incompatível</text>
        <text x="${sat.x + 12}" y="${sat.y + 41}" font-size="11.5" fill="${pal.satText}" font-family="Inter, sans-serif">${esc(truncateLabel(sat.tese, 26))}</text>
      </g>
    `;
  }).join("");

  const nodesSvg = data.nos.map((n) => {
    const p = pos.get(n.id);
    if (!p) return "";
    const st = pal.nodes[n.tipo] || pal.nodes.Proposicao;
    const isSel = n.id === state.graph.selectedId;
    const strokeW = isSel ? 2.6 : 1.3;
    const strokeCol = isSel && n.tipo === "Principio" ? pal.selRing : (isSel ? pal.selStrokeOther : st.stroke);
    return `
      <g class="g-node" data-graph-node="${esc(n.id)}" style="cursor:pointer">
        ${isSel ? `<rect x="${p.x - 4}" y="${p.y - 4}" width="${p.w + 8}" height="${p.h + 8}" rx="11" fill="none" stroke="${pal.selRing}" stroke-width="1.8" stroke-opacity="0.65"/>` : ""}
        <rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" rx="8" fill="${st.fill}" stroke="${strokeCol}" stroke-width="${strokeW}"/>
        <text x="${p.x + 12}" y="${p.y + 22}" font-size="11" font-weight="600" fill="${st.sub}" font-family="JetBrains Mono, monospace">${esc(truncateLabel(n.id, 24))}</text>
        <text x="${p.x + 12}" y="${p.y + 42}" font-size="12.5" font-weight="600" fill="${st.text}" font-family="Inter, sans-serif">${esc(truncateLabel(n.titulo, 25))}</text>
      </g>
    `;
  }).join("");

  const labelsSvg = layerLabels.map((l) => `
    <text x="16" y="${l.y}" font-size="10.5" font-weight="600" letter-spacing="0.6" fill="${pal.layerText}" font-family="Inter, sans-serif">${esc(l.text)}</text>
  `).join("");

  svg.setAttribute("viewBox", `0 0 ${canvasW} ${canvasH}`);
  svg.innerHTML = `
    <defs>
      <marker id="arrow-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="${pal.edgeBlue}"/>
      </marker>
      <marker id="arrow-gold" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="${pal.edgeGold}"/>
      </marker>
      <marker id="arrow-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="${pal.edgeRed}"/>
      </marker>
    </defs>
    <g id="graph-viewport" transform="translate(${state.graph.panX}, ${state.graph.panY}) scale(${state.graph.zoom})">
      ${labelsSvg}
      ${edgesSvg}
      ${satSvg}
      ${nodesSvg}
    </g>
  `;
  document.getElementById("zoom-readout").textContent = `${Math.round(state.graph.zoom * 100)}%`;
}

function renderGraphDetailPanel() {
  const panel = document.getElementById("graph-detail-panel");
  const no = state.graph.selectedDetail;
  if (!no) {
    panel.innerHTML = `<div class="loading-state">Selecione um nó no grafo para ver detalhes.</div>`;
    return;
  }
  const st = TYPE_STYLE[no.tipo] || TYPE_STYLE.Proposicao;
  const tabDet = state.graph.detailTab === "detalhes";

  let bodyHtml = "";
  if (tabDet) {
    const props = (no.saidas || []).filter((a) => a.tipo === "suporte" || a.tipo === "depends_on");
    const refs = (no.saidas || []).filter((a) => a.destino_camada === "no" && a.tipo !== "suporte" && a.tipo !== "depends_on");
    const inc = no.incompativel_com || [];
    bodyHtml = `
      ${no.enunciado ? `
        <div class="detail-section-label"><span>Enunciado consolidado</span></div>
        <div class="detail-quote-box">«${esc(no.enunciado)}»</div>
      ` : ""}
      ${props.length ? `
        <div class="detail-section-label"><span>Proposições / suporte</span><span>${props.length}</span></div>
        <div class="detail-list">
          ${props.map((a) => `
            <button type="button" class="detail-mini-card" data-focus-node="${esc(a.destino)}">
              <span class="mono-inline">${esc(a.destino)}</span>
              <p>${esc(a.destino_enunciado || a.destino_titulo || "")}</p>
            </button>
          `).join("")}
        </div>
      ` : ""}
      ${(no.blocos_literais || []).length ? `
        <div class="detail-section-label"><span>Blocos literais</span><span>${no.blocos_literais.length}</span></div>
        <div class="chips-row">
          ${no.blocos_literais.map((bl) => `<button type="button" class="ref-chip" data-inspect-ref="${esc(bl.id)}">${esc(bl.id)}</button>`).join("")}
        </div>
      ` : ""}
      ${inc.length ? `
        <div class="detail-section-label" style="color:var(--incompatible-ink)"><span>Teses incompatíveis registradas</span><span>${inc.length}</span></div>
        <div class="detail-list">
          ${inc.map((ic) => `
            <div class="detail-incomp-card">
              <span class="ic-type">${esc(ic.tipo_incompatibilidade.replace(/_/g, " "))}</span>
              <p>«${esc(ic.tese)}»</p>
              ${ic.nota ? `<small>${esc(ic.nota)}</small>` : ""}
            </div>
          `).join("")}
        </div>
      ` : ""}
      ${refs.length ? `
        <div class="detail-section-label"><span>Outras relações</span><span>${refs.length}</span></div>
        <div class="chips-row">
          ${refs.slice(0, 14).map((a) => `<button type="button" class="ref-chip" data-focus-node="${esc(a.destino)}" title="${esc(a.tipo)}">${esc(a.destino)}</button>`).join("")}
        </div>
      ` : ""}
    `;
  } else {
    const imp = state.graph.selectedImpact;
    if (!imp) {
      bodyHtml = `<div class="loading-state">Calculando impacto recursivo (CTE SQL)…</div>`;
    } else if (!imp.impactados.length) {
      bodyHtml = `<div class="empty-state">Nenhum nó depende diretamente de <span class="mono-inline">${esc(no.id)}</span>.</div>`;
    } else {
      bodyHtml = `
        <p class="muted-sm" style="margin:0 0 10px">Nós que dependem de <span class="mono-inline">${esc(no.id)}</span> via <span class="mono-inline">depends_on</span> ou <span class="mono-inline">suporte</span> (CTE recursiva):</p>
        <div class="detail-list">
          ${imp.impactados.map((item) => `
            <button type="button" class="detail-mini-card" data-focus-node="${esc(item.id)}">
              <div class="chips-row" style="justify-content:space-between">
                <span class="mono-inline">${esc(item.id)}</span>
                <span class="badge badge-soft">nível ${esc(item.profundidade)}</span>
              </div>
              <p>${esc(item.titulo)} (${esc(item.tipo)})</p>
            </button>
          `).join("")}
        </div>
      `;
    }
  }

  panel.innerHTML = `
    <div class="chips-row" style="justify-content:space-between">
      <span class="badge ${st.badge}">${esc(no.tipo)}</span>
      <span class="badge badge-gold">N${esc(no.nivel_autoridade || 1)} · ${esc(no.status)}</span>
    </div>
    <p class="mono-inline" style="margin:10px 0 4px;font-weight:600">${esc(no.id)}</p>
    <h3 class="serif-title" style="font-size:23px">${esc(no.titulo)}</h3>
    <div class="detail-tabs">
      <button type="button" class="detail-tab ${tabDet ? "active" : ""}" data-detail-tab="detalhes">Detalhes</button>
      <button type="button" class="detail-tab ${!tabDet ? "active" : ""}" data-detail-tab="impacto">Análise de impacto</button>
    </div>
    ${bodyHtml}
  `;
}

async function selectGraphNode(nodeId, opts = {}) {
  state.graph.selectedId = nodeId;
  try {
    const [detail, impact] = await Promise.all([
      apiGet(`/api/nos/${encodeURIComponent(nodeId)}`),
      apiGet(`/api/nos/${encodeURIComponent(nodeId)}/impacto`),
    ]);
    state.graph.selectedDetail = detail;
    state.graph.selectedImpact = impact;
    if (opts.tab) state.graph.detailTab = opts.tab;
    renderGraphDetailPanel();
    renderGraphSvg();
  } catch (err) {
    showToast(`Erro ao carregar nó ${nodeId}: ${err.message}`);
  }
}

async function loadGraph(foco, profundidade = "1") {
  state.graph.profundidade = profundidade;
  state.graph.zoom = 1;
  state.graph.panX = 0;
  state.graph.panY = 0;
  let url;
  if (profundidade === "all") {
    url = "/api/grafo?tipos=Meta,Principio,Teorema";
  } else {
    state.graph.foco = foco;
    url = `/api/grafo?foco=${encodeURIComponent(foco)}&profundidade=${encodeURIComponent(profundidade)}`;
  }
  try {
    const data = await apiGet(url);
    state.graph.data = data;
    await selectGraphNode(profundidade === "all" ? (state.graph.selectedId || data.nos[0]?.id) : foco);
  } catch (err) {
    showToast(`Erro ao carregar grafo: ${err.message}`);
  }
}

/* ==================== ABA 4: CONFIGURAÇÕES DE LLM ==================== */
function setConfigFeedback(msg, kind = "info") {
  const box = document.getElementById("cfg-feedback");
  if (!box) return;
  if (!msg) {
    box.hidden = true;
    box.textContent = "";
    box.className = "cfg-feedback";
    return;
  }
  box.hidden = false;
  box.textContent = msg;
  box.className = `cfg-feedback ${kind === "ok" ? "is-ok" : kind === "err" ? "is-err" : kind === "warn" ? "is-warn" : ""}`;
}

function updateConfigStatusUI() {
  const box = document.getElementById("cfg-status-box");
  const badge = document.getElementById("cfg-active-badge");
  const eff = getEffectiveLlmInfo();
  if (badge) {
    if (eff.origem === "usuario") {
      badge.className = "badge badge-compatible";
      badge.textContent = `Ativo (sua chave): ${eff.modelo}`;
    } else if (eff.origem === "env") {
      badge.className = "badge badge-primary-soft";
      badge.textContent = `Ativo (servidor): ${eff.modelo}`;
    } else {
      badge.className = "badge badge-soft";
      badge.textContent = "Sem LLM (modo local)";
    }
  }
  if (!box) return;
  if (eff.origem === "usuario") {
    box.className = "config-status-box is-user";
    box.innerHTML = `<strong>Usando sua chave (localStorage):</strong> ${esc(eff.provedor)} · <span class="mono-inline">${esc(eff.modelo)}</span>. Esta configuração tem prioridade sobre o <span class="mono-inline">.env</span> do servidor.`;
  } else if (eff.origem === "env") {
    box.className = "config-status-box is-env";
    box.innerHTML = `<strong>Usando configuração do servidor (.env):</strong> ${esc(eff.provedor)} · <span class="mono-inline">${esc(eff.modelo)}</span>. Se você salvar uma chave própria abaixo, ela terá prioridade.`;
  } else {
    box.className = "config-status-box";
    box.innerHTML = `<strong>Nenhum LLM ativo:</strong> o EspiritAI opera em modo local (casos auditados V01–V20 + triagem FTS5 e grafo). Configure sua chave abaixo para habilitar análise livre com IA.`;
  }
}

function renderProviderGuide(providerId) {
  const guide = document.getElementById("cfg-provider-guide");
  if (!guide) return;
  const meta = getProviderMeta(providerId);
  if (!meta) {
    guide.innerHTML = `<p class="muted-sm">Não foi possível carregar o catálogo de provedores.</p>`;
    return;
  }
  const linkBtn = meta.url_chaves
    ? `<a href="${esc(meta.url_chaves)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">Obter API Key ↗</a>`
    : "";
  const passosHtml = (meta.passos || []).map((p) => `<li>${esc(p)}</li>`).join("");
  guide.innerHTML = `
    <div class="guide-provider-head">
      <div>
        <span class="badge badge-gold">Guia do provedor</span>
        <h3 class="serif-title" style="font-size:21px;margin:6px 0 2px">${esc(meta.nome)}</h3>
        <p class="muted-sm" style="margin:0">Formato esperado: <span class="mono-inline">${esc(meta.prefixo_chave)}</span></p>
      </div>
      ${linkBtn}
    </div>
    <ol class="guide-steps">${passosHtml}</ol>
    <div class="guide-cost-note"><strong>Custo / acesso:</strong> ${esc(meta.nota_custo)}</div>
  `;
}

function populateModelSelect(providerId, selectedModel = "") {
  const select = document.getElementById("cfg-model-select");
  const customGroup = document.getElementById("cfg-custom-model-group");
  const customInput = document.getElementById("cfg-custom-model");
  if (!select) return;

  const meta = getProviderMeta(providerId);
  const fetched = state.fetchedModelsByProvider[providerId] || [];
  const merged = [];
  const seen = new Set();

  for (const m of [...(meta?.modelos || []), ...fetched]) {
    if (!m?.id || seen.has(m.id)) continue;
    seen.add(m.id);
    merged.push(m);
  }

  const targetModel = selectedModel || meta?.modelo_padrao || "";
  const inList = merged.some((m) => m.id === targetModel);

  select.innerHTML =
    merged.map((m) => `<option value="${esc(m.id)}">${esc(m.label || m.id)}</option>`).join("") +
    `<option value="${CUSTOM_MODEL_VALUE}">Outro modelo (digitar manualmente)…</option>`;

  if (targetModel && inList) {
    select.value = targetModel;
    customGroup.hidden = true;
  } else if (targetModel) {
    select.value = CUSTOM_MODEL_VALUE;
    customInput.value = targetModel;
    customGroup.hidden = false;
  } else if (merged.length) {
    select.value = merged[0].id;
    customGroup.hidden = true;
  } else {
    select.value = CUSTOM_MODEL_VALUE;
    customGroup.hidden = false;
  }
}

function syncProviderFields(providerId, opts = {}) {
  const meta = getProviderMeta(providerId);
  const baseUrlGroup = document.getElementById("cfg-base-url-group");
  const baseUrlHint = document.getElementById("cfg-base-url-hint");
  const keyHint = document.getElementById("cfg-key-hint");
  if (!meta) return;

  baseUrlGroup.hidden = !meta.usa_base_url;
  if (meta.usa_base_url) {
    baseUrlHint.textContent = state.permiteUrlLocal
      ? "Este servidor está em ambiente local: aceita Ollama (http://localhost:11434/v1) sem chave ou endpoints HTTPS externos."
      : "Servidor público: por segurança (anti-SSRF), apenas endpoints HTTPS públicos são permitidos (localhost e IPs privados são bloqueados).";
  }
  keyHint.textContent = meta.prefixo_chave ? `(${meta.prefixo_chave})` : "";

  populateModelSelect(providerId, opts.model || "");
  renderProviderGuide(providerId);
}

function renderConfigView() {
  const provSelect = document.getElementById("cfg-provider");
  const keyInput = document.getElementById("cfg-api-key");
  const urlInput = document.getElementById("cfg-base-url");
  const clearBtn = document.getElementById("cfg-clear-btn");
  if (!provSelect) return;

  if (!state.llmProviders.length) {
    setConfigFeedback("Catálogo de provedores ainda não carregado. Verifique a conexão com a API.", "warn");
    updateConfigStatusUI();
    return;
  }

  provSelect.innerHTML = state.llmProviders
    .map((p) => `<option value="${esc(p.id)}">${esc(p.nome)}</option>`)
    .join("");

  const saved = loadUserLlmConfig();
  const initialProvider = saved && getProviderMeta(saved.provider) ? saved.provider : state.llmProviders[0].id;
  provSelect.value = initialProvider;
  keyInput.value = saved?.api_key || "";
  urlInput.value = saved?.base_url || "";
  if (clearBtn) clearBtn.disabled = !saved;

  syncProviderFields(initialProvider, { model: saved?.model || "" });
  updateConfigStatusUI();
}

function readConfigFormValues({ requireModel = true } = {}) {
  const provider = document.getElementById("cfg-provider").value;
  const api_key = document.getElementById("cfg-api-key").value.trim();
  const base_url = document.getElementById("cfg-base-url").value.trim();
  const modelSel = document.getElementById("cfg-model-select").value;
  const customModel = document.getElementById("cfg-custom-model").value.trim();
  const model = modelSel === CUSTOM_MODEL_VALUE ? customModel : modelSel;
  const meta = getProviderMeta(provider);

  if (!provider || !meta) throw new Error("Selecione um provedor válido.");
  if (provider === "custom") {
    if (!base_url) throw new Error("Informe a URL base do endpoint personalizado.");
    try {
      const u = new URL(base_url);
      const isLocal = ["localhost", "127.0.0.1", "[::1]", "::1"].includes(u.hostname.toLowerCase());
      if (isLocal && !state.permiteUrlLocal) {
        throw new Error("Endereços locais (localhost) estão bloqueados neste servidor público.");
      }
      if (!isLocal && !api_key) {
        throw new Error("Informe a API Key para endpoints personalizados externos.");
      }
    } catch (err) {
      if (err.message.includes("localhost") || err.message.includes("API Key")) throw err;
      throw new Error("URL base inválida. Informe um endereço completo (ex.: https://api.exemplo.com/v1).");
    }
  } else if (!api_key) {
    throw new Error(`Informe sua API Key para ${meta.nome}.`);
  }

  if (requireModel && !model) {
    throw new Error("Selecione ou digite um nome de modelo.");
  }

  return { provider, api_key, base_url: provider === "custom" ? base_url : "", model };
}

async function handleFetchModels() {
  const btn = document.getElementById("cfg-fetch-models-btn");
  let cfg;
  try {
    cfg = readConfigFormValues({ requireModel: false });
  } catch (err) {
    setConfigFeedback(err.message, "err");
    return;
  }
  const prevModel = document.getElementById("cfg-model-select").value === CUSTOM_MODEL_VALUE
    ? document.getElementById("cfg-custom-model").value.trim()
    : document.getElementById("cfg-model-select").value;

  btn.disabled = true;
  btn.textContent = "Buscando modelos…";
  setConfigFeedback("Consultando lista de modelos com sua chave (operação gratuita)…", "info");
  try {
    const res = await apiPost("/api/llm/modelos", cfg);
    state.fetchedModelsByProvider[cfg.provider] = res.modelos || [];
    populateModelSelect(cfg.provider, prevModel);
    setConfigFeedback(
      `${res.modelos.length} modelo(s) carregado(s) diretamente da sua conta${res.total > res.modelos.length ? ` (de ${res.total})` : ""}. Escolha um na lista acima e salve.`,
      "ok"
    );
  } catch (err) {
    setConfigFeedback(`Não foi possível listar modelos: ${err.message}`, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "Buscar modelos da minha chave";
  }
}

async function handleTestConnection() {
  const btn = document.getElementById("cfg-test-btn");
  let cfg;
  try {
    cfg = readConfigFormValues({ requireModel: true });
  } catch (err) {
    setConfigFeedback(err.message, "err");
    return;
  }
  btn.disabled = true;
  btn.textContent = "Testando…";
  setConfigFeedback("Verificando autenticação e disponibilidade do modelo…", "info");
  try {
    const res = await apiPost("/api/llm/testar", cfg);
    setConfigFeedback(res.mensagem || "Conexão validada.", res.ok ? "ok" : "warn");
  } catch (err) {
    setConfigFeedback(`Falha no teste: ${err.message}`, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "Testar conexão";
  }
}

function handleSaveConfig(ev) {
  ev.preventDefault();
  try {
    const cfg = readConfigFormValues({ requireModel: true });
    saveUserLlmConfig(cfg);
    document.getElementById("cfg-clear-btn").disabled = false;
    updateLlmStatusUI();
    renderBasePopover();
    setConfigFeedback(
      `Configuração salva neste navegador: ${getProviderMeta(cfg.provider)?.nome || cfg.provider} · ${cfg.model}. Ela já tem prioridade sobre o .env do servidor.`,
      "ok"
    );
    showToast("Configuração de LLM salva no navegador.");
  } catch (err) {
    setConfigFeedback(err.message, "err");
  }
}

function handleClearConfig() {
  clearUserLlmConfig();
  document.getElementById("cfg-api-key").value = "";
  document.getElementById("cfg-base-url").value = "";
  document.getElementById("cfg-clear-btn").disabled = true;
  updateLlmStatusUI();
  renderBasePopover();
  setConfigFeedback("Configuração removida deste navegador. O app voltou para o padrão do servidor (.env ou modo local).", "info");
  showToast("Chave removida deste navegador.");
}

/* ==================== EVENTOS & PAN/ZOOM ==================== */
function bindEvents() {
  // Troca de abas (desktop + mobile)
  document.addEventListener("click", (ev) => {
    const tabBtn = ev.target.closest("[data-tab]");
    if (tabBtn) {
      switchTab(tabBtn.dataset.tab);
      return;
    }

    const exBtn = ev.target.closest("[data-example-idx]");
    if (exBtn) {
      const ex = EXAMPLES[Number(exBtn.dataset.exampleIdx)];
      if (ex) runCrivo(ex.texto);
      return;
    }

    const refEl = ev.target.closest("[data-inspect-ref]");
    if (refEl) {
      const fromCosmos = Boolean(refEl.closest("#cosmos-refs"));
      if (fromCosmos) {
        pauseCosmos();
      }
      inspectRef(refEl.dataset.inspectRef, { drawer: fromCosmos || isMobile() || state.tab !== "crivo" });
      return;
    }

    const verifEl = ev.target.closest("[data-open-verif]");
    if (verifEl) {
      openVerificacaoInCrivo(verifEl.dataset.openVerif);
      return;
    }

    const jumpObra = ev.target.closest("[data-filter-obra-jump]");
    if (jumpObra) {
      setObraFilterUI(jumpObra.dataset.filterObraJump);
      runSearch("espírito");
      return;
    }

    const gotoGraph = ev.target.closest("[data-goto-graph]");
    if (gotoGraph) {
      const nid = gotoGraph.dataset.gotoGraph;
      closeDrawer();
      switchTab("grafo");
      document.getElementById("graph-depth").value = "1";
      loadGraph(nid, "1");
      return;
    }

    const focusNode = ev.target.closest("[data-focus-node]");
    if (focusNode) {
      const nid = focusNode.dataset.focusNode;
      loadGraph(nid, state.graph.profundidade === "all" ? "1" : state.graph.profundidade);
      return;
    }

    const graphNode = ev.target.closest("[data-graph-node]");
    if (graphNode) {
      selectGraphNode(graphNode.dataset.graphNode);
      return;
    }

    const detailTab = ev.target.closest("[data-detail-tab]");
    if (detailTab) {
      state.graph.detailTab = detailTab.dataset.detailTab;
      renderGraphDetailPanel();
      return;
    }

    const atomTrigger = ev.target.closest(".atom-trigger");
    if (atomTrigger) {
      const card = atomTrigger.closest(".atom-card");
      const body = card.querySelector(".atom-body");
      const opening = body.hidden;
      body.hidden = !opening;
      card.classList.toggle("open", opening);
      atomTrigger.setAttribute("aria-expanded", String(opening));
      return;
    }

    if (ev.target.id === "search-from-crivo-btn" && state.activeCrivo) {
      const q = state.activeCrivo.afirmacao_original;
      switchTab("explorar");
      runSearch(q);
      return;
    }

    if (ev.target.id === "copy-report-btn" && state.activeCrivo) {
      const md = buildMarkdownReport(state.activeCrivo);
      navigator.clipboard?.writeText(md).then(
        () => showToast("Parecer em Markdown copiado."),
        () => showToast("Não foi possível copiar automaticamente.")
      );
      return;
    }

    // Fechar popover ao clicar fora
    const pop = document.getElementById("base-popover");
    if (!pop.hidden && !ev.target.closest(".base-pill-wrap")) {
      pop.hidden = true;
      document.getElementById("base-pill-btn").setAttribute("aria-expanded", "false");
    }
  });

  // Tema claro/escuro, help guide, onboarding & LLM banner
  document.getElementById("theme-toggle-btn")?.addEventListener("click", toggleTheme);
  document.getElementById("help-btn").addEventListener("click", openHelpGuide);
  document.getElementById("onboarding-dismiss-btn").addEventListener("click", () => {
    document.getElementById("onboarding-card").hidden = true;
    try { localStorage.setItem("espiritai_onboarding_hidden", "1"); } catch (_) {}
  });
  document.getElementById("llm-banner-dismiss-btn")?.addEventListener("click", dismissLlmBanner);

  // Configurações de LLM (BYOK)
  document.getElementById("cfg-provider")?.addEventListener("change", (ev) => {
    setConfigFeedback("");
    syncProviderFields(ev.target.value, { model: "" });
  });
  document.getElementById("cfg-model-select")?.addEventListener("change", (ev) => {
    document.getElementById("cfg-custom-model-group").hidden = ev.target.value !== CUSTOM_MODEL_VALUE;
  });
  document.getElementById("cfg-toggle-key-btn")?.addEventListener("click", (ev) => {
    const inp = document.getElementById("cfg-api-key");
    const showing = inp.type === "text";
    inp.type = showing ? "password" : "text";
    ev.target.textContent = showing ? "Mostrar" : "Ocultar";
  });
  document.getElementById("cfg-fetch-models-btn")?.addEventListener("click", handleFetchModels);
  document.getElementById("cfg-test-btn")?.addEventListener("click", handleTestConnection);
  document.getElementById("cfg-form")?.addEventListener("submit", handleSaveConfig);
  document.getElementById("cfg-clear-btn")?.addEventListener("click", handleClearConfig);

  // Base popover
  document.getElementById("base-pill-btn").addEventListener("click", () => {
    const pop = document.getElementById("base-popover");
    const open = pop.hidden;
    pop.hidden = !open;
    document.getElementById("base-pill-btn").setAttribute("aria-expanded", String(open));
  });

  // Brand link
  document.getElementById("brand-link").addEventListener("click", (ev) => {
    ev.preventDefault();
    switchTab("crivo");
  });

  // Crivo submit/clear
  document.getElementById("crivo-submit-btn").addEventListener("click", () => runCrivo());
  document.getElementById("crivo-clear-btn").addEventListener("click", () => {
    const input = document.getElementById("crivo-input");
    input.value = "";
    state.activeCrivo = null;
    state.activeInspectorRef = null;
    document.getElementById("crivo-result").innerHTML = "";
    const inspector = document.getElementById("source-inspector");
    if (inspector) {
      inspector.innerHTML = `
        <div class="inspector-empty">
          <p class="serif-title">Inspeção da Fonte Literal</p>
          <p class="muted-sm">Clique em qualquer código de referência (<span class="mono-inline">LE-q0176-2</span>, <span class="mono-inline">PR-PLURALIDADE-MUNDOS</span>) para ler o texto literal com pergunta e contexto completo.</p>
        </div>
      `;
    }
    input.focus();
  });
  document.getElementById("crivo-input").addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
      ev.preventDefault();
      runCrivo();
    }
  });

  // Search form & filters
  function setObraFilterUI(val) {
    state.exploreFilters.obra = val;
    const isRe = val === "RE" || /^RE-\d{4}$/.test(val);
    document.querySelectorAll("#filter-obra .chip").forEach((c) => {
      c.classList.toggle("active", !isRe && c.dataset.value === val);
    });
    const reSel = document.getElementById("filter-re-select");
    if (reSel) {
      reSel.value = isRe ? val : "";
      reSel.classList.toggle("active", isRe);
    }
  }

  document.getElementById("search-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    runSearch();
  });
  for (const key of ["obra", "voz", "camada"]) {
    document.getElementById(`filter-${key}`).addEventListener("click", (ev) => {
      const btn = ev.target.closest(".chip");
      if (!btn) return;
      if (key === "obra") {
        setObraFilterUI(btn.dataset.value);
      } else {
        state.exploreFilters[key] = btn.dataset.value;
        btn.parentElement.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === btn));
      }
      if (state.lastSearchQuery) runSearch(state.lastSearchQuery);
    });
  }
  const reSelect = document.getElementById("filter-re-select");
  if (reSelect) {
    reSelect.addEventListener("change", (ev) => {
      const val = ev.target.value || "TODAS";
      setObraFilterUI(val);
      if (state.lastSearchQuery) runSearch(state.lastSearchQuery);
    });
  }

  // Grafo toolbar
  document.getElementById("graph-depth").addEventListener("change", (ev) => {
    loadGraph(state.graph.selectedId || state.graph.foco, ev.target.value);
  });
  document.getElementById("graph-impact-btn").addEventListener("click", () => {
    state.graph.detailTab = "impacto";
    renderGraphDetailPanel();
  });

  const gSearch = document.getElementById("graph-search");
  const gDrop = document.getElementById("graph-search-dropdown");
  gSearch.addEventListener("input", () => {
    const q = gSearch.value.trim().toLowerCase();
    if (!q) {
      gDrop.hidden = true;
      return;
    }
    const hits = state.todosNos
      .filter((n) => n.id.toLowerCase().includes(q) || n.titulo.toLowerCase().includes(q))
      .slice(0, 10);
    if (!hits.length) {
      gDrop.hidden = true;
      return;
    }
    gDrop.innerHTML = hits.map((n) => `
      <button type="button" class="graph-search-item" data-pick-graph="${esc(n.id)}">
        <span class="mono-inline">${esc(n.id)}</span>
        <span>${esc(n.tipo)} · ${esc(truncateLabel(n.titulo, 36))}</span>
      </button>
    `).join("");
    gDrop.hidden = false;
  });
  gDrop.addEventListener("click", (ev) => {
    const item = ev.target.closest("[data-pick-graph]");
    if (!item) return;
    gDrop.hidden = true;
    gSearch.value = "";
    loadGraph(item.dataset.pickGraph, "1");
  });

  // Zoom & Pan SVG
  document.getElementById("zoom-reset-btn").addEventListener("click", () => {
    state.graph.zoom = 1;
    state.graph.panX = 0;
    state.graph.panY = 0;
    renderGraphSvg();
  });
  document.getElementById("zoom-in-btn").addEventListener("click", () => {
    state.graph.zoom = Math.min(2.2, +(state.graph.zoom + 0.15).toFixed(2));
    renderGraphSvg();
  });
  document.getElementById("zoom-out-btn").addEventListener("click", () => {
    state.graph.zoom = Math.max(0.45, +(state.graph.zoom - 0.15).toFixed(2));
    renderGraphSvg();
  });
  const stage = document.getElementById("graph-stage");
  let dragging = false;
  let startX = 0;
  let startY = 0;
  stage.addEventListener("pointerdown", (ev) => {
    if (ev.target.closest("[data-graph-node], .graph-legend, .graph-zoom-controls")) return;
    dragging = true;
    startX = ev.clientX - state.graph.panX;
    startY = ev.clientY - state.graph.panY;
  });
  window.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    state.graph.panX = ev.clientX - startX;
    state.graph.panY = ev.clientY - startY;
    const vp = document.getElementById("graph-viewport");
    if (vp) vp.setAttribute("transform", `translate(${state.graph.panX}, ${state.graph.panY}) scale(${state.graph.zoom})`);
  });
  window.addEventListener("pointerup", () => { dragging = false; });

  // Drawer close + ESC
  document.getElementById("drawer-close-btn").addEventListener("click", closeDrawer);
  document.getElementById("drawer-backdrop").addEventListener("click", closeDrawer);
  window.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      closeDrawer();
      document.getElementById("base-popover").hidden = true;
      gDrop.hidden = true;
    }
  });
}

/* ==================== ABA COSMOS 3D ==================== */
const ROMAN_NUMERALS = ["I", "II", "III", "IV", "V", "VI", "VII"];

function getCosmosActs() {
  const atos = state.cosmos.roteiro?.atos;
  return Array.isArray(atos) && atos.length > 0 ? atos : DEFAULT_ACTS;
}

function getCosmosScales() {
  const escalas = state.cosmos.roteiro?.escalas;
  return Array.isArray(escalas) && escalas.length > 0 ? escalas : COSMOS_SCALES;
}

function persistCosmosPrefs() {
  saveCosmosPrefs(state.cosmos.prefs);
}

function showCosmosNotice(message, timeoutMs = 6000) {
  const el = document.getElementById("cosmos-audio-notice");
  if (!el) return;
  if (!message || !state.cosmos.prefs.rotulos_ativos) {
    el.hidden = true;
    el.textContent = "";
    return;
  }
  el.textContent = message;
  el.hidden = false;
  clearTimeout(showCosmosNotice._t);
  if (timeoutMs > 0) {
    showCosmosNotice._t = setTimeout(() => {
      el.hidden = true;
    }, timeoutMs);
  }
}

const COSMOS_SUBTITLE_TRACKS = [
  { id: "poetica", label: "Português — Contemplativo (Poético)" },
  { id: "n1", label: "Português — Estudo Nível 1 (Kardec)" },
  { id: "completa", label: "Português — Estudo Completo (Nível 1 + 2 + Cosmologia)" },
];

function openCosmosCinema() {
  const cinema = document.getElementById("cosmos-cinema");
  const player = document.getElementById("cosmos-video-player");
  if (!cinema || !player) return;

  const status = state.cosmos.status;
  const hasVideo = Boolean(
    status?.video_disponivel || status?.video_master_disponivel || status?.video_preview_disponivel
  );
  if (!hasVideo) {
    showToast("O vídeo ainda não foi gerado. Execute: python3 video/renderizar.py --preset preview");
    return;
  }
  if (state.cosmos.playing) pauseCosmos();

  const videoUrl = status?.urls?.video_mp4 || "/api/cosmos/midia/video";
  const legendas = status?.legendas || {};
  if (!player.dataset.tracksReady) {
    player.querySelectorAll("track").forEach((t) => t.remove());
    COSMOS_SUBTITLE_TRACKS.forEach(({ id, label }) => {
      const url = legendas[id];
      if (!url) return;
      const track = document.createElement("track");
      track.kind = "subtitles";
      track.srclang = "pt-BR";
      track.label = label;
      track.src = url;
      if (id === "poetica") track.default = true;
      player.appendChild(track);
    });
    player.dataset.tracksReady = "1";
  }
  if (player.dataset.src !== videoUrl) {
    player.src = videoUrl;
    player.dataset.src = videoUrl;
  }
  const dl = document.getElementById("cosmos-cinema-download");
  if (dl) dl.setAttribute("href", videoUrl);

  state.cosmos.lastFocusBeforeCinema = document.activeElement;
  state.cosmos.cinemaOpen = true;
  cinema.hidden = false;
  document.body.classList.add("cosmos-cinema-open");
  const closeBtn = document.getElementById("cosmos-cinema-close");
  if (closeBtn) closeBtn.focus({ preventScroll: true });
  const playPromise = player.play();
  if (playPromise && typeof playPromise.catch === "function") playPromise.catch(() => {});
}

function closeCosmosCinema() {
  const cinema = document.getElementById("cosmos-cinema");
  const player = document.getElementById("cosmos-video-player");
  if (!cinema || cinema.hidden) return;
  cinema.hidden = true;
  state.cosmos.cinemaOpen = false;
  document.body.classList.remove("cosmos-cinema-open");
  if (player) {
    player.pause();
    if (player.dataset.src) {
      player.removeAttribute("src");
      delete player.dataset.src;
      player.load();
    }
  }
  const prev = state.cosmos.lastFocusBeforeCinema;
  state.cosmos.lastFocusBeforeCinema = null;
  if (prev && typeof prev.focus === "function") {
    prev.focus({ preventScroll: true });
  }
}

function updateCosmosVideoAvailabilityUI(status) {
  const streamBtn = document.getElementById("cosmos-stream-open");
  const dlBtn = document.getElementById("cosmos-download-mp4");
  const cinemaDl = document.getElementById("cosmos-cinema-download");
  const badge = document.getElementById("cosmos-video-badge");
  const hasMaster = Boolean(status?.video_master_disponivel);
  const hasPreview = Boolean(status?.video_preview_disponivel);
  const hasVideo = hasMaster || hasPreview || Boolean(status?.video_disponivel);
  const videoUrl = status?.urls?.video_mp4 || "/api/cosmos/midia/video";

  if (streamBtn) streamBtn.hidden = !hasVideo;
  if (dlBtn) {
    dlBtn.hidden = !hasVideo;
    if (hasVideo) {
      const label = hasMaster ? "Baixar MP4 (1080p60)" : "Baixar MP4 (Preview)";
      const span = dlBtn.querySelector("span");
      if (span) span.textContent = label;
      dlBtn.setAttribute("href", videoUrl);
    }
  }
  if (cinemaDl) cinemaDl.setAttribute("href", videoUrl);
  if (badge) {
    badge.hidden = hasVideo;
    const cmd = status?.comando_gerar_video || "python3 video/renderizar.py --preset master";
    badge.innerHTML = `CLI: <span class="mono-inline">${esc(cmd)}</span>`;
  }
  if (!hasVideo) closeCosmosCinema();
}

function renderCosmosTimeline() {
  const container = document.getElementById("cosmos-timeline");
  if (!container) return;
  const atos = getCosmosActs();
  const total = state.cosmos.duration || COSMOS_DURATION_SECONDS;

  container.innerHTML = atos.map((ato, idx) => {
    const start = Number(ato.inicio_s) || 0;
    const end = Number(ato.fim_s) || total;
    const span = Math.max(1, end - start);
    const roman = ROMAN_NUMERALS[idx] || String(idx + 1);
    return `
      <button
        type="button"
        class="cosmos-act-segment"
        data-cosmos-act-idx="${idx}"
        data-inicio-s="${start}"
        style="flex-grow: ${span};"
        title="Ato ${roman}: ${esc(ato.titulo || "")} (${formatCosmosTime(start)}–${formatCosmosTime(end)})"
        aria-label="Ir para Ato ${roman}: ${esc(ato.titulo || "")}"
      >
        <span class="cosmos-act-segment-fill" aria-hidden="true"></span>
        <span class="cosmos-act-segment-label">${roman}</span>
      </button>
    `;
  }).join("");
}

function syncCosmosControlsUI() {
  const p = state.cosmos.prefs;
  const labelsBtn = document.getElementById("cosmos-toggle-labels");
  const narrationBtn = document.getElementById("cosmos-toggle-narration");
  const refsSelect = document.getElementById("cosmos-select-refs");
  const freeCamBtn = document.getElementById("cosmos-toggle-free-cam");
  const resumeBtn = document.getElementById("cosmos-resume-guided-btn");
  const playBtn = document.getElementById("cosmos-play-btn");
  const playIcon = document.getElementById("cosmos-play-icon");
  const playLabel = document.getElementById("cosmos-play-label");

  if (labelsBtn) {
    labelsBtn.setAttribute("aria-pressed", String(p.rotulos_ativos));
    labelsBtn.classList.toggle("active", p.rotulos_ativos);
  }
  if (narrationBtn) {
    narrationBtn.hidden = !COSMOS_NARRATION_ENABLED;
    narrationBtn.setAttribute("aria-pressed", String(COSMOS_NARRATION_ENABLED && p.narracao_ativa));
    narrationBtn.classList.toggle("active", COSMOS_NARRATION_ENABLED && p.narracao_ativa);
  }
  if (refsSelect && refsSelect.value !== p.filtro_referencias) {
    refsSelect.value = p.filtro_referencias;
  }
  const isFree = p.modo_camera === "livre";
  if (freeCamBtn) {
    freeCamBtn.setAttribute("aria-pressed", String(isFree));
    freeCamBtn.classList.toggle("active", isFree);
  }
  if (resumeBtn) {
    resumeBtn.hidden = !isFree;
  }
  if (playBtn) {
    playBtn.setAttribute("aria-pressed", String(state.cosmos.playing));
    playBtn.setAttribute("aria-label", state.cosmos.playing ? "Pausar jornada cósmica" : "Reproduzir jornada cósmica");
  }
  if (playIcon) playIcon.textContent = state.cosmos.playing ? "❚❚" : "▶";
  if (playLabel) playLabel.textContent = state.cosmos.playing ? "Pausar" : "Reproduzir";
}

function renderCosmosSpatialLabels(timeSeconds) {
  const layer = document.getElementById("cosmos-labels-layer");
  if (!layer) return;
  if (!state.cosmos.prefs.rotulos_ativos || !state.cosmos.engine) {
    layer.innerHTML = "";
    return;
  }
  const anchors = state.cosmos.engine.getLabelAnchors(timeSeconds);
  const html = anchors
    .filter((a) => a && a.visible && a.text && a.ndcX > -0.92 && a.ndcX < 0.92 && a.ndcY > -0.78 && a.ndcY < 0.78)
    .map((a) => {
      const leftPct = Math.max(8, Math.min(92, (a.ndcX * 0.5 + 0.5) * 100));
      const topPct = Math.max(14, Math.min(72, (-a.ndcY * 0.5 + 0.5) * 100));
      return `<span class="cosmos-spatial-label" style="left:${leftPct.toFixed(1)}%;top:${topPct.toFixed(1)}%">${esc(a.text)}</span>`;
    })
    .join("");
  layer.innerHTML = html;
}

function renderCosmosActOverlay(timeSeconds, { forceRefs = false } = {}) {
  const actInfo = getActAtTime(timeSeconds, state.cosmos.roteiro);
  const act = actInfo.act || actInfo;
  const p = state.cosmos.prefs;
  const overlay = document.getElementById("cosmos-overlay");
  const refsWrap = document.getElementById("cosmos-refs");
  const epistemicEl = document.getElementById("cosmos-epistemic-note");
  const scaleIndicator = document.getElementById("cosmos-scale-indicator");
  const noticeEl = document.getElementById("cosmos-audio-notice");

  const sample = sampleGuidedCamera(timeSeconds, state.cosmos.roteiro);
  const escalas = getCosmosScales();
  const escalaObj = escalas[Math.min(escalas.length - 1, Math.max(0, sample.scaleIndex))] || escalas[0];
  if (scaleIndicator) {
    scaleIndicator.textContent = `Escala ${sample.scaleIndex + 1}/8 · ${escalaObj.rotulo}`;
  }

  if (overlay) {
    overlay.hidden = !p.rotulos_ativos;
  }
  if (!p.rotulos_ativos && noticeEl) {
    noticeEl.hidden = true;
  }

  const filtered = filterActReferences(act, p.filtro_referencias, p.rotulos_ativos);

  const actPill = document.getElementById("cosmos-act-pill");
  const actTitle = document.getElementById("cosmos-act-title");
  const caption = document.getElementById("cosmos-caption");
  const synthBadge = document.getElementById("cosmos-synthesis-badge");
  const roman = ROMAN_NUMERALS[actInfo.index] || String((actInfo.index || 0) + 1);

  if (actPill) {
    actPill.textContent = `Ato ${roman} · ${formatCosmosTime(act.inicio_s)}–${formatCosmosTime(act.fim_s)}`;
  }
  if (actTitle) actTitle.textContent = act.titulo || "";
  if (caption) caption.textContent = act.legenda_poetica || "";
  if (synthBadge) {
    synthBadge.hidden = !filtered.showSynthesisBadge;
  }

  if (refsWrap) {
    refsWrap.hidden = !filtered.showChips;
    if (forceRefs || state.cosmos.currentActId !== act.id) {
      refsWrap.innerHTML = filtered.showChips
        ? filtered.refs.map((r) => {
            const cls = r.camada === "n2" ? "ref-chip cosmos-ref-n2" : "ref-chip";
            const title = r.camada === "n2"
              ? "Nível 2 (Emmanuel / Teorema condicional) — clique para inspecionar"
              : "Nível 1 (Codificação Espírita) — clique para inspecionar";
            return `<button type="button" class="${cls}" data-inspect-ref="${esc(r.id)}" data-camada="${esc(r.camada)}" title="${title}">${esc(r.id)}</button>`;
          }).join("")
        : "";
    }
  }

  if (epistemicEl) {
    const noteText = p.filtro_referencias === "n1"
      ? (act.nota_epistemologica_n1 || "")
      : (act.nota_epistemologica || "");
    const showNote = p.rotulos_ativos && p.filtro_referencias !== "oculto" && Boolean(noteText);
    epistemicEl.hidden = !showNote;
    if (showNote) {
      epistemicEl.textContent = noteText;
    }
  }

  state.cosmos.currentActId = act.id;
  renderCosmosSpatialLabels(timeSeconds);
}

function updateCosmosTimeUI(timeSeconds) {
  const duration = state.cosmos.duration || COSMOS_DURATION_SECONDS;
  const t = Math.max(0, Math.min(duration, Number(timeSeconds) || 0));
  state.cosmos.currentTime = t;

  const readout = document.getElementById("cosmos-time-readout");
  if (readout) {
    readout.textContent = `${formatCosmosTime(t)} / ${formatCosmosTime(duration)}`;
  }

  const atos = getCosmosActs();
  const segments = document.querySelectorAll("#cosmos-timeline .cosmos-act-segment");
  segments.forEach((seg, idx) => {
    const ato = atos[idx];
    if (!ato) return;
    const start = Number(ato.inicio_s) || 0;
    const end = Number(ato.fim_s) || duration;
    const isLast = idx === atos.length - 1;
    const active = (t >= start && t < end) || (isLast && t <= end && t >= start);
    seg.classList.toggle("active", active);
    const fill = seg.querySelector(".cosmos-act-segment-fill");
    if (fill) {
      const pct = t >= end ? 100 : t <= start ? 0 : ((t - start) / Math.max(1e-6, end - start)) * 100;
      fill.style.width = `${pct.toFixed(1)}%`;
    }
  });

  if (t >= duration && state.cosmos.playing) {
    pauseCosmos();
  }
}

function syncCosmosCanvasSize() {
  if (!state.cosmos.engine || state.cosmos.headless) return;
  const stage = document.getElementById("cosmos-stage");
  if (!stage) return;
  const rect = stage.getBoundingClientRect();
  if (rect.width >= 64 && rect.height >= 64) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    state.cosmos.engine.resize(rect.width, rect.height, dpr);
  }
}

function playCosmos() {
  if (!state.cosmos.engine || state.cosmos.headless) return;
  if (state.cosmos.currentTime >= (state.cosmos.duration || COSMOS_DURATION_SECONDS)) {
    seekCosmos(0);
  }
  state.cosmos.playing = true;
  state.cosmos.engine.play();
  if (state.cosmos.audio) {
    state.cosmos.audio.seek(state.cosmos.currentTime);
    state.cosmos.audio.play();
  }
  syncCosmosControlsUI();
}

function pauseCosmos() {
  state.cosmos.playing = false;
  if (state.cosmos.engine) {
    state.cosmos.engine.pause();
  }
  if (state.cosmos.audio) {
    state.cosmos.audio.pause();
  }
  syncCosmosControlsUI();
}

function seekCosmos(timeSeconds) {
  const duration = state.cosmos.duration || COSMOS_DURATION_SECONDS;
  const t = Math.max(0, Math.min(duration, Number(timeSeconds) || 0));
  state.cosmos.currentTime = t;
  if (state.cosmos.engine) {
    state.cosmos.engine.seek(t);
  }
  if (state.cosmos.audio) {
    state.cosmos.audio.seek(t);
  }
  updateCosmosTimeUI(t);
  renderCosmosActOverlay(t, { forceRefs: true });
}

function setCosmosLabelsEnabled(enabled) {
  state.cosmos.prefs.rotulos_ativos = Boolean(enabled);
  persistCosmosPrefs();
  syncCosmosControlsUI();
  renderCosmosActOverlay(state.cosmos.currentTime, { forceRefs: true });
}

function setCosmosNarrationEnabled(enabled) {
  if (!COSMOS_NARRATION_ENABLED) {
    state.cosmos.prefs.narracao_ativa = false;
    if (state.cosmos.audio) state.cosmos.audio.setNarrationEnabled(false);
    syncCosmosControlsUI();
    return;
  }
  state.cosmos.prefs.narracao_ativa = Boolean(enabled);
  persistCosmosPrefs();
  if (state.cosmos.audio) {
    state.cosmos.audio.setNarrationEnabled(state.cosmos.prefs.narracao_ativa);
  }
  syncCosmosControlsUI();
}

function setCosmosRefFilter(mode) {
  if (!["completo", "n1", "oculto"].includes(mode)) return;
  state.cosmos.prefs.filtro_referencias = mode;
  persistCosmosPrefs();
  syncCosmosControlsUI();
  renderCosmosActOverlay(state.cosmos.currentTime, { forceRefs: true });
}

function setCosmosCameraMode(mode, { smooth = true } = {}) {
  const next = mode === "livre" ? "livre" : "guiada";
  state.cosmos.prefs.modo_camera = next;
  persistCosmosPrefs();
  if (state.cosmos.engine) {
    if (next === "livre") {
      state.cosmos.engine.setMode("livre");
    } else {
      state.cosmos.engine.resetToGuided(smooth);
    }
  }
  syncCosmosControlsUI();
}

function toggleCosmosFullscreen() {
  const stage = document.getElementById("cosmos-stage");
  if (!stage) return;
  if (document.fullscreenElement === stage) {
    document.exitFullscreen?.().catch?.(() => {});
  } else {
    stage.requestFullscreen?.().catch?.(() => {
      showToast("Tela cheia indisponível neste navegador.");
    });
  }
}

function bindCosmosEvents() {
  if (state.cosmos.eventsBound) return;
  state.cosmos.eventsBound = true;

  document.getElementById("cosmos-play-btn")?.addEventListener("click", () => {
    if (state.cosmos.playing) pauseCosmos();
    else playCosmos();
  });

  document.getElementById("cosmos-fullscreen-btn")?.addEventListener("click", toggleCosmosFullscreen);

  document.getElementById("cosmos-stream-open")?.addEventListener("click", openCosmosCinema);
  document.getElementById("cosmos-cinema-close")?.addEventListener("click", closeCosmosCinema);
  document.querySelector("[data-cosmos-cinema-close]")?.addEventListener("click", closeCosmosCinema);

  document.getElementById("cosmos-toggle-labels")?.addEventListener("click", () => {
    setCosmosLabelsEnabled(!state.cosmos.prefs.rotulos_ativos);
  });

  document.getElementById("cosmos-toggle-narration")?.addEventListener("click", () => {
    setCosmosNarrationEnabled(!state.cosmos.prefs.narracao_ativa);
  });

  document.getElementById("cosmos-select-refs")?.addEventListener("change", (ev) => {
    setCosmosRefFilter(ev.target.value);
  });

  document.getElementById("cosmos-toggle-free-cam")?.addEventListener("click", () => {
    const next = state.cosmos.prefs.modo_camera === "livre" ? "guiada" : "livre";
    setCosmosCameraMode(next, { smooth: true });
  });

  document.getElementById("cosmos-resume-guided-btn")?.addEventListener("click", () => {
    setCosmosCameraMode("guiada", { smooth: true });
  });

  document.getElementById("cosmos-volume")?.addEventListener("input", (ev) => {
    const vol = Number(ev.target.value);
    if (state.cosmos.audio) state.cosmos.audio.setVolume(vol);
  });

  document.getElementById("cosmos-timeline")?.addEventListener("click", (ev) => {
    const seg = ev.target.closest("[data-cosmos-act-idx]");
    if (!seg) return;
    const start = Number(seg.dataset.inicioS);
    if (Number.isFinite(start)) {
      seekCosmos(start);
    }
  });

  // Órbita e zoom manual no canvas 3D (US-005)
  const canvas = document.getElementById("cosmos-canvas");
  if (canvas) {
    canvas.addEventListener("pointerdown", (ev) => {
      if (state.cosmos.headless) return;
      if (state.cosmos.prefs.modo_camera !== "livre" && state.cosmos.playing) return;
      state.cosmos.dragging = true;
      state.cosmos.lastPointerX = ev.clientX;
      state.cosmos.lastPointerY = ev.clientY;
      try { canvas.setPointerCapture?.(ev.pointerId); } catch (_) {}
    });

    canvas.addEventListener("pointermove", (ev) => {
      if (!state.cosmos.dragging || !state.cosmos.engine) return;
      const dx = ev.clientX - state.cosmos.lastPointerX;
      const dy = ev.clientY - state.cosmos.lastPointerY;
      state.cosmos.lastPointerX = ev.clientX;
      state.cosmos.lastPointerY = ev.clientY;
      if (Math.abs(dx) + Math.abs(dy) < 0.5) return;
      if (state.cosmos.prefs.modo_camera !== "livre") {
        state.cosmos.prefs.modo_camera = "livre";
        persistCosmosPrefs();
        syncCosmosControlsUI();
      }
      state.cosmos.engine.applyOrbitDelta(dx, dy);
      renderCosmosSpatialLabels(state.cosmos.currentTime);
    });

    const endDrag = () => { state.cosmos.dragging = false; };
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", endDrag);

    canvas.addEventListener("wheel", (ev) => {
      if (state.cosmos.headless || !state.cosmos.engine) return;
      if (state.cosmos.prefs.modo_camera !== "livre" && state.cosmos.playing) return;
      ev.preventDefault();
      if (state.cosmos.prefs.modo_camera !== "livre") {
        state.cosmos.prefs.modo_camera = "livre";
        persistCosmosPrefs();
        syncCosmosControlsUI();
      }
      state.cosmos.engine.applyZoomDelta(ev.deltaY);
      renderCosmosSpatialLabels(state.cosmos.currentTime);
    }, { passive: false });
  }

  // Auto-oculta HUD em tela cheia após 3s sem movimento
  const stage = document.getElementById("cosmos-stage");
  if (stage) {
    const resetFsIdle = () => {
      stage.classList.remove("cosmos-fs-idle");
      clearTimeout(state.cosmos.fsIdleTimer);
      if (document.fullscreenElement === stage) {
        state.cosmos.fsIdleTimer = setTimeout(() => {
          if (document.fullscreenElement === stage) {
            stage.classList.add("cosmos-fs-idle");
          }
        }, 3000);
      }
    };
    stage.addEventListener("pointermove", resetFsIdle);
    document.addEventListener("fullscreenchange", () => {
      resetFsIdle();
      syncCosmosCanvasSize();
    });

    if (typeof ResizeObserver === "function") {
      state.cosmos.resizeObserver = new ResizeObserver(() => {
        syncCosmosCanvasSize();
      });
      state.cosmos.resizeObserver.observe(stage);
    }
  }

  // Atalhos de teclado quando em #cosmos (Espaço, L, N, F)
  window.addEventListener("keydown", (ev) => {
    if (state.cosmos.headless || state.tab !== "cosmos") return;
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    const cinema = document.getElementById("cosmos-cinema");
    if (cinema && !cinema.hidden) {
      if (ev.key === "Escape") {
        ev.preventDefault();
        closeCosmosCinema();
      }
      return;
    }
    const drawer = document.getElementById("drawer-sheet");
    if (drawer && !drawer.hidden) return;
    if (ev.target && ev.target.closest?.("input, textarea, select, [contenteditable]")) return;

    if (ev.key === " ") {
      if (ev.target && ev.target.closest?.("button, a, [role='button']")) return;
      ev.preventDefault();
      if (state.cosmos.playing) pauseCosmos();
      else playCosmos();
      return;
    }
    const lower = ev.key.toLowerCase();
    if (lower === "l") {
      ev.preventDefault();
      setCosmosLabelsEnabled(!state.cosmos.prefs.rotulos_ativos);
    } else if (lower === "n") {
      if (!COSMOS_NARRATION_ENABLED) return;
      ev.preventDefault();
      setCosmosNarrationEnabled(!state.cosmos.prefs.narracao_ativa);
    } else if (lower === "f") {
      ev.preventDefault();
      toggleCosmosFullscreen();
    }
  });
}

async function ensureCosmosInitialized() {
  if (state.cosmos.initialized) return;
  if (state.cosmos.initializingPromise) return state.cosmos.initializingPromise;

  state.cosmos.initializingPromise = (async () => {
    bindCosmosEvents();
    const [roteiroRes, statusRes] = await Promise.allSettled([
      apiGet("/api/cosmos/roteiro"),
      apiGet("/api/cosmos/status"),
    ]);

    const roteiro = roteiroRes.status === "fulfilled" ? roteiroRes.value : null;
    const status = statusRes.status === "fulfilled" ? statusRes.value : (roteiro?.status || null);

    state.cosmos.roteiro = roteiro;
    state.cosmos.status = status;
    state.cosmos.duration = Number(roteiro?.duracao_segundos) || COSMOS_DURATION_SECONDS;

    updateCosmosVideoAvailabilityUI(status);
    renderCosmosTimeline();

    const canvas = document.getElementById("cosmos-canvas");
    if (!canvas) return;

    const stage = document.getElementById("cosmos-stage");
    const rect = stage ? stage.getBoundingClientRect() : { width: 1280, height: 720 };
    const initW = rect.width >= 64 ? rect.width : 1280;
    const initH = rect.height >= 64 ? rect.height : 720;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const engine = new CosmosEngine(canvas, {
      roteiro,
      width: initW,
      height: initH,
      dpr,
      onTimeUpdate: (t) => {
        updateCosmosTimeUI(t);
        if (state.cosmos.audio) {
          state.cosmos.audio.syncTime(t);
        }
        const now = typeof performance !== "undefined" ? performance.now() : Date.now();
        if (now - state.cosmos.lastLabelsRenderTs > 120) {
          state.cosmos.lastLabelsRenderTs = now;
          renderCosmosActOverlay(t);
        }
      },
      onActChange: () => {
        renderCosmosActOverlay(state.cosmos.currentTime, { forceRefs: true });
      },
    });
    state.cosmos.engine = engine;

    if (state.cosmos.prefs.modo_camera === "livre") {
      engine.setMode("livre");
    }

    const webglWarning = document.getElementById("cosmos-webgl-warning");
    if (webglWarning) {
      webglWarning.hidden = !engine.webgl2Unavailable;
    }

    const audio = new CosmosAudioController({
      roteiro,
      trilhaOrquestralUrl: status?.trilha_orquestral_disponivel ? (status.urls?.trilha_orquestral || "/api/cosmos/midia/trilha_orquestral") : null,
      trilhaNarradaUrl:
        COSMOS_NARRATION_ENABLED && status?.trilha_narrada_disponivel
          ? (status.urls?.trilha_narrada || "/api/cosmos/midia/trilha_narrada")
          : null,
      onNotice: ({ message }) => showCosmosNotice(message),
    });
    audio.setNarrationEnabled(COSMOS_NARRATION_ENABLED && state.cosmos.prefs.narracao_ativa);
    state.cosmos.audio = audio;

    // Permite acesso de diagnóstico seguro pelo runner E2E
    window.__cosmosEngineInfo = {
      backend: engine.backend,
      webgl2Unavailable: engine.webgl2Unavailable,
      width: engine.width,
      height: engine.height,
      duration: engine.duration,
    };

    syncCosmosControlsUI();
    updateCosmosTimeUI(0);
    renderCosmosActOverlay(0, { forceRefs: true });
    state.cosmos.initialized = true;
  })();

  try {
    await state.cosmos.initializingPromise;
  } finally {
    state.cosmos.initializingPromise = null;
  }
}

async function initCosmosHeadless() {
  state.cosmos.headless = true;
  state.tab = "cosmos";
  window.__cosmosHeadless = true;
  document.documentElement.classList.add("cosmos-render-mode");
  document.body?.classList.add("cosmos-render-mode");

  document.querySelectorAll(".view").forEach((el) => {
    const active = el.id === "view-cosmos";
    el.hidden = !active;
    el.classList.toggle("active", active);
  });

  let roteiro = null;
  try {
    roteiro = await apiGet("/api/cosmos/roteiro");
  } catch (_) {
    roteiro = null;
  }

  const { width, height } = getCosmosRenderDimensions(
    window.location.search,
    window.innerWidth || 1280,
    window.innerHeight || 720
  );

  const canvas = document.getElementById("cosmos-canvas");
  if (!canvas) {
    throw new Error("Canvas #cosmos-canvas não encontrado no DOM.");
  }
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;

  const engine = new CosmosEngine(canvas, {
    deterministic: true,
    roteiro,
    width,
    height,
    dpr: 1,
  });
  engine.resize(width, height, 1);
  engine.renderFrame(0);

  state.cosmos.roteiro = roteiro;
  state.cosmos.engine = engine;
  state.cosmos.initialized = true;

  window.__cosmosEngine = engine;
  window.__cosmosEngineInfo = {
    backend: engine.backend,
    webgl2Unavailable: engine.webgl2Unavailable,
    width: engine.width,
    height: engine.height,
    duration: engine.duration,
  };
  window.__cosmosRenderFrame = (tempoSegundos) => {
    engine.renderFrame(Number(tempoSegundos) || 0);
    return engine.currentTime;
  };
  return window.__cosmosEngineInfo;
}

/* ==================== BOOT ==================== */
async function init() {
  if (getCosmosRenderMode(window.location.search)) {
    window.__cosmosHeadless = true;
    window.__cosmosEngineReady = initCosmosHeadless();
    await window.__cosmosEngineReady;
    return;
  }

  applyTheme(getCurrentTheme(), { persist: false });
  renderCrivoExamples();
  bindEvents();
  window.addEventListener("hashchange", () => {
    const h = window.location.hash.replace("#", "");
    if (["crivo", "explorar", "grafo", "cosmos", "config"].includes(h) && h !== state.tab) {
      switchTab(h, { skipHash: true });
    }
  });
  try {
    const [resumo, verifs, nos, catalogo] = await Promise.all([
      apiGet("/api/saude"),
      apiGet("/api/verificacoes"),
      apiGet("/api/nos?limite=500"),
      apiGet("/api/llm/provedores"),
    ]);
    state.resumo = resumo;
    state.llmStatus = resumo.llm || null;
    state.llmProviders = catalogo.provedores || [];
    state.permiteUrlLocal = Boolean(catalogo.permite_url_local ?? resumo.llm?.permite_url_local);
    state.verificacoes = verifs.verificacoes || [];
    state.todosNos = nos.nos || [];
    renderBasePopover();
    updateLlmStatusUI();
  } catch (err) {
    showToast(`Erro ao conectar à API: ${err.message}`);
    updateLlmStatusUI();
  }

  let hideOnboarding = false;
  try {
    hideOnboarding =
      localStorage.getItem("espiritai_onboarding_hidden") === "1" ||
      localStorage.getItem("crivarium_onboarding_hidden") === "1";
  } catch (_) {}
  document.getElementById("onboarding-card").hidden = hideOnboarding;

  const hashTab = window.location.hash.replace("#", "");
  if (["crivo", "explorar", "grafo", "cosmos", "config"].includes(hashTab)) {
    switchTab(hashTab, { skipHash: true });
  }
}

init();
