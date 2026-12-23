/**
 * A Sinfonia das Moradas — Helpers puros de preferências, filtragem epistemológica
 * e modo determinístico headless (ES Module zero-dependência, testável em Node.js).
 */

export const COSMOS_PREFS_STORAGE_KEY = "espiritai_cosmos_prefs";

// Narração temporariamente desabilitada (avaliação da qualidade da voz pt-BR).
// Para reativar no futuro, basta tornar este flag `true` e reexpor o toggle/webVTT de narração.
export const COSMOS_NARRATION_ENABLED = false;

export const DEFAULT_COSMOS_PREFS = Object.freeze({
  rotulos_ativos: true,
  narracao_ativa: false,
  filtro_referencias: "completo",
  modo_camera: "guiada",
});

const VALID_REF_FILTERS = new Set(["completo", "n1", "oculto"]);
const VALID_CAMERA_MODES = new Set(["guiada", "livre"]);

const N2_PREFIXES = ["ACL-", "P-ACL-"];
const N2_EXACT_IDS = new Set([
  "C-GOVERNADOR-PLANETARIO",
  "C-EXILIO-PLANETARIO",
  "T9",
  "T10",
  "T11",
]);

/**
 * Retorna true se o identificador pertence ao estrato Nível 2 / Emmanuel / teoremas T9–T11.
 */
export function isN2Reference(refId) {
  const id = String(refId || "").trim();
  if (!id) return false;
  if (N2_EXACT_IDS.has(id)) return true;
  return N2_PREFIXES.some((prefix) => id.startsWith(prefix));
}

/**
 * Normaliza preferências com padrões seguros (Narração sempre false por padrão).
 */
export function normalizeCosmosPrefs(raw) {
  const obj = raw && typeof raw === "object" ? raw : {};
  const filtro = String(obj.filtro_referencias || "").trim();
  const modo = String(obj.modo_camera || "").trim();
  return {
    rotulos_ativos: typeof obj.rotulos_ativos === "boolean" ? obj.rotulos_ativos : DEFAULT_COSMOS_PREFS.rotulos_ativos,
    narracao_ativa: COSMOS_NARRATION_ENABLED && obj.narracao_ativa === true,
    filtro_referencias: VALID_REF_FILTERS.has(filtro) ? filtro : DEFAULT_COSMOS_PREFS.filtro_referencias,
    modo_camera: VALID_CAMERA_MODES.has(modo) ? modo : DEFAULT_COSMOS_PREFS.modo_camera,
  };
}

function resolveStorage(explicitStorage) {
  if (explicitStorage !== undefined) return explicitStorage;
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null;
  }
}

/**
 * Lê preferências do localStorage de forma tolerante a falhas (US-003.EC-1).
 */
export function loadCosmosPrefs(storage) {
  try {
    const store = resolveStorage(storage);
    if (!store || typeof store.getItem !== "function") {
      return { ...DEFAULT_COSMOS_PREFS };
    }
    const raw = store.getItem(COSMOS_PREFS_STORAGE_KEY);
    if (!raw) return { ...DEFAULT_COSMOS_PREFS };
    return normalizeCosmosPrefs(JSON.parse(raw));
  } catch {
    return { ...DEFAULT_COSMOS_PREFS };
  }
}

/**
 * Grava preferências no localStorage de forma tolerante a falhas.
 */
export function saveCosmosPrefs(prefs, storage) {
  const normalized = normalizeCosmosPrefs(prefs);
  try {
    const store = resolveStorage(storage);
    if (!store || typeof store.setItem !== "function") {
      return false;
    }
    store.setItem(COSMOS_PREFS_STORAGE_KEY, JSON.stringify(normalized));
    return true;
  } catch {
    return false;
  }
}

/**
 * Filtra referências canônicas do ato conforme filtro epistemológico e toggle de rótulos.
 * Garante que no modo "n1" nenhum código ACL-*, P-ACL-*, C-GOVERNADOR-PLANETARIO,
 * C-EXILIO-PLANETARIO ou T9–T11 apareça, e que com rotulosAtivos=false nada seja exibido.
 */
export function filterActReferences(act, filterMode = "completo", rotulosAtivos = true) {
  const showOverlay = Boolean(rotulosAtivos);
  const mode = VALID_REF_FILTERS.has(filterMode) ? filterMode : "completo";

  if (!showOverlay || mode === "oculto" || !act || typeof act !== "object") {
    return {
      showOverlay,
      showChips: false,
      showSynthesisBadge: false,
      refs: [],
    };
  }

  const seen = new Set();
  const refs = [];

  const n1List = Array.isArray(act.referencias_n1) ? act.referencias_n1 : [];
  for (const rawId of n1List) {
    const id = String(rawId || "").trim();
    if (!id || seen.has(id) || isN2Reference(id)) continue;
    seen.add(id);
    refs.push({ id, camada: "n1" });
  }

  if (mode === "completo") {
    const n2List = Array.isArray(act.referencias_n2) ? act.referencias_n2 : [];
    for (const rawId of n2List) {
      const id = String(rawId || "").trim();
      if (!id || seen.has(id)) continue;
      seen.add(id);
      refs.push({ id, camada: "n2" });
    }
  }

  return {
    showOverlay: true,
    showChips: refs.length > 0,
    showSynthesisBadge: mode === "completo" && Boolean(act.eh_sintese_cosmologica),
    refs,
  };
}

/**
 * Formata segundos inteiros/decimais em MM:SS (ex.: 95 -> "1:35").
 */
export function formatCosmosTime(seconds) {
  const safe = Number.isFinite(Number(seconds)) ? Math.max(0, Math.floor(Number(seconds))) : 0;
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

/**
 * Indica se a URL solicitou o modo determinístico headless (?cosmos_render=1).
 */
export function getCosmosRenderMode(searchString) {
  try {
    const params = new URLSearchParams(String(searchString || ""));
    return params.get("cosmos_render") === "1";
  } catch {
    return false;
  }
}

/**
 * Lê dimensões opcionais ?width=...&height=... para o modo headless.
 */
export function getCosmosRenderDimensions(searchString, fallbackWidth = 1280, fallbackHeight = 720) {
  const clampDim = (val, fallback, min, max) => {
    const n = Number(val);
    if (!Number.isFinite(n) || n <= 0) return Math.max(min, Math.min(max, Math.round(fallback)));
    return Math.max(min, Math.min(max, Math.round(n)));
  };
  try {
    const params = new URLSearchParams(String(searchString || ""));
    return {
      width: clampDim(params.get("width"), fallbackWidth, 64, 7680),
      height: clampDim(params.get("height"), fallbackHeight, 64, 4320),
    };
  } catch {
    return {
      width: clampDim(NaN, fallbackWidth, 64, 7680),
      height: clampDim(NaN, fallbackHeight, 64, 4320),
    };
  }
}
