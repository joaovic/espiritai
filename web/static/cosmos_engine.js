/**
 * A Sinfonia das Moradas — Motor Gráfico 3D WebGL2 Determinístico
 * ES Module nativo zero-dependência (com fallback Canvas 2D).
 *
 * Funções puras exportadas podem ser importadas diretamente em Node.js
 * sem exigir window/document no carregamento do módulo.
 */

export const COSMOS_DURATION_SECONDS = 270;

export const COSMOS_SCALES = [
  { indice: 0, id: "ORBE", rotulo: "Esfera Planetária (Orbe)", log10_metros: 7.1 },
  { indice: 1, id: "SISTEMA_SOLAR", rotulo: "Sistema Solar", log10_metros: 12.6 },
  { indice: 2, id: "AGLOMERADO_ESTELAR", rotulo: "Aglomerado Estelar Local", log10_metros: 17.5 },
  { indice: 3, id: "VIA_LACTEA", rotulo: "Galáxia Via Láctea", log10_metros: 21.0 },
  { indice: 4, id: "GRUPO_LOCAL", rotulo: "Grupo Local (M31 · Via Láctea · M33)", log10_metros: 22.5 },
  { indice: 5, id: "VIRGEM", rotulo: "Aglomerado de Virgem", log10_metros: 23.8 },
  { indice: 6, id: "LANIAKEA", rotulo: "Superaglomerado Laniakea", log10_metros: 24.7 },
  { indice: 7, id: "TEIA_COSMICA", rotulo: "Teia Cósmica", log10_metros: 26.0 },
];

export const DEFAULT_ACTS = [
  {
    id: "ATO_1",
    ordem: 1,
    titulo: "O Universo Criança e a Criação Perpétua",
    inicio_s: 0,
    fim_s: 40,
    escala_indice: 0,
    escala_cosmologica: "Berçários Estelares Primordiais em Expansão",
    camera_keyframes: [
      { t: 0, position: [0.0, 2.2, 16.5], target: [0.0, 0.2, 0.0], fov: 46 },
      { t: 20, position: [6.8, 3.0, 12.8], target: [-0.4, 0.3, -1.2], fov: 45 },
      { t: 40, position: [8.6, 4.1, 10.6], target: [0.0, 0.0, 0.0], fov: 44 },
    ],
    rotulos_cena: [
      { id: "bercario", texto: "Berçários Estelares em Expansão Contínua", pos: [-3.2, 1.8, -2.5] },
      { id: "jovens_sois", texto: "Novos Sóis em Formação", pos: [3.6, -1.1, -3.5] },
    ],
  },
  {
    id: "ATO_2",
    ordem: 2,
    titulo: "O Divino Escultor e Novos Espíritos",
    inicio_s: 40,
    fim_s: 80,
    escala_indice: 0,
    escala_cosmologica: "Disco Protoplanetário e Jovem Orbe",
    camera_keyframes: [
      { t: 40, position: [8.6, 4.1, 10.6], target: [0.0, 0.0, 0.0], fov: 44 },
      { t: 58, position: [3.4, 2.6, 6.2], target: [0.0, 0.0, 0.0], fov: 42 },
      { t: 80, position: [-2.8, 1.9, 5.8], target: [0.0, 0.1, 0.0], fov: 42 },
    ],
    rotulos_cena: [
      { id: "jovem_terra", texto: "Jovem Terra em Estabilização", pos: [0.0, 1.55, 0.0] },
      { id: "novas_centelhas", texto: "Criação Permanente de Espíritos", pos: [-2.6, 1.3, 0.8] },
    ],
  },
  {
    id: "ATO_3",
    ordem: 3,
    titulo: "Transição em Capela e Exílio Acolhido pelo Cristo",
    inicio_s: 80,
    fim_s: 130,
    escala_indice: 1,
    escala_cosmologica: "Sistema de Capela (~42 anos-luz) → Jovem Terra",
    camera_keyframes: [
      { t: 80, position: [-2.8, 1.9, 5.8], target: [0.0, 0.1, 0.0], fov: 42 },
      { t: 94, position: [-9.2, 4.6, 13.8], target: [-3.4, 1.2, -5.2], fov: 48 },
      { t: 108, position: [5.4, 2.8, 10.6], target: [-2.1, 0.8, -3.0], fov: 47 },
      { t: 118, position: [4.2, 2.2, 8.2], target: [-0.8, 0.4, -1.2], fov: 44 },
      { t: 130, position: [6.8, 3.8, 9.8], target: [0.0, 0.2, 0.0], fov: 45 },
    ],
    rotulos_cena: [
      { id: "capela", texto: "Sistema Binário de Capela (~42 anos-luz)", pos: [-9.2, 3.2, -13.0] },
      { id: "fluxo_exilados", texto: "Corrente Migratória (Brilho Intelectual Preservado)", pos: [-4.0, 1.7, -5.2] },
      { id: "cristo_acolhimento", texto: "Cristo da Terra · Halo de Misericórdia", pos: [0.0, 1.95, 0.0] },
    ],
  },
  {
    id: "ATO_4",
    ordem: 4,
    titulo: "Auxílio Interplanetário Missionário",
    inicio_s: 130,
    fim_s: 170,
    escala_indice: 2,
    escala_cosmologica: "Pontes Missionárias entre Mundos",
    camera_keyframes: [
      { t: 130, position: [6.8, 3.8, 9.8], target: [0.0, 0.2, 0.0], fov: 45 },
      { t: 150, position: [-1.8, 5.8, 12.6], target: [0.0, -0.4, 0.0], fov: 47 },
      { t: 170, position: [3.2, 3.4, 8.2], target: [0.0, 0.15, 0.0], fov: 44 },
    ],
    rotulos_cena: [
      { id: "caravana_missionaria", texto: "Caravanas de Espíritos Missionários", pos: [2.8, 2.7, -1.2] },
      { id: "mundo_receptor", texto: "Ondas de Intelecto (Azul) e Moral (Ouro)", pos: [-4.2, -1.1, 1.2] },
    ],
  },
  {
    id: "ATO_5",
    ordem: 5,
    titulo: "O Cristo, os Arcanjos e o Rebanho Imperdível",
    inicio_s: 170,
    fim_s: 205,
    escala_indice: 0,
    escala_cosmologica: "Orbe sob a Tutela do Cristo Planetário e 12 Arcanjos",
    camera_keyframes: [
      { t: 170, position: [3.2, 3.4, 8.2], target: [0.0, 0.15, 0.0], fov: 44 },
      { t: 188, position: [-4.4, 4.9, 7.2], target: [0.0, 0.2, 0.0], fov: 43 },
      { t: 205, position: [0.8, 2.9, 7.8], target: [0.0, 0.0, 0.0], fov: 44 },
    ],
    rotulos_cena: [
      { id: "arcanjos", texto: "Coroa Orbital dos 12 Arcanjos", pos: [3.2, 1.15, 0.0] },
      { id: "pastor", texto: "Cristo Planetário · Filamentos Pastorais", pos: [0.0, 2.1, 0.0] },
    ],
  },
  {
    id: "ATO_6",
    ordem: 6,
    titulo: "Da Esfera Planetária a Laniakea",
    inicio_s: 205,
    fim_s: 245,
    escala_indice: 6,
    escala_cosmologica: "Hierarquia Cósmica em 8 Escalas até a Teia Cósmica",
    camera_keyframes: [
      { t: 205, position: [0.8, 2.9, 7.8], target: [0.0, 0.0, 0.0], fov: 44 },
      { t: 215, position: [8.5, 9.5, 19.0], target: [0.0, 0.0, 0.0], fov: 48 },
      { t: 226, position: [-14.0, 17.5, 31.0], target: [0.0, 0.0, 0.0], fov: 51 },
      { t: 236, position: [18.0, 24.0, 44.0], target: [0.0, 0.0, 0.0], fov: 53 },
      { t: 245, position: [10.0, 28.0, 56.0], target: [0.0, 0.0, 0.0], fov: 55 },
    ],
    rotulos_cena: [
      { id: "via_lactea", texto: "Via Láctea", pos: [0.0, 2.0, 0.0] },
      { id: "andromeda", texto: "Andrômeda (M31)", pos: [14.0, 3.0, -9.0] },
      { id: "virgem", texto: "Aglomerado de Virgem", pos: [-16.0, 6.0, -14.0] },
      { id: "laniakea", texto: "Superaglomerado Laniakea", pos: [0.0, -8.5, 0.0] },
    ],
  },
  {
    id: "ATO_7",
    ordem: 7,
    titulo: "A Orquestração Suprema de Deus",
    inicio_s: 245,
    fim_s: 270,
    escala_indice: 7,
    escala_cosmologica: "Teia Cósmica sob a Onda Harmônica Onipresente",
    camera_keyframes: [
      { t: 245, position: [10.0, 28.0, 56.0], target: [0.0, 0.0, 0.0], fov: 55 },
      { t: 258, position: [-14.0, 26.0, 60.0], target: [0.0, 0.0, 0.0], fov: 56 },
      { t: 270, position: [0.0, 30.0, 64.0], target: [0.0, 0.0, 0.0], fov: 56 },
    ],
    rotulos_cena: [
      { id: "teia", texto: "Teia Cósmica em Criação Perpétua", pos: [0.0, 12.0, 0.0] },
      { id: "onda", texto: "Onda Harmônica Onipresente (Não-Antropomórfica)", pos: [-16.0, -6.0, 0.0] },
    ],
  },
];

// ---------------------------------------------------------------------------
// Utilitários numéricos e funções puras (Node.js safe)
// ---------------------------------------------------------------------------

const ORBIT_PITCH_MIN = -1.48;
const ORBIT_PITCH_MAX = 1.48;
const ORBIT_LIMITS_BY_SCALE = [
  [2.4, 34.0],  // 0: Orbe
  [3.0, 48.0],  // 1: Sistema Solar / Capela
  [3.5, 56.0],  // 2: Aglomerado Estelar
  [4.0, 72.0],  // 3: Via Láctea
  [5.0, 88.0],  // 4: Grupo Local
  [6.0, 108.0], // 5: Virgem
  [7.0, 128.0], // 6: Laniakea
  [8.0, 148.0], // 7: Teia Cósmica
];

function finiteOr(val, fallback) {
  const n = Number(val);
  return Number.isFinite(n) ? n : fallback;
}

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0 || 1e-6), 0, 1);
  return t * t * (3 - 2 * t);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function lerpVec3(a, b, t) {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

function catmullRomVec3(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  const out = [0, 0, 0];
  for (let i = 0; i < 3; i++) {
    out[i] =
      0.5 *
      (2 * p1[i] +
        (-p0[i] + p2[i]) * t +
        (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 +
        (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3);
  }
  return out;
}

function normalizeYaw(rawYaw) {
  if (!Number.isFinite(rawYaw)) return 0;
  // Usa resto seguro para evitar perda de precisão em valores astronômicos (ex.: ±1e9)
  const twoPi = Math.PI * 2;
  let y = rawYaw % twoPi;
  if (!Number.isFinite(y)) return 0;
  if (y > Math.PI) y -= twoPi;
  if (y < -Math.PI) y += twoPi;
  return y;
}

function resolveActs(roteiro) {
  if (roteiro && Array.isArray(roteiro.atos) && roteiro.atos.length >= 1) {
    return roteiro.atos;
  }
  return DEFAULT_ACTS;
}

function resolveDuration(roteiro) {
  const d = Number(roteiro?.duracao_segundos);
  if (Number.isFinite(d) && d > 0) return d;
  const acts = resolveActs(roteiro);
  const lastEnd = Number(acts[acts.length - 1]?.fim_s);
  return Number.isFinite(lastEnd) && lastEnd > 0 ? lastEnd : COSMOS_DURATION_SECONDS;
}

/**
 * Garante limites seguros de órbita/zoom para a câmera livre 3D (US-005.EC-1).
 * Nunca retorna NaN ou Infinity mesmo para entradas extremas (±1e9, NaN, undefined).
 */
export function clampOrbitState(state, scaleIndex = 0) {
  const s = state && typeof state === "object" ? state : {};
  const idx = clamp(Math.round(finiteOr(scaleIndex, s.scaleIndex ?? 0)), 0, ORBIT_LIMITS_BY_SCALE.length - 1);
  const [minDist, maxDist] = ORBIT_LIMITS_BY_SCALE[idx];
  const rawDist = finiteOr(s.distance, clamp(10.0, minDist, maxDist));
  const rawPitch = finiteOr(s.pitch, 0.25);
  const rawYaw = finiteOr(s.yaw, 0.0);
  const rawTarget = Array.isArray(s.target) ? s.target : [0, 0, 0];

  return {
    distance: clamp(rawDist, minDist, maxDist),
    pitch: clamp(rawPitch, ORBIT_PITCH_MIN, ORBIT_PITCH_MAX),
    yaw: normalizeYaw(rawYaw),
    target: [
      clamp(finiteOr(rawTarget[0], 0), -100, 100),
      clamp(finiteOr(rawTarget[1], 0), -100, 100),
      clamp(finiteOr(rawTarget[2], 0), -100, 100),
    ],
  };
}

/**
 * Detecta o backend gráfico disponível para o canvas fornecido (US-002.EC-1).
 */
export function detectRenderBackend(canvas) {
  if (!canvas || typeof canvas.getContext !== "function") {
    return "canvas2d";
  }
  try {
    const gl = canvas.getContext("webgl2");
    return gl ? "webgl2" : "canvas2d";
  } catch {
    return "canvas2d";
  }
}

/**
 * Retorna o ato ativo e seu progresso local em [0..1] para um dado instante.
 */
export function getActAtTime(timeSeconds, roteiro) {
  const acts = resolveActs(roteiro);
  const duration = resolveDuration(roteiro);
  const t = clamp(finiteOr(timeSeconds, 0), 0, duration);

  for (let i = 0; i < acts.length; i++) {
    const a = acts[i];
    const start = finiteOr(a.inicio_s, 0);
    const end = finiteOr(a.fim_s, duration);
    const isLast = i === acts.length - 1;
    if ((t >= start && t < end) || (isLast && t <= end)) {
      const span = Math.max(1e-6, end - start);
      const localTime = clamp(t - start, 0, span);
      const localProgress = clamp(localTime / span, 0, 1);
      return {
        ...a,
        index: i,
        act: a,
        localTime,
        localProgress,
        time: t,
      };
    }
  }

  const fallback = acts[acts.length - 1] || DEFAULT_ACTS[0];
  return {
    ...fallback,
    index: acts.length - 1,
    act: fallback,
    localTime: 0,
    localProgress: 1,
    time: t,
  };
}

/**
 * Progresso contínuo [0..1] ao longo das 8 escalas cósmicas (0..270s).
 */
export function getScaleProgress(timeSeconds) {
  const t = clamp(finiteOr(timeSeconds, 0), 0, COSMOS_DURATION_SECONDS);
  if (t <= 80) return lerp(0.0, 0.06, t / 80);
  if (t <= 130) return lerp(0.06, 0.14, (t - 80) / 50);
  if (t <= 170) return lerp(0.14, 0.19, (t - 130) / 40);
  if (t <= 205) return lerp(0.19, 0.22, (t - 170) / 35);
  if (t <= 245) {
    // Recuo exponencial contínuo pelas 8 escalas (Ato VI)
    const u = smoothstep(205, 245, t);
    return lerp(0.22, 0.92, Math.pow(u, 0.92));
  }
  return lerp(0.92, 1.0, smoothstep(245, 270, t));
}

function buildKeyframeList(roteiro) {
  const acts = resolveActs(roteiro);
  const points = [];
  for (let i = 0; i < acts.length; i++) {
    const act = acts[i];
    const defaultAct = DEFAULT_ACTS[Math.min(i, DEFAULT_ACTS.length - 1)];
    const kfs = Array.isArray(act.camera_keyframes) && act.camera_keyframes.length > 0
      ? act.camera_keyframes
      : defaultAct.camera_keyframes;

    for (const kf of kfs) {
      const kt = finiteOr(kf.t ?? kf.tempo_s ?? kf.time, NaN);
      const pos = kf.position ?? kf.pos ?? kf.posicao;
      const tgt = kf.target ?? kf.alvo ?? [0, 0, 0];
      if (!Number.isFinite(kt) || !Array.isArray(pos) || pos.length < 3) continue;
      const safePos = [finiteOr(pos[0], 0), finiteOr(pos[1], 2), finiteOr(pos[2], 12)];
      const safeTgt = Array.isArray(tgt) && tgt.length >= 3
        ? [finiteOr(tgt[0], 0), finiteOr(tgt[1], 0), finiteOr(tgt[2], 0)]
        : [0, 0, 0];
      points.push({
        t: kt,
        position: safePos,
        target: safeTgt,
        fov: clamp(finiteOr(kf.fov, 45), 28, 72),
      });
    }
  }

  if (points.length === 0) {
    for (const da of DEFAULT_ACTS) {
      for (const kf of da.camera_keyframes) {
        points.push({ ...kf, position: [...kf.position], target: [...kf.target] });
      }
    }
  }

  points.sort((a, b) => a.t - b.t);
  // Deduplica timestamps idênticos mantendo o último
  const deduped = [];
  for (const pt of points) {
    if (deduped.length > 0 && Math.abs(deduped[deduped.length - 1].t - pt.t) < 1e-4) {
      deduped[deduped.length - 1] = pt;
    } else {
      deduped.push(pt);
    }
  }
  return deduped;
}

function windowWeight(t, start, end, fade = 4.0) {
  return smoothstep(start - fade, start + fade, t) * (1 - smoothstep(end - fade, end + fade, t));
}

function computeSceneParams(t) {
  // Pesos suaves de transição entre os 7 atos
  const act1 = 1 - smoothstep(35, 45, t);
  const act2 = windowWeight(t, 40, 80, 4.5);
  const act3 = windowWeight(t, 80, 130, 5.0);
  const act4 = windowWeight(t, 130, 170, 4.5);
  const act5 = windowWeight(t, 170, 205, 4.5);
  const act6 = windowWeight(t, 205, 245, 5.0);
  const act7 = smoothstep(239, 250, t);

  // Maturidade planetária: incandescente → expiação oceânica → regeneração → celeste
  const planetMaturity = clamp(
    smoothstep(42, 76, t) * 0.42 +
    smoothstep(130, 172, t) * 0.24 +
    smoothstep(172, 206, t) * 0.34,
    0,
    1
  );

  // Clímax de acolhimento luminoso de Capela na Terra aos 110s
  const dist110 = (t - 110) / 11.5;
  const welcomeClimax = Math.exp(-dist110 * dist110);

  // Escala logarítmica para morph de estruturas cósmicas nos Atos VI–VII
  const cosmicZoom = smoothstep(205, 248, t);

  return {
    act1,
    act2,
    act3,
    act4,
    act5,
    act6,
    act7,
    nebulaIntensity: clamp(0.95 * act1 + 0.55 * act2 + 0.72 * act3 + 0.48 * act4 + 0.52 * act5 + 0.46 * act6 + 0.90 * act7, 0.25, 1.0),
    planetMaturity,
    capelaFlow: act3,
    welcomeClimax: clamp(welcomeClimax * act3 * 1.15, 0, 1),
    missionArcs: act4,
    archangelCrown: clamp(act5 + act4 * 0.15 + act6 * (1 - smoothstep(205, 218, t)), 0, 1),
    pastoralMesh: clamp(act5 + act3 * 0.22 * welcomeClimax, 0, 1),
    cosmicZoom,
    harmonicWave: clamp(act7 * 0.95 + act6 * smoothstep(232, 245, t) * 0.25, 0, 1),
    // Visibilidade dos globos próximos (dissolvem suavemente ao recuar para escalas galácticas)
    orbVisibility: 1 - smoothstep(209, 221, t),
    protoDisk: act2 * (1 - smoothstep(74, 86, t)),
    newSparks: clamp(act2 + act1 * 0.35, 0, 1),
  };
}

/**
 * Amostra a câmera guiada e todos os parâmetros de cena para `timeSeconds`.
 * Usa spline Catmull-Rom sobre os keyframes do roteiro (ou curva padrão embutida).
 */
export function sampleGuidedCamera(timeSeconds, roteiro) {
  const duration = resolveDuration(roteiro);
  const t = clamp(finiteOr(timeSeconds, 0), 0, duration);
  const actInfo = getActAtTime(t, roteiro);
  const kfs = buildKeyframeList(roteiro);

  let pos;
  let tgt;
  let fov;

  if (kfs.length === 1) {
    pos = [...kfs[0].position];
    tgt = [...kfs[0].target];
    fov = kfs[0].fov;
  } else if (t <= kfs[0].t) {
    pos = [...kfs[0].position];
    tgt = [...kfs[0].target];
    fov = kfs[0].fov;
  } else if (t >= kfs[kfs.length - 1].t) {
    const last = kfs[kfs.length - 1];
    pos = [...last.position];
    tgt = [...last.target];
    fov = last.fov;
  } else {
    let seg = 0;
    for (let i = 0; i < kfs.length - 1; i++) {
      if (t >= kfs[i].t && t <= kfs[i + 1].t) {
        seg = i;
        break;
      }
    }
    const k1 = kfs[seg];
    const k2 = kfs[seg + 1];
    const k0 = kfs[Math.max(0, seg - 1)];
    const k3 = kfs[Math.min(kfs.length - 1, seg + 2)];
    const localU = clamp((t - k1.t) / Math.max(1e-6, k2.t - k1.t), 0, 1);
    const easedU = lerp(localU, localU * localU * (3 - 2 * localU), 0.35);

    pos = catmullRomVec3(k0.position, k1.position, k2.position, k3.position, easedU);
    tgt = catmullRomVec3(k0.target, k1.target, k2.target, k3.target, easedU);
    fov = lerp(k1.fov, k2.fov, easedU);
  }

  // Suave respiração cinematográfica determinística
  const driftX = Math.sin(t * 0.21) * 0.14;
  const driftY = Math.cos(t * 0.17) * 0.09;
  pos = [finiteOr(pos[0] + driftX, 0), finiteOr(pos[1] + driftY, 2), finiteOr(pos[2], 12)];
  tgt = [finiteOr(tgt[0], 0), finiteOr(tgt[1], 0), finiteOr(tgt[2], 0)];
  fov = clamp(finiteOr(fov, 45), 28, 72);

  const scaleProgress = getScaleProgress(t);
  let scaleIndex = finiteOr(actInfo.escala_indice, 0);
  if (t >= 205 && t <= 245) {
    scaleIndex = Math.round(lerp(0, 7, smoothstep(205, 245, t)));
  } else if (t > 245) {
    scaleIndex = 7;
  }
  scaleIndex = clamp(Math.round(scaleIndex), 0, 7);

  return {
    time: t,
    actIndex: actInfo.index,
    actId: actInfo.id || `ATO_${actInfo.index + 1}`,
    actProgress: actInfo.localProgress,
    scaleIndex,
    scaleProgress,
    position: pos,
    target: tgt,
    fov,
    params: computeSceneParams(t),
  };
}

/**
 * Projeta uma posição 3D mundial para coordenadas de tela (px) dado viewProjMatrix column-major.
 */
export function projectLabelToScreen(pos3, viewProjMatrix, width, height) {
  const wScreen = finiteOr(width, 0);
  const hScreen = finiteOr(height, 0);
  if (
    !Array.isArray(pos3) || pos3.length < 3 ||
    !viewProjMatrix || viewProjMatrix.length < 16 ||
    wScreen <= 0 || hScreen <= 0
  ) {
    return { x: 0, y: 0, ndcX: 0, ndcY: 0, ndcZ: 1, depth: 1, visible: false };
  }

  const x = finiteOr(pos3[0], NaN);
  const y = finiteOr(pos3[1], NaN);
  const z = finiteOr(pos3[2], NaN);
  if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) {
    return { x: 0, y: 0, ndcX: 0, ndcY: 0, ndcZ: 1, depth: 1, visible: false };
  }

  const m = viewProjMatrix;
  const cx = m[0] * x + m[4] * y + m[8] * z + m[12];
  const cy = m[1] * x + m[5] * y + m[9] * z + m[13];
  const cz = m[2] * x + m[6] * y + m[10] * z + m[14];
  const cw = m[3] * x + m[7] * y + m[11] * z + m[15];

  if (!Number.isFinite(cw) || cw <= 1e-4) {
    return { x: 0, y: 0, ndcX: 0, ndcY: 0, ndcZ: 1, depth: cw, visible: false };
  }

  const ndcX = cx / cw;
  const ndcY = cy / cw;
  const ndcZ = cz / cw;
  const visible = ndcZ >= -1 && ndcZ <= 1 && ndcX >= -1.12 && ndcX <= 1.12 && ndcY >= -1.12 && ndcY <= 1.12;

  return {
    x: (ndcX * 0.5 + 0.5) * wScreen,
    y: (1 - (ndcY * 0.5 + 0.5)) * hScreen,
    ndcX,
    ndcY,
    ndcZ,
    depth: cw,
    visible,
  };
}

// ---------------------------------------------------------------------------
// Álgebra linear 4x4 (column-major, compatível com GLSL / WebGL2)
// ---------------------------------------------------------------------------

function vec3Sub(a, b) {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

function vec3Cross(a, b) {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}

function vec3Norm(a) {
  const len = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / len, a[1] / len, a[2] / len];
}

function vec3Dot(a, b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function mat4Perspective(out, fovDeg, aspect, near, far) {
  const f = 1.0 / Math.tan((fovDeg * Math.PI) / 360);
  const nf = 1 / (near - far);
  out.fill(0);
  out[0] = f / (aspect || 1);
  out[5] = f;
  out[10] = (far + near) * nf;
  out[11] = -1;
  out[14] = 2 * far * near * nf;
  return out;
}

function mat4LookAt(out, eye, target, up) {
  const z = vec3Norm(vec3Sub(eye, target));
  const x = vec3Norm(vec3Cross(up, z));
  const y = vec3Cross(z, x);

  out[0] = x[0]; out[4] = x[1]; out[8]  = x[2]; out[12] = -vec3Dot(x, eye);
  out[1] = y[0]; out[5] = y[1]; out[9]  = y[2]; out[13] = -vec3Dot(y, eye);
  out[2] = z[0]; out[6] = z[1]; out[10] = z[2]; out[14] = -vec3Dot(z, eye);
  out[3] = 0;    out[7] = 0;    out[11] = 0;    out[15] = 1;
  return out;
}

function mat4Multiply(out, a, b) {
  for (let col = 0; col < 4; col++) {
    const b0 = b[col * 4], b1 = b[col * 4 + 1], b2 = b[col * 4 + 2], b3 = b[col * 4 + 3];
    out[col * 4 + 0] = a[0] * b0 + a[4] * b1 + a[8]  * b2 + a[12] * b3;
    out[col * 4 + 1] = a[1] * b0 + a[5] * b1 + a[9]  * b2 + a[13] * b3;
    out[col * 4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
    out[col * 4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
  }
  return out;
}

// PRNG determinístico Mulberry32 — garante vídeo 100% reproduzível frame a frame
function createRng(seed = 18570418) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function createSphereGeometry(latSegs = 28, lonSegs = 40) {
  const positions = [];
  const normals = [];
  const indices = [];

  for (let lat = 0; lat <= latSegs; lat++) {
    const v = lat / latSegs;
    const phi = v * Math.PI;
    const sinP = Math.sin(phi);
    const cosP = Math.cos(phi);
    for (let lon = 0; lon <= lonSegs; lon++) {
      const u = lon / lonSegs;
      const theta = u * Math.PI * 2;
      const x = sinP * Math.cos(theta);
      const y = cosP;
      const z = sinP * Math.sin(theta);
      positions.push(x, y, z);
      normals.push(x, y, z);
    }
  }

  for (let lat = 0; lat < latSegs; lat++) {
    for (let lon = 0; lon < lonSegs; lon++) {
      const a = lat * (lonSegs + 1) + lon;
      const b = a + lonSegs + 1;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }

  return {
    positions: new Float32Array(positions),
    normals: new Float32Array(normals),
    indices: new Uint16Array(indices),
  };
}

// ---------------------------------------------------------------------------
// Shaders GLSL ES 3.00 (#version 300 es)
// ---------------------------------------------------------------------------

const FULLSCREEN_VS = `#version 300 es
precision highp float;
out vec2 vUv;
void main() {
  vec2 pos[3] = vec2[3](
    vec2(-1.0, -1.0),
    vec2( 3.0, -1.0),
    vec2(-1.0,  3.0)
  );
  vec2 p = pos[gl_VertexID];
  vUv = p * 0.5 + 0.5;
  gl_Position = vec4(p, 0.0, 1.0);
}
`;

// Fundo nebular volumétrico 3D FBM + Domain Warping + Onda Harmônica Ato VII
const NEBULA_FS = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform vec2 uResolution;
uniform float uTime;
uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform vec3 uCamForward;
uniform float uTanHalfFov;
uniform float uAct1;
uniform float uAct2;
uniform float uAct3;
uniform float uAct4;
uniform float uAct5;
uniform float uAct6;
uniform float uAct7;
uniform float uNebulaIntensity;
uniform float uWelcomeClimax;
uniform float uHarmonicWave;
uniform float uCosmicZoom;

float hash31(vec3 p) {
  p = fract(p * 0.1031);
  p += dot(p, p.yzx + 33.33);
  return fract((p.x + p.y) * p.z);
}

float noise3(vec3 p) {
  vec3 i = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);

  float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
  float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
  float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
  float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
  float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
  float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
  float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
  float n111 = hash31(i + vec3(1.0, 1.0, 1.0));

  float nx00 = mix(n000, n100, f.x);
  float nx10 = mix(n010, n110, f.x);
  float nx01 = mix(n001, n101, f.x);
  float nx11 = mix(n011, n111, f.x);
  return mix(mix(nx00, nx10, f.y), mix(nx01, nx11, f.y), f.z);
}

// 4 oitavas equilibradas para ótima qualidade cinematográfica e velocidade em SwiftShader
float fbm(vec3 p) {
  float value = 0.0;
  float amp = 0.52;
  mat3 rot = mat3(
     0.80,  0.60,  0.00,
    -0.60,  0.80,  0.00,
     0.00,  0.00,  1.00
  );
  for (int i = 0; i < 4; i++) {
    value += amp * noise3(p);
    p = rot * p * 2.04 + vec3(1.7, 9.2, 4.3);
    amp *= 0.50;
  }
  return value;
}

void main() {
  vec2 ndc = vUv * 2.0 - 1.0;
  float aspect = uResolution.x / max(1.0, uResolution.y);
  vec3 dir = normalize(
    uCamForward +
    uCamRight * (ndc.x * aspect * uTanHalfFov) +
    uCamUp * (ndc.y * uTanHalfFov)
  );

  // Paleta sideral profunda em espaço linear (#050811 -> #0B1222 após ACES/sRGB)
  vec3 deepBg = vec3(0.0012, 0.0022, 0.0068);
  vec3 slateBg = vec3(0.0045, 0.0095, 0.0255);
  float band = exp(-pow(dir.y * 2.4 + dir.x * 0.42, 2.0));
  vec3 col = mix(deepBg, slateBg, band * 0.78 + 0.12 * (0.5 + 0.5 * dir.y));

  // Domain warping suave — expansão contínua sem explosão singular t=0
  vec3 flow = vec3(uTime * 0.012, -uTime * 0.006, uTime * 0.009);
  vec3 p = dir * (2.6 + 0.35 * uAct1 - 0.55 * uCosmicZoom) + flow;
  vec3 warp = vec3(
    fbm(p + vec3(0.0, 2.1, 1.3)),
    fbm(p + vec3(3.7, 0.0, 5.2)),
    fbm(p + vec3(1.9, 4.4, 0.0))
  );
  float n1 = fbm(p + warp * 1.55);
  float n2 = fbm(p * 2.15 - warp * 0.95 + vec3(uTime * 0.01));

  // Cavidades escuras ricas estilo astrofotografia profunda (JWST)
  float gasMask = smoothstep(0.42, 0.88, n1) * (0.35 + 0.65 * band);
  float ridgeMask = smoothstep(0.52, 0.88, n2) * smoothstep(0.44, 0.80, n1);
  float darkLane = smoothstep(0.32, 0.56, n1) * (1.0 - smoothstep(0.56, 0.78, n2));

  vec3 indigoNeb = vec3(0.014, 0.042, 0.118);
  vec3 celesteNeb = vec3(0.055, 0.145, 0.285);
  vec3 amberNeb = vec3(0.34, 0.165, 0.032);
  vec3 goldNeb = vec3(0.68, 0.42, 0.11);

  // Ato I: berçários estelares profundos (índigo/celeste + filamentos ouro-âmbar)
  vec3 nurColor = mix(indigoNeb, celesteNeb, smoothstep(0.45, 0.86, n2)) * gasMask * 0.95;
  nurColor += mix(amberNeb, goldNeb, smoothstep(0.58, 0.92, n1)) * ridgeMask * (1.05 * uAct1 + 0.35 * uAct2 + 0.22 * uAct3);
  nurColor *= (1.0 - 0.38 * darkLane);
  float coreGlow = pow(max(0.0, ridgeMask * n1), 3.6) * (0.95 * uAct1 + 0.22 * uAct2);
  nurColor += vec3(0.95, 0.74, 0.36) * coreGlow;

  col += nurColor * (0.45 + 0.65 * uNebulaIntensity) * (1.0 - 0.55 * uCosmicZoom);

  // Ato III: brilho âmbar-dourado contido vindo da direção de Capela (sem estourar!)
  vec3 capelaDir = normalize(vec3(-0.56, 0.19, -0.80));
  float capAlign = max(0.0, dot(dir, capelaDir));
  float capHaze = pow(capAlign, 9.0) * 0.12 + pow(capAlign, 36.0) * 0.26;
  col += vec3(0.76, 0.42, 0.10) * capHaze * uAct3;

  // Ato IV: sutil halo índigo-celeste na abóbada superior (caravanas missionárias)
  float upperGlow = smoothstep(0.0, 0.88, dir.y) * smoothstep(0.42, 0.84, n1);
  col += vec3(0.04, 0.10, 0.22) * upperGlow * uAct4 * 0.75;

  // Ato V: santuário dourado-escuro sereno envolvendo o orbe
  float sGlow = exp(-pow(length(ndc) * 1.45, 2.0));
  col += vec3(0.095, 0.058, 0.014) * sGlow * uAct5 * 0.85;

  // Micro-estrelas procedurais finas no fundo infinito
  vec3 cell = dir * 165.0;
  vec3 ci = floor(cell);
  float rnd = hash31(ci);
  if (rnd > 0.990) {
    vec3 f = fract(cell) - 0.5;
    float d = length(f);
    float tw = 0.72 + 0.28 * sin(uTime * 1.9 + rnd * 213.0);
    float star = smoothstep(0.24, 0.02, d) * tw * (0.35 + 0.65 * fract(rnd * 97.3));
    vec3 sCol = mix(vec3(0.56, 0.76, 1.0), vec3(1.0, 0.80, 0.44), fract(rnd * 53.7));
    col += sCol * star * 1.25;
  }

  // Ato VII: Onda Harmônica Onipresente — cáusticas orgânicas sutis dourado-índigo (sem faixas geométricas)
  if (uHarmonicWave > 0.001) {
    float c1 = fbm(dir * 2.8 + vec3(uTime * 0.035, -uTime * 0.02, 0.0) + warp * 0.85);
    float c2 = fbm(dir * 4.4 - vec3(0.0, uTime * 0.03, uTime * 0.025) - warp * 0.65);
    float shimmer = sin(c1 * 12.0 - uTime * 0.48) * 0.5 + 0.5;
    float harmonic = pow(max(0.0, c1 * c2 * 2.2), 2.4) * (0.42 + 0.58 * shimmer);
    float veil = smoothstep(0.40, 0.90, c1) * (0.35 + 0.65 * band);
    vec3 waveIndigo = vec3(0.025, 0.068, 0.165);
    vec3 waveGold = vec3(0.32, 0.20, 0.048);
    vec3 wavePearl = vec3(0.58, 0.48, 0.28);
    col += (waveIndigo * veil * 0.65 + waveGold * harmonic * 0.52 + wavePearl * pow(max(0.0, harmonic), 3.0) * 0.25) * uHarmonicWave;
  }

  fragColor = vec4(col, 1.0);
}
`;

// Shader de esfera planetária / estrela com relevo procedural, nuvens e Fresnel evolutivo
const PLANET_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPosition;
layout(location = 1) in vec3 aNormal;

uniform mat4 uViewProj;
uniform vec3 uCenter;
uniform float uRadius;
uniform float uRotY;

out vec3 vNormal;
out vec3 vWorldPos;
out vec3 vLocalDir;

void main() {
  float c = cos(uRotY);
  float s = sin(uRotY);
  vec3 rn = vec3(
    aNormal.x * c + aNormal.z * s,
    aNormal.y,
    -aNormal.x * s + aNormal.z * c
  );
  vec3 wp = uCenter + aPosition * uRadius;
  vNormal = normalize(aNormal);
  vLocalDir = normalize(rn);
  vWorldPos = wp;
  gl_Position = uViewProj * vec4(wp, 1.0);
}
`;

const PLANET_FS = `#version 300 es
precision highp float;
in vec3 vNormal;
in vec3 vWorldPos;
in vec3 vLocalDir;
out vec4 fragColor;

uniform vec3 uCamPos;
uniform vec3 uLightDir;
uniform float uTime;
uniform float uMaturity;     // 0=molten/primitivo, 0.4=expiação oceânica, 0.72=regeneração, 1.0=celeste
uniform float uMode;         // 0=planeta evolutivo, 1=estrela binária dourada, 2=orbe missionário/puro
uniform float uPlanetType;   // 0=Terra evolutiva, 1=desértico/ferruginoso, 2=glacial/cristalino, 3=gasoso bandado, 4=jade/aurora (Capela)
uniform float uSeedOffset;   // deslocamento procedural para que cada mundo tenha relevo único
uniform float uOpacity;
uniform vec3 uTint;

float hash31(vec3 p) {
  p = fract(p * 0.1031);
  p += dot(p, p.yzx + 33.33);
  return fract((p.x + p.y) * p.z);
}

float noise3(vec3 p) {
  vec3 i = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(mix(hash31(i), hash31(i + vec3(1,0,0)), f.x),
        mix(hash31(i + vec3(0,1,0)), hash31(i + vec3(1,1,0)), f.x), f.y),
    mix(mix(hash31(i + vec3(0,0,1)), hash31(i + vec3(1,0,1)), f.x),
        mix(hash31(i + vec3(0,1,1)), hash31(i + vec3(1,1,1)), f.x), f.y),
    f.z
  );
}

float fbm(vec3 p) {
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 4; i++) {
    v += a * noise3(p);
    p *= 2.08;
    a *= 0.5;
  }
  return v;
}

void main() {
  vec3 N = normalize(vNormal);
  vec3 V = normalize(uCamPos - vWorldPos);
  vec3 L = normalize(uLightDir);
  float ndl = dot(N, L);
  float fresnel = pow(max(0.0, 1.0 - max(0.0, dot(N, V))), 3.1);

  if (uMode > 0.5 && uMode < 1.5) {
    // Estrela binária gigante dourada (Capela Aa / Ab)
    float gran = fbm(vLocalDir * 5.2 + vec3(uTime * 0.12, -uTime * 0.07, 0.0));
    float limb = clamp(dot(N, V), 0.0, 1.0);
    vec3 core = mix(vec3(1.15, 0.62, 0.16), vec3(1.95, 1.55, 0.85), gran * 0.65 + limb * 0.55);
    core += vec3(1.3, 0.9, 0.35) * fresnel * 0.95;
    fragColor = vec4(core * uOpacity, uOpacity);
    return;
  }

  if (uMode >= 1.5) {
    // Mundo luminoso / núcleo crístico ou mundo de transição
    float swirl = fbm(vLocalDir * 3.8 + vec3(uTime * 0.08, 0.0, -uTime * 0.06));
    float diff = smoothstep(-0.35, 0.9, ndl);
    vec3 base = uTint * (0.35 + 0.85 * diff) * (0.75 + 0.5 * swirl);
    base += mix(uTint, vec3(1.0), 0.55) * fresnel * 1.1;
    fragColor = vec4(base * uOpacity, uOpacity);
    return;
  }

  // Semente única por mundo para evitar relevos idênticos entre planetas
  vec3 seed = vec3(uSeedOffset * 17.3, uSeedOffset * 9.7, uSeedOffset * 23.1);
  vec3 sp = vLocalDir * 2.85 + vec3(1.2, 0.4, 2.7) + seed;
  float h = fbm(sp);
  float detail = fbm(sp * 2.6 + vec3(4.1, -2.3, 1.7));
  float clouds = fbm(vLocalDir * 4.2 + seed * 0.4 + vec3(uTime * 0.035, 0.0, -uTime * 0.02));
  float cloudMask = smoothstep(0.49, 0.82, clouds);
  float diff = smoothstep(-0.28, 0.95, ndl);
  vec3 H = normalize(L + V);

  // Arquétipo 1: Mundo desértico / ocre-ferruginoso (cânions e dunas)
  if (uPlanetType > 0.5 && uPlanetType < 1.5) {
    float canyon = smoothstep(0.44, 0.56, detail);
    vec3 rustDark = vec3(0.24, 0.09, 0.05);
    vec3 ochreMid = vec3(0.58, 0.27, 0.13);
    vec3 sandHi = vec3(0.76, 0.52, 0.31);
    vec3 surf = mix(rustDark, ochreMid, smoothstep(0.22, 0.58, h));
    surf = mix(surf, sandHi, smoothstep(0.56, 0.88, h) * canyon);
    vec3 col = surf * (0.14 + 1.08 * diff) * mix(vec3(1.0), uTint, 0.30);
    // Véu tênue de poeira âmbar
    col = mix(col, vec3(0.84, 0.62, 0.40) * (0.20 + 0.82 * diff), smoothstep(0.60, 0.90, clouds) * 0.24);
    col += vec3(0.86, 0.46, 0.22) * fresnel * (0.48 + 0.42 * max(0.0, ndl + 0.35));
    fragColor = vec4(col * uOpacity, uOpacity);
    return;
  }

  // Arquétipo 2: Mundo glacial / cristalino (planícies de gelo e fendas azul-índigo)
  if (uPlanetType >= 1.5 && uPlanetType < 2.5) {
    float crack = 1.0 - smoothstep(0.02, 0.11, abs(detail - 0.5));
    vec3 deepIce = vec3(0.08, 0.22, 0.42);
    vec3 paleIce = vec3(0.58, 0.78, 0.92);
    vec3 frost = vec3(0.86, 0.94, 0.99);
    vec3 surf = mix(paleIce, frost, smoothstep(0.35, 0.78, h));
    surf = mix(surf, deepIce, crack * 0.78 + (1.0 - smoothstep(0.18, 0.44, h)) * 0.45);
    float spec = pow(max(0.0, dot(N, H)), 46.0) * (0.45 + 0.45 * crack) * 0.65;
    vec3 col = surf * (0.16 + 1.02 * diff) * mix(vec3(1.0), uTint, 0.22) + vec3(0.84, 0.95, 1.0) * spec;
    col += vec3(0.46, 0.80, 1.0) * fresnel * (0.62 + 0.40 * max(0.0, ndl + 0.35));
    fragColor = vec4(col * uOpacity, uOpacity);
    return;
  }

  // Arquétipo 3: Gigante gasoso / bandas de âmbar, terracota e ardósia
  if (uPlanetType >= 2.5 && uPlanetType < 3.5) {
    float turb = fbm(vLocalDir * 3.4 + seed + vec3(uTime * 0.04, 0.0, 0.0));
    float lat = vLocalDir.y * 10.5 + turb * 2.35;
    float b1 = 0.5 + 0.5 * sin(lat);
    float b2 = 0.5 + 0.5 * sin(lat * 2.1 + 1.4 + detail * 1.8);
    vec3 cream = vec3(0.82, 0.72, 0.56);
    vec3 ochre = vec3(0.64, 0.38, 0.20);
    vec3 slate = vec3(0.30, 0.30, 0.44);
    vec3 surf = mix(slate, ochre, smoothstep(0.20, 0.80, b1));
    surf = mix(surf, cream, smoothstep(0.48, 0.92, b2) * 0.72);
    // Oval tempestuoso suave
    float stormDist = length((vLocalDir - normalize(vec3(0.42, -0.22, 0.88))) * vec2(1.0, 2.2).xyy);
    float storm = exp(-stormDist * stormDist * 28.0);
    surf = mix(surf, vec3(0.76, 0.34, 0.18), storm * 0.65);
    vec3 col = surf * (0.16 + 1.05 * diff) * mix(vec3(1.0), uTint, 0.18);
    col += vec3(0.86, 0.66, 0.44) * fresnel * (0.50 + 0.38 * max(0.0, ndl + 0.35));
    fragColor = vec4(col * uOpacity, uOpacity);
    return;
  }

  // Arquétipo 4: Orbe jade-aurora em regeneração (Capela)
  if (uPlanetType >= 3.5) {
    float arch = smoothstep(0.54, 0.66, h);
    vec3 jadeSea = mix(vec3(0.04, 0.24, 0.30), vec3(0.10, 0.48, 0.46), smoothstep(0.20, 0.56, h));
    vec3 crystalLand = mix(vec3(0.42, 0.78, 0.72), vec3(0.78, 0.92, 0.84), smoothstep(0.62, 0.90, detail));
    vec3 surf = mix(jadeSea, crystalLand, arch);
    float auroraBand = exp(-pow(abs(vLocalDir.y) - 0.68, 2.0) * 42.0) * (0.55 + 0.45 * sin(vLocalDir.x * 9.0 + uTime * 0.9));
    float spec = pow(max(0.0, dot(N, H)), 42.0) * (1.0 - arch) * 0.52;
    vec3 col = surf * (0.18 + 1.02 * diff) + vec3(0.76, 0.98, 0.94) * spec;
    col = mix(col, vec3(0.86, 0.97, 0.96) * (0.22 + 0.86 * diff), cloudMask * 0.34);
    col += vec3(0.42, 0.94, 0.80) * (auroraBand * 0.36 + fresnel * 0.72);
    fragColor = vec4(col * uOpacity, uOpacity);
    return;
  }

  // Arquétipo 0: Globo planetário evolutivo (Terra: primitivo → expiação → regeneração → celeste)
  // 1) Estágio primitivo incandescente
  float lavaCrack = smoothstep(0.46, 0.53, h) * (1.0 - smoothstep(0.53, 0.62, h));
  vec3 primBase = mix(vec3(0.08, 0.06, 0.07), vec3(0.24, 0.14, 0.11), h);
  vec3 primGlow = vec3(1.35, 0.56, 0.14) * (lavaCrack * 1.2 + smoothstep(0.66, 0.90, h) * 0.45);

  // 2) Estágio expiação oceânico (Terra jovem)
  float isLand = smoothstep(0.50, 0.56, h);
  vec3 ocean = mix(vec3(0.03, 0.11, 0.28), vec3(0.09, 0.27, 0.52), smoothstep(0.18, 0.52, h));
  vec3 land = mix(vec3(0.16, 0.21, 0.17), vec3(0.36, 0.31, 0.23), smoothstep(0.56, 0.84, h));
  vec3 expCol = mix(ocean, land, isLand);

  // 3) Estágio regeneração (turquesa cristalino)
  vec3 regCol = mix(vec3(0.06, 0.34, 0.48), vec3(0.36, 0.72, 0.68), isLand * 0.7 + smoothstep(0.3, 0.8, h) * 0.3);

  // 4) Estágio ditoso / celeste (pérola-ouro)
  vec3 celCol = mix(vec3(0.62, 0.78, 0.96), vec3(0.96, 0.88, 0.68), smoothstep(0.3, 0.8, h));

  vec3 surf = primBase;
  surf = mix(surf, expCol, smoothstep(0.04, 0.38, uMaturity));
  surf = mix(surf, regCol, smoothstep(0.45, 0.74, uMaturity));
  surf = mix(surf, celCol, smoothstep(0.76, 1.0, uMaturity));

  float spec = pow(max(0.0, dot(N, H)), 38.0) * (1.0 - isLand) * smoothstep(0.15, 0.45, uMaturity) * 0.55;

  // Iluminação noturna suave (luz ambiente cósmica + fissuras vulcânicas jovens)
  vec3 col = surf * (0.14 + 1.08 * diff) + vec3(0.76, 0.90, 1.0) * spec;
  col += primGlow * (1.0 - smoothstep(0.08, 0.46, uMaturity));

  // Nuvens com iluminação própria
  vec3 cloudTint = mix(vec3(0.85, 0.88, 0.94), vec3(1.0, 0.96, 0.86), smoothstep(0.6, 1.0, uMaturity));
  col = mix(col, cloudTint * (0.18 + 0.95 * diff), cloudMask * smoothstep(0.14, 0.42, uMaturity) * 0.52);

  // Atmosfera Fresnel evolutiva
  vec3 atmoColor = mix(vec3(0.92, 0.52, 0.22), vec3(0.34, 0.64, 1.0), smoothstep(0.08, 0.42, uMaturity));
  atmoColor = mix(atmoColor, vec3(0.48, 0.92, 0.88), smoothstep(0.45, 0.75, uMaturity));
  atmoColor = mix(atmoColor, vec3(1.0, 0.90, 0.62), smoothstep(0.76, 1.0, uMaturity));
  col += atmoColor * fresnel * (0.55 + 0.45 * max(0.0, ndl + 0.35));

  fragColor = vec4(col * uOpacity, uOpacity);
}
`;

// Shader de disco protoplanetário / anéis planetários / manto toroidal
const DISK_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aPos;
uniform mat4 uViewProj;
uniform vec3 uCenter;
uniform float uRadius;
uniform vec2 uTilt; // (pitch, roll)
out vec2 vUv;

void main() {
  vUv = aPos;
  vec3 p = vec3(aPos.x * uRadius, 0.0, aPos.y * uRadius);
  float cx = cos(uTilt.x), sx = sin(uTilt.x);
  float cz = cos(uTilt.y), sz = sin(uTilt.y);
  p = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
  p = vec3(p.x * cz - p.y * sz, p.x * sz + p.y * cz, p.z);
  gl_Position = uViewProj * vec4(uCenter + p, 1.0);
}
`;

const DISK_FS = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform float uTime;
uniform float uOpacity;
uniform float uStyle; // 0=protoplanetário, 1=halo toroidal crístico, 2=onda dupla missionária
uniform vec3 uColorA;
uniform vec3 uColorB;

void main() {
  float r = length(vUv);
  if (r > 1.0) discard;
  float ang = atan(vUv.y, vUv.x);

  if (uStyle < 0.5) {
    // Disco protoplanetário em rotação espiral suave (ouro-âmbar e poeira azulada)
    float band = smoothstep(0.24, 0.36, r) * (1.0 - smoothstep(0.74, 1.0, r));
    float spiral = 0.5 + 0.5 * sin(ang * 5.0 - r * 18.0 - uTime * 1.15);
    float dust = 0.5 + 0.5 * sin(r * 38.0 + ang * 2.0 + uTime * 0.4);
    float alpha = band * (0.16 + 0.28 * spiral + 0.20 * dust) * uOpacity;
    vec3 col = mix(uColorA, uColorB, smoothstep(0.26, 0.78, r) * 0.7 + spiral * 0.3);
    fragColor = vec4(col * alpha * 0.88, alpha);
    return;
  }

  if (uStyle < 1.5) {
    // Halo toroidal diamante-ouro do Cristo Planetário (elegante e translúcido)
    float ring = exp(-pow((r - 0.62) * 14.0, 2.0));
    float inner = exp(-pow((r - 0.42) * 12.0, 2.0)) * 0.48;
    float pulse = 0.84 + 0.16 * sin(ang * 6.0 - uTime * 1.6);
    float alpha = (ring * 0.72 + inner * 0.36) * pulse * uOpacity;
    vec3 col = mix(uColorB, uColorA, ring);
    fragColor = vec4(col * alpha * 1.15, alpha);
    return;
  }

  if (uStyle > 2.5) {
    // Anéis planetários translúcidos de poeira e gelo (estilo Saturno)
    float ringBand = smoothstep(0.52, 0.58, r) * (1.0 - smoothstep(0.90, 0.98, r));
    float gap = 1.0 - smoothstep(0.015, 0.045, abs(r - 0.76)) * 0.62;
    float striations = 0.55 + 0.45 * sin(r * 68.0);
    float alpha = ringBand * gap * (0.28 + 0.38 * striations) * uOpacity;
    vec3 col = mix(uColorA, uColorB, smoothstep(0.54, 0.92, r) * 0.7 + striations * 0.3);
    fragColor = vec4(col * alpha * 0.92, alpha);
    return;
  }

  // Anéis duplos expansivos (azul = intelecto, dourado = moral)
  float phaseA = fract(uTime * 0.42);
  float phaseB = fract(uTime * 0.42 + 0.5);
  float waveA = exp(-pow((r - phaseA * 0.92) * 20.0, 2.0)) * (1.0 - phaseA);
  float waveB = exp(-pow((r - phaseB * 0.92) * 20.0, 2.0)) * (1.0 - phaseB);
  vec3 col = uColorA * waveA + uColorB * waveB;
  float alpha = clamp(waveA + waveB, 0.0, 1.0) * uOpacity;
  fragColor = vec4(col * uOpacity * 1.35, alpha);
}
`;

// Billboard Sprite Shader (difração estelar de 8 pontas para Faróis Crísticos e Arcanjos)
const STARBURST_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aQuad;
uniform mat4 uViewProj;
uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform vec3 uCenter;
uniform float uSize;
out vec2 vUv;

void main() {
  vUv = aQuad;
  vec3 wp = uCenter + (uCamRight * aQuad.x + uCamUp * aQuad.y) * uSize;
  gl_Position = uViewProj * vec4(wp, 1.0);
}
`;

const STARBURST_FS = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform vec3 uColorCore;
uniform vec3 uColorHalo;
uniform float uIntensity;
uniform float uSpikes; // 0 = halo macio, 1 = difração estelar de 8 pontas
uniform float uTime;

void main() {
  float r = length(vUv);
  if (r > 1.0) discard;
  float core = exp(-r * r * 72.0) * 1.75;
  float halo = exp(-r * 6.8) * 0.52;
  float outer = exp(-r * 3.0) * 0.14 * (1.0 - r);

  float spikes = 0.0;
  if (uSpikes > 0.01) {
    float ang = atan(vUv.y, vUv.x) + uTime * 0.03;
    float ray4 = pow(abs(cos(ang * 2.0)), 48.0);
    float rayDiag = pow(abs(cos((ang + 0.785398) * 2.0)), 64.0) * 0.55;
    spikes = (ray4 + rayDiag) * exp(-r * 3.8) * (1.0 - smoothstep(0.75, 1.0, r)) * uSpikes * 1.25;
  }

  vec3 col = uColorCore * (core + spikes * 0.55) + uColorHalo * (halo + outer + spikes * 0.75);
  col *= uIntensity;
  fragColor = vec4(col, clamp((core + halo + spikes) * uIntensity * 0.85, 0.0, 1.0));
}
`;

// Shader GPU principal de partículas (Escala Espírita + Atos I–VII)
const PARTICLES_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPosition;
layout(location = 1) in float aElevation; // 0..1 Escala Espírita
layout(location = 2) in float aGroup;     // 0=fundo, 1=disco/centelhas, 2=capela, 3=missao, 4=rebanho, 5=cosmo
layout(location = 3) in float aSeed;
layout(location = 4) in float aParam;

uniform mat4 uViewProj;
uniform float uTime;
uniform float uPixelRatio;
uniform float uAct1;
uniform float uAct2;
uniform float uAct3;
uniform float uAct4;
uniform float uAct5;
uniform float uAct6;
uniform float uAct7;
uniform float uProtoDisk;
uniform float uNewSparks;
uniform float uWelcomeClimax;
uniform float uCosmicZoom;
uniform float uHarmonicWave;

out vec3 vColor;
out float vAlpha;
out float vCoreBright; // brilho intelectual interno preservado (T9/T10)

vec3 catmullPos(float u) {
  // Trajetória de Capela (-9.5, 3.2, -13.2) -> acolhimento na Terra (0, 0.25, 0)
  vec3 p0 = vec3(-12.5, 4.5, -16.0);
  vec3 p1 = vec3(-9.2, 3.2, -12.8);
  vec3 p2 = vec3(-4.2, 2.1, -5.8);
  vec3 p3 = vec3(-1.1, 0.9, -1.2);
  vec3 p4 = vec3(0.0, 0.22, 0.0);
  if (u < 0.5) {
    float t = u * 2.0;
    return mix(mix(p1, p2, t), mix(p2, p3, t), t);
  }
  float t = (u - 0.5) * 2.0;
  return mix(mix(p2, p3, t), mix(p3, p4, t), t);
}

vec3 rotY(vec3 p, float ang) {
  float c = cos(ang), s = sin(ang);
  return vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c);
}

void main() {
  vec3 pos = aPosition;
  float alpha = 0.0;
  float size = 2.0;
  vec3 col = vec3(1.0);
  vCoreBright = 0.35;

  float g = floor(aGroup + 0.5);
  float twinkle = 0.72 + 0.28 * sin(uTime * (1.2 + aSeed * 1.9) + aSeed * 43.0);

  if (g < 0.5) {
    // Grupo 0: Estrelas de fundo & berçários estelares do Ato I
    float expand = 1.0 + uTime * 0.0014;
    pos = aPosition * expand;
    pos = rotY(pos, uTime * 0.006 * (0.4 + 0.6 * aSeed));
    alpha = (0.35 + 0.65 * aElevation) * twinkle * (0.65 + 0.45 * uAct1);
    col = mix(vec3(0.45, 0.66, 0.96), vec3(1.0, 0.84, 0.52), aSeed);
    size = mix(1.8, 5.2, aElevation * aElevation);
    vCoreBright = 0.6;
  } else if (g < 1.5) {
    // Grupo 1: Disco protoplanetário + novas centelhas espirituais (Ato II)
    if (aParam < 0.65) {
      float r = length(aPosition.xz);
      float ang = atan(aPosition.z, aPosition.x) + uTime * (0.9 / max(0.7, r));
      pos = vec3(cos(ang) * r, aPosition.y * (1.0 - 0.55 * uProtoDisk), sin(ang) * r);
      alpha = uProtoDisk * (0.32 + 0.52 * aElevation) * twinkle;
      col = mix(vec3(0.84, 0.52, 0.20), vec3(0.98, 0.82, 0.54), aElevation);
      size = mix(1.8, 4.4, aSeed);
    } else {
      // Fluxo incessante de novas centelhas espirituais (LE-q0080-2)
      float life = fract(aSeed + uTime * 0.085);
      float ang = aParam * 18.0 + uTime * 0.3 + life * 2.2;
      float rad = mix(5.8, 1.35, smoothstep(0.0, 0.95, life));
      float elev = mix(4.2 * (aSeed - 0.35), 0.35 * sin(ang * 2.0), life);
      pos = vec3(cos(ang) * rad, elev, sin(ang) * rad);
      alpha = uNewSparks * sin(life * 3.14159) * 0.92 * twinkle;
      col = mix(vec3(0.74, 0.88, 1.0), vec3(1.0, 0.94, 0.76), aElevation);
      size = mix(2.2, 5.8, aElevation) * (0.7 + 0.5 * life);
      vCoreBright = 0.85;
    }
  } else if (g < 2.5) {
    // Grupo 2: Corrente migratória de Capela para a Terra (Ato III)
    float u = fract(aSeed + uTime * (0.075 + 0.025 * aParam));
    vec3 spine = catmullPos(u);
    float spread = (1.0 - smoothstep(0.72, 1.0, u)) * 1.15 + 0.22;
    float swirlAng = aParam * 12.566 + u * 8.0 + uTime * 0.9;
    vec3 offset = vec3(cos(swirlAng), sin(swirlAng * 1.3), sin(swirlAng)) * spread * (0.28 + 0.72 * aElevation);
    // Ao chegar na Terra, abraçam o halo toroidal do Cristo
    float hug = smoothstep(0.76, 1.0, u);
    vec3 ringPos = vec3(cos(swirlAng) * (1.42 + 0.45 * uWelcomeClimax), sin(swirlAng * 2.0) * 0.22, sin(swirlAng) * (1.42 + 0.45 * uWelcomeClimax));
    pos = mix(spine + offset, ringPos, hug);

    // Espíritos exilados de Capela: menos luminosos, tom marrom-avermelhado / terracota
    // (contraste claro com a luz branca-dourada do Cristo que os acolhe em redenção)
    vec3 exileCol = mix(vec3(0.32, 0.12, 0.06), vec3(0.56, 0.22, 0.10), aElevation);
    vec3 embracedCol = mix(vec3(0.76, 0.46, 0.20), vec3(0.94, 0.74, 0.42), 0.42);
    float embrace = hug * (0.45 + 0.55 * uWelcomeClimax);
    col = mix(exileCol, embracedCol, embrace);
    alpha = uAct3 * (0.34 + 0.38 * sin(u * 3.14159)) * (0.72 + 0.28 * twinkle);
    size = mix(1.9, 4.1, aElevation) * (1.0 + 0.24 * hug * uWelcomeClimax);
    vCoreBright = mix(0.10, 0.52, embrace);
  } else if (g < 3.5) {
    // Grupo 3: Caravanas missionárias parabólicas limpas (Ato IV)
    float bridge = floor(aParam * 3.0);
    vec3 targets[3] = vec3[3](
      vec3(-4.2, -1.35, 1.2),
      vec3( 4.1, -1.15, -1.5),
      vec3( 0.4, -1.75, 4.3)
    );
    vec3 dst = targets[int(clamp(bridge, 0.0, 2.0))];
    vec3 src = vec3(0.0, 1.55, 0.0);
    float u = fract(aSeed + uTime * 0.11);
    vec3 ctrl = (src + dst) * 0.5 + vec3(0.0, 3.1, 0.0);
    float om = 1.0 - u;
    vec3 base = om * om * src + 2.0 * om * u * ctrl + u * u * dst;
    vec3 tangent = normalize(2.0 * om * (ctrl - src) + 2.0 * u * (dst - ctrl) + vec3(0.0001));
    vec3 side = normalize(cross(tangent, vec3(0.0, 1.0, 0.0)) + vec3(0.0001, 0.0, 0.0002));
    float spread = (aParam * 3.0 - bridge - 0.5) * 0.24 * sin(u * 3.14159);
    pos = base + side * spread + vec3(0.0, (aSeed - 0.5) * 0.12 * sin(u * 3.14159), 0.0);

    col = mix(vec3(0.54, 0.78, 1.0), vec3(1.0, 0.96, 0.84), aElevation);
    alpha = uAct4 * sin(u * 3.14159) * 0.94 * twinkle;
    size = mix(2.0, 5.2, aElevation);
    vCoreBright = 0.95;
  } else if (g < 4.5) {
    // Grupo 4: Rebanho espiritual ao redor da Terra (Ato V)
    float angSpeed = (0.08 + 0.14 * (1.0 - aElevation)) * (aParam > 0.5 ? 1.0 : -1.0);
    pos = rotY(aPosition, uTime * angSpeed);
    pos.y += sin(uTime * 0.65 + aSeed * 15.0) * 0.12;
    vec3 lowCol = vec3(0.76, 0.46, 0.22);
    vec3 midCol = vec3(0.62, 0.80, 0.98);
    vec3 hiCol  = vec3(1.0, 0.92, 0.68);
    col = aElevation < 0.5 ? mix(lowCol, midCol, aElevation * 2.0) : mix(midCol, hiCol, (aElevation - 0.5) * 2.0);
    float fadeOut = 1.0 - smoothstep(205.0, 222.0, uTime);
    alpha = (uAct5 * 0.96 + uAct3 * 0.22 + uAct2 * 0.15) * fadeOut * (0.45 + 0.55 * aElevation) * twinkle;
    size = mix(1.9, 5.6, aElevation);
    vCoreBright = 0.75;
  } else {
    // Grupo 5: Galáxias espirais, Aglomerado de Virgem, Laniakea e Teia Cósmica (Atos VI & VII)
    float subSpin = aParam < 0.55 ? 0.045 : 0.012;
    pos = rotY(aPosition, uTime * subSpin);
    float show = clamp(uAct6 * 1.15 + uAct7 * 1.05 + smoothstep(196.0, 210.0, uTime) * 0.25, 0.0, 1.0);

    // Pulso harmônico onipresente sincronizado no Ato VII
    float harmPulse = 1.0 + uHarmonicWave * 0.45 * sin(length(pos) * 0.28 - uTime * 1.15);

    if (aParam < 0.42) {
      // Via Láctea & Andrômeda (núcleo dourado rico -> braços espirais azul-celestes)
      col = mix(vec3(0.32, 0.62, 1.0), vec3(1.0, 0.76, 0.34), aElevation);
      size = mix(2.8, 7.6, aElevation) * (0.95 + 0.35 * uCosmicZoom);
    } else if (aParam < 0.72) {
      // Laniakea: bacias convergentes de galáxias
      col = mix(vec3(0.42, 0.66, 0.98), vec3(0.98, 0.74, 0.34), aElevation * 0.88);
      size = mix(2.8, 7.4, aElevation);
    } else {
      // Teia Cósmica vasta
      col = mix(vec3(0.30, 0.54, 0.94), vec3(1.0, 0.86, 0.52), aElevation);
      size = mix(2.6, 8.2, aElevation * aElevation);
    }

    col *= harmPulse * 1.28;
    alpha = show * (0.48 + 0.52 * aElevation) * twinkle;
    vCoreBright = 0.72 + 0.28 * uHarmonicWave;
  }

  vec4 clip = uViewProj * vec4(pos, 1.0);
  gl_Position = clip;
  float dist = max(1.2, clip.w);
  gl_PointSize = clamp(size * uPixelRatio * (22.0 / dist), 1.4, 28.0);
  vColor = col;
  vAlpha = clamp(alpha, 0.0, 1.0);
}
`;

const PARTICLES_FS = `#version 300 es
precision highp float;
in vec3 vColor;
in float vAlpha;
in float vCoreBright;
out vec4 fragColor;

void main() {
  if (vAlpha < 0.005) discard;
  vec2 uv = gl_PointCoord * 2.0 - 1.0;
  float r2 = dot(uv, uv);
  if (r2 > 1.0) discard;

  float halo = exp(-r2 * 4.2);
  float core = exp(-r2 * 22.0);
  // Núcleo branco-celeste escala com vCoreBright para preservar o tom marrom-avermelhado
  // dos exilados (baixa luminosidade moral) sem estourar em pontos brancos
  vec3 coreCol = mix(vColor * 1.18, vec3(0.92, 0.97, 1.0), 0.72 * clamp(vCoreBright, 0.0, 1.0));
  vec3 col = vColor * halo * (0.68 + 0.32 * vCoreBright) + coreCol * core * (0.55 + 1.05 * vCoreBright);
  float a = clamp((halo * 0.76 + core * 0.92) * vAlpha, 0.0, 1.0);
  fragColor = vec4(col * a, a);
}
`;

// Shader para linhas / filamentos pastorais / pontes missionárias / Laniakea
const LINES_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPosition;
layout(location = 1) in float aT;     // 0..1 posição ao longo da linha
layout(location = 2) in float aSeed;
layout(location = 3) in float aKind;  // 0=pastoral, 1=missao, 2=capela, 3=teia

uniform mat4 uViewProj;
uniform float uTime;
uniform float uPastoral;
uniform float uMission;
uniform float uCapela;
uniform float uCosmicZoom;
uniform float uHarmonicWave;

out vec3 vColor;
out float vAlpha;

void main() {
  vec3 pos = aPosition;
  float kind = floor(aKind + 0.5);
  float a = 0.0;
  vec3 col = vec3(1.0);

  if (kind < 0.5) {
    // Filamentos dourados pastorais (Ato V) com pulso viajando até cada centelha
    float pulse = pow(max(0.0, sin((aT * 3.8 - uTime * 1.45) + aSeed * 6.28)), 4.0);
    float fade = sin(aT * 3.14159);
    col = mix(vec3(0.72, 0.52, 0.18), vec3(1.0, 0.88, 0.56), pulse * 0.85 + 0.15);
    a = uPastoral * (0.14 + 0.62 * pulse) * (0.35 + 0.65 * fade);
  } else if (kind < 1.5) {
    // Pontes parabólicas missionárias branco-celestes (Ato IV)
    float pulse = pow(max(0.0, sin((aT * 4.5 - uTime * 1.8) + aSeed * 4.0)), 5.0);
    col = mix(vec3(0.32, 0.62, 0.96), vec3(0.95, 0.98, 1.0), pulse * 0.85);
    a = uMission * (0.18 + 0.68 * pulse) * sin(aT * 3.14159);
  } else if (kind < 2.5) {
    // Fios marrom-avermelhados tênues da corrente de exílio de Capela (Ato III)
    float pulse = pow(max(0.0, sin((aT * 5.0 - uTime * 1.25) + aSeed * 6.28)), 4.0);
    col = mix(vec3(0.30, 0.11, 0.05), vec3(0.56, 0.23, 0.10), pulse);
    a = uCapela * (0.08 + 0.24 * pulse) * sin(aT * 3.14159);
  } else {
    // Filamentos convergentes de Laniakea e Teia Cósmica (Atos VI–VII)
    float pulse = 0.5 + 0.5 * sin((aT * 3.2 - uTime * 0.85) + aSeed * 9.0);
    float show = clamp(uCosmicZoom * 1.25 + uHarmonicWave * 0.9, 0.0, 1.0);
    col = mix(vec3(0.24, 0.44, 0.78), vec3(0.96, 0.78, 0.40), pulse * (0.45 + 0.55 * uHarmonicWave));
    a = show * (0.14 + 0.34 * pulse);
  }

  gl_Position = uViewProj * vec4(pos, 1.0);
  vColor = col;
  vAlpha = clamp(a, 0.0, 1.0);
}
`;

const LINES_FS = `#version 300 es
precision highp float;
in vec3 vColor;
in float vAlpha;
out vec4 fragColor;

void main() {
  if (vAlpha < 0.005) discard;
  fragColor = vec4(vColor * vAlpha, vAlpha);
}
`;

// Post-processing: Bright-pass threshold + Gaussian separável + ACES Filmic Composite
const BRIGHT_FS = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uScene;
uniform float uThreshold;

void main() {
  vec3 c = texture(uScene, vUv).rgb;
  float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float soft = clamp((lum - uThreshold) / max(0.001, 0.55), 0.0, 1.0);
  float w = soft * soft;
  fragColor = vec4(c * max(w, step(uThreshold + 0.35, lum) * 0.9), 1.0);
}
`;

const BLUR_FS = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uTex;
uniform vec2 uDir; // (1/w, 0) ou (0, 1/h)

void main() {
  // Kernel Gaussiano separável de 9 taps (amplo, suave e rápido)
  vec3 sum = texture(uTex, vUv).rgb * 0.204164;
  sum += texture(uTex, vUv + uDir * 1.407333).rgb * 0.304005;
  sum += texture(uTex, vUv - uDir * 1.407333).rgb * 0.304005;
  sum += texture(uTex, vUv + uDir * 3.294215).rgb * 0.093913;
  sum += texture(uTex, vUv - uDir * 3.294215).rgb * 0.093913;
  fragColor = vec4(sum, 1.0);
}
`;

const COMPOSITE_FS = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uScene;
uniform sampler2D uBloom;
uniform float uBloomStrength;

vec3 acesFilm(vec3 x) {
  const float a = 2.51;
  const float b = 0.03;
  const float c = 2.43;
  const float d = 0.59;
  const float e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
  vec3 scene = texture(uScene, vUv).rgb;
  vec3 bloom = texture(uBloom, vUv).rgb;
  vec3 hdr = scene + bloom * uBloomStrength;

  // ACES Filmic tone mapping com exposição equilibrada para negros profundos
  vec3 mapped = acesFilm(hdr * 0.92);

  // Vinheta editorial sutil preservando o centro luminoso
  vec2 d = (vUv - 0.5) * vec2(1.12, 1.05);
  float vig = 1.0 - smoothstep(0.42, 0.98, length(d)) * 0.42;
  mapped *= vig;

  // Micro-dithering anti-banding + curva sRGB calibrada
  float dither = (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  mapped = clamp(pow(max(mapped, vec3(0.0)), vec3(1.0 / 2.2)) + dither, 0.0, 1.0);

  fragColor = vec4(mapped, 1.0);
}
`;

// ---------------------------------------------------------------------------
// Helpers WebGL2
// ---------------------------------------------------------------------------

function compileShader(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const info = gl.getShaderInfoLog(shader) || "Erro desconhecido de shader";
    gl.deleteShader(shader);
    throw new Error(`GLSL compile error: ${info}`);
  }
  return shader;
}

function linkProgram(gl, vsSrc, fsSrc) {
  const vs = compileShader(gl, gl.VERTEX_SHADER, vsSrc);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSrc);
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    const info = gl.getProgramInfoLog(prog) || "Erro desconhecido de link";
    gl.deleteProgram(prog);
    throw new Error(`GLSL link error: ${info}`);
  }
  return prog;
}

function getUniforms(gl, prog, names) {
  const map = {};
  for (const name of names) {
    map[name] = gl.getUniformLocation(prog, name);
  }
  return map;
}

function createFbo(gl, width, height, useFloat) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  const internalFormat = useFloat ? gl.RGBA16F : gl.RGBA8;
  const type = useFloat ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE;
  gl.texImage2D(gl.TEXTURE_2D, 0, internalFormat, width, height, 0, gl.RGBA, type, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

  const fbo = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);

  return { fbo, tex, width, height };
}

function createSceneFbo(gl, width, height, useFloat) {
  const base = createFbo(gl, width, height, useFloat);
  const depth = gl.createRenderbuffer();
  gl.bindRenderbuffer(gl.RENDERBUFFER, depth);
  gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, width, height);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth);
  return { ...base, depth };
}

// ---------------------------------------------------------------------------
// Geração procedural determinística de partículas, filamentos e faróis
// ---------------------------------------------------------------------------

function buildParticleData(isCompact = false) {
  const rng = createRng(18570418);
  const counts = isCompact
    ? { bg: 6000, disk: 3400, capela: 2200, mission: 1800, flock: 3200, cosmo: 7600 }
    : { bg: 14000, disk: 7800, capela: 4800, mission: 4200, flock: 6800, cosmo: 18400 };
  const total = counts.bg + counts.disk + counts.capela + counts.mission + counts.flock + counts.cosmo;
  const data = new Float32Array(total * 7); // pos(3), elev(1), group(1), seed(1), param(1)
  let o = 0;

  const push = (x, y, z, elev, group, seed, param) => {
    data[o++] = x;
    data[o++] = y;
    data[o++] = z;
    data[o++] = elev;
    data[o++] = group;
    data[o++] = seed;
    data[o++] = param;
  };

  // Grupo 0: Estrelas profundas e berçários estelares (Ato I)
  for (let i = 0; i < counts.bg; i++) {
    const r = 14 + Math.pow(rng(), 0.72) * 78;
    const u = rng() * 2 - 1;
    const th = rng() * Math.PI * 2;
    const sq = Math.sqrt(Math.max(0, 1 - u * u));
    // Concentra parte das estrelas no plano galáctico / berçários
    const flat = i < counts.bg * 0.45 ? 0.34 : 1.0;
    push(r * sq * Math.cos(th), r * u * flat, r * sq * Math.sin(th), Math.pow(rng(), 1.3), 0, rng(), rng());
  }

  // Grupo 1: Disco protoplanetário + novas centelhas (Ato II)
  for (let i = 0; i < counts.disk; i++) {
    const isSpark = i >= counts.disk * 0.65;
    if (isSpark) {
      push(0, 0, 0, 0.55 + 0.45 * rng(), 1, rng(), 0.7 + 0.3 * rng());
    } else {
      const r = 1.35 + Math.pow(rng(), 0.78) * 4.4;
      const th = rng() * Math.PI * 2;
      const thick = (rng() - 0.5) * 0.38 * (1 - r / 6.5);
      push(Math.cos(th) * r, thick, Math.sin(th) * r, 0.25 + 0.75 * rng(), 1, rng(), rng() * 0.62);
    }
  }

  // Grupo 2: Corrente migratória de Capela (Ato III)
  for (let i = 0; i < counts.capela; i++) {
    push(0, 0, 0, 0.28 + 0.72 * rng(), 2, rng(), rng());
  }

  // Grupo 3: Caravanas missionárias parabólicas (Ato IV)
  for (let i = 0; i < counts.mission; i++) {
    push(0, 0, 0, 0.5 + 0.5 * rng(), 3, rng(), rng());
  }

  // Grupo 4: Rebanho espiritual ao redor da Terra (Ato V)
  const flockAnchors = [];
  for (let i = 0; i < counts.flock; i++) {
    const elev = Math.pow(rng(), 1.15);
    const r = 1.65 + (1 - elev * 0.38) * 3.8 + (rng() - 0.5) * 1.1;
    const th = rng() * Math.PI * 2;
    const phi = Math.acos(2 * rng() - 1);
    const px = r * Math.sin(phi) * Math.cos(th);
    const py = r * Math.cos(phi) * 0.64;
    const pz = r * Math.sin(phi) * Math.sin(th);
    push(px, py, pz, elev, 4, rng(), rng());
    if (i < 110) flockAnchors.push([px, py, pz]);
  }

  // Grupo 5: Hierarquia multi-escala (Via Láctea, Andrômeda M31, Virgem, Laniakea, Teia Cósmica)
  const webNodes = [];
  for (let i = 0; i < 42; i++) {
    const r = i < 6 ? rng() * 9 : 8 + Math.pow(rng(), 0.78) * 38;
    const u = rng() * 2 - 1;
    const th = rng() * Math.PI * 2;
    const sq = Math.sqrt(Math.max(0, 1 - u * u));
    webNodes.push([r * sq * Math.cos(th), r * u * 0.68, r * sq * Math.sin(th)]);
  }

  for (let i = 0; i < counts.cosmo; i++) {
    const f = i / counts.cosmo;
    if (f < 0.30) {
      // Via Láctea (espiral logarítmica 4 braços)
      const arm = i % 4;
      const r = Math.pow(rng(), 0.85) * 11.5;
      const spin = r * 0.52 + (arm * Math.PI) / 2;
      const jitter = (rng() - 0.5) * (0.55 + r * 0.16);
      const y = (rng() - 0.5) * (1.25 / (1 + r * 0.25));
      const elev = Math.exp(-r * 0.25) * 0.75 + rng() * 0.25;
      push(Math.cos(spin) * r + jitter, y, Math.sin(spin) * r + jitter, clamp(elev, 0, 1), 5, rng(), 0.18);
    } else if (f < 0.42) {
      // Andrômeda M31 (deslocada em [15, 2.5, -10])
      const arm = i % 2;
      const r = Math.pow(rng(), 0.85) * 7.2;
      const spin = r * 0.62 + arm * Math.PI;
      const jitter = (rng() - 0.5) * (0.4 + r * 0.14);
      const y = (rng() - 0.5) * 0.65;
      const lx = Math.cos(spin) * r + jitter;
      const lz = Math.sin(spin) * r + jitter;
      push(15.0 + lx * 0.92, 2.8 + y + lz * 0.34, -10.0 + lz * 0.86, clamp(Math.exp(-r * 0.3) * 0.8 + rng() * 0.2, 0, 1), 5, rng(), 0.28);
    } else if (f < 0.72) {
      // Laniakea: bacias convergentes para o Grande Atrator [0, -2, 0]
      const strand = i % 16;
      const ang = (strand / 16) * Math.PI * 2 + (rng() - 0.5) * 0.18;
      const lat = ((strand % 5) - 2) * 0.24;
      const u = rng();
      const rad = lerp(2.5, 29.0, Math.pow(u, 0.82));
      const bend = Math.sin(u * 4.5 + strand) * 2.2;
      const jitter = (rng() - 0.5) * (0.85 + u * 1.45);
      const px = Math.cos(ang) * rad + Math.cos(ang + 1.57) * bend + jitter;
      const py = Math.sin(lat) * rad * 0.55 + (rng() - 0.5) * 1.5;
      const pz = Math.sin(ang) * rad + Math.sin(ang + 1.57) * bend + jitter;
      push(px, py, pz, clamp((1 - u * 0.55) * 0.75 + rng() * 0.25, 0, 1), 5, rng(), 0.58);
    } else {
      // Teia Cósmica entre webNodes
      const a = webNodes[i % webNodes.length];
      const b = webNodes[(i * 7 + 3) % webNodes.length];
      const u = rng();
      const spread = Math.sin(u * Math.PI) * 1.8;
      push(
        lerp(a[0], b[0], u) + (rng() - 0.5) * spread,
        lerp(a[1], b[1], u) + (rng() - 0.5) * spread,
        lerp(a[2], b[2], u) + (rng() - 0.5) * spread,
        clamp(0.25 + 0.75 * rng(), 0, 1),
        5,
        rng(),
        0.88
      );
    }
  }

  return { data, count: total, flockAnchors, webNodes };
}

function buildLineData(flockAnchors, webNodes) {
  const verts = []; // x, y, z, t, seed, kind
  const rng = createRng(99317);
  const seg = (p0, p1, t0, t1, seed, kind) => {
    verts.push(p0[0], p0[1], p0[2], t0, seed, kind);
    verts.push(p1[0], p1[1], p1[2], t1, seed, kind);
  };

  // Kind 0: Filamentos pastorais dourados do Cristo aos Espíritos (Ato V)
  const steps = 10;
  for (let i = 0; i < Math.min(84, flockAnchors.length); i++) {
    const dst = flockAnchors[i];
    const seed = rng();
    const start = [0, 0.2, 0];
    let prev = start;
    for (let s = 1; s <= steps; s++) {
      const u = s / steps;
      const arc = Math.sin(u * Math.PI) * (0.45 + 0.65 * seed);
      const cur = [
        lerp(start[0], dst[0], u),
        lerp(start[1], dst[1], u) + arc,
        lerp(start[2], dst[2], u),
      ];
      seg(prev, cur, (s - 1) / steps, u, seed, 0);
      prev = cur;
    }
  }

  // Anel orbital geométrico conectando os 12 Arcanjos
  const archCount = 12;
  for (let i = 0; i < archCount; i++) {
    const a0 = (i / archCount) * Math.PI * 2;
    const a1 = ((i + 1) / archCount) * Math.PI * 2;
    const r = 2.65;
    seg(
      [Math.cos(a0) * r, Math.sin(a0 * 2) * 0.28, Math.sin(a0) * r],
      [Math.cos(a1) * r, Math.sin(a1 * 2) * 0.28, Math.sin(a1) * r],
      i / archCount,
      (i + 1) / archCount,
      i / archCount,
      0
    );
  }

  // Kind 1: Pontes parabólicas missionárias suaves (Bézier quadrática, Ato IV)
  const missionDsts = [
    [-4.2, -1.35, 1.2],
    [4.1, -1.15, -1.5],
    [0.4, -1.75, 4.3],
  ];
  for (let m = 0; m < missionDsts.length; m++) {
    const dst = missionDsts[m];
    const src = [0.0, 1.55, 0.0];
    const ctrl = [(src[0] + dst[0]) * 0.5, (src[1] + dst[1]) * 0.5 + 3.1, (src[2] + dst[2]) * 0.5];
    for (let strand = 0; strand < 3; strand++) {
      let prev = src;
      const spread = (strand - 1) * 0.18;
      for (let s = 1; s <= 24; s++) {
        const u = s / 24;
        const om = 1 - u;
        const bx = om * om * src[0] + 2 * om * u * ctrl[0] + u * u * dst[0];
        const by = om * om * src[1] + 2 * om * u * ctrl[1] + u * u * dst[1];
        const bz = om * om * src[2] + 2 * om * u * ctrl[2] + u * u * dst[2];
        const cur = [bx + Math.sin(u * Math.PI) * spread, by, bz + Math.sin(u * Math.PI) * spread * 0.5];
        seg(prev, cur, (s - 1) / 24, u, m * 0.3 + strand * 0.1, 1);
        prev = cur;
      }
    }
  }

  // Kind 2: Fios âmbar da corrente migratória de Capela (Ato III)
  for (let s = 0; s < 5; s++) {
    const offY = (s - 2) * 0.26;
    const offZ = ((s % 2) - 0.5) * 0.4;
    let prev = [-9.2, 3.2 + offY, -12.8 + offZ];
    for (let k = 1; k <= 20; k++) {
      const u = k / 20;
      const p = u < 0.5
        ? lerpVec3(lerpVec3([-9.2, 3.2, -12.8], [-4.2, 2.1, -5.8], u * 2), lerpVec3([-4.2, 2.1, -5.8], [-1.1, 0.9, -1.2], u * 2), u * 2)
        : lerpVec3(lerpVec3([-4.2, 2.1, -5.8], [-1.1, 0.9, -1.2], (u - 0.5) * 2), lerpVec3([-1.1, 0.9, -1.2], [0, 0.22, 0], (u - 0.5) * 2), (u - 0.5) * 2);
      const cur = [p[0], p[1] + offY * (1 - u), p[2] + offZ * (1 - u)];
      seg(prev, cur, (k - 1) / 20, u, s * 0.2, 2);
      prev = cur;
    }
  }

  // Kind 3: Filamentos orgânicos curvos da Teia Cósmica & Laniakea (Atos VI–VII)
  for (let i = 0; i < webNodes.length; i++) {
    const a = webNodes[i];
    const dists = [];
    for (let j = 0; j < webNodes.length; j++) {
      if (i === j) continue;
      const b = webNodes[j];
      const d = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
      if (d < 22) dists.push({ j, d });
    }
    dists.sort((x, y) => x.d - y.d);
    const links = Math.min(2, dists.length);
    for (let l = 0; l < links; l++) {
      const b = webNodes[dists[l].j];
      const mid = [(a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5 + (rng() - 0.5) * 3.8, (a[2] + b[2]) * 0.5];
      let prev = a;
      for (let s = 1; s <= 12; s++) {
        const u = s / 12;
        const om = 1 - u;
        const cur = [
          om * om * a[0] + 2 * om * u * mid[0] + u * u * b[0],
          om * om * a[1] + 2 * om * u * mid[1] + u * u * b[1],
          om * om * a[2] + 2 * om * u * mid[2] + u * u * b[2],
        ];
        seg(prev, cur, (s - 1) / 12, u, rng(), 3);
        prev = cur;
      }
    }
  }

  return { data: new Float32Array(verts), count: verts.length / 6 };
}

// ---------------------------------------------------------------------------
// Classe principal CosmosEngine
// ---------------------------------------------------------------------------

export class CosmosEngine {
  constructor(canvas, options = {}) {
    this.canvas = canvas;
    this.options = options || {};
    this.deterministic = Boolean(this.options.deterministic);
    this.roteiro = this.options.roteiro || null;
    this.onTimeUpdate = typeof this.options.onTimeUpdate === "function" ? this.options.onTimeUpdate : null;
    this.onActChange = typeof this.options.onActChange === "function" ? this.options.onActChange : null;

    this.mode = "guiada"; // "guiada" | "livre"
    this.playing = false;
    this.currentTime = 0;
    this.duration = resolveDuration(this.roteiro);
    this.lastActId = null;

    this.width = 1280;
    this.height = 720;
    this.dpr = 1;

    this.orbit = clampOrbitState({ distance: 12, pitch: 0.28, yaw: 0.0, target: [0, 0, 0] }, 0);
    this.transitionToGuided = null;

    this.viewMat = new Float32Array(16);
    this.projMat = new Float32Array(16);
    this.viewProjMat = new Float32Array(16);
    this.camPos = [0, 2.2, 16.5];
    this.camTarget = [0, 0.2, 0];
    this.camRight = [1, 0, 0];
    this.camUp = [0, 1, 0];
    this.camForward = [0, 0, -1];
    this.camFov = 46;

    this.rafId = null;
    this.lastRafTs = 0;
    this.destroyed = false;

    this.backend = "canvas2d";
    this.webgl2Unavailable = false;
    this.gl = null;
    this.ctx2d = null;
    this.gpu = null;
    this.fallbackData = null;

    this._initBackend();

    const initialW = finiteOr(this.options.width, this.canvas?.clientWidth || this.canvas?.width || 1280);
    const initialH = finiteOr(this.options.height, this.canvas?.clientHeight || this.canvas?.height || 720);
    const initialDpr = finiteOr(this.options.dpr, typeof globalThis.devicePixelRatio === "number" ? globalThis.devicePixelRatio : 1);
    const rendered = this.resize(initialW, initialH, initialDpr);

    // Renderiza quadro inicial (t=0) imediatamente sem iniciar áudio nem RAF automático se determinístico
    if (!rendered) {
      this.renderAt(0);
    }
  }

  _initBackend() {
    if (!this.canvas || typeof this.canvas.getContext !== "function") {
      this.backend = "canvas2d";
      this.webgl2Unavailable = true;
      return;
    }

    let gl = null;
    try {
      gl = this.canvas.getContext("webgl2", {
        antialias: true,
        alpha: false,
        preserveDrawingBuffer: this.deterministic,
        powerPreference: "high-performance",
      });
    } catch {
      gl = null;
    }

    if (gl) {
      try {
        this._initWebGL2(gl);
        this.gl = gl;
        this.backend = "webgl2";
        this.webgl2Unavailable = false;
        return;
      } catch (err) {
        if (typeof console !== "undefined" && console.warn) {
          console.warn("[CosmosEngine] Falha ao inicializar WebGL2, usando fallback Canvas 2D:", err);
        }
      }
    }

    this.backend = "canvas2d";
    this.webgl2Unavailable = true;
    try {
      this.ctx2d = this.canvas.getContext("2d");
    } catch {
      this.ctx2d = null;
    }
    this._initFallbackData();
  }

  _initWebGL2(gl) {
    const extFloat = gl.getExtension("EXT_color_buffer_float");
    const useFloat = Boolean(extFloat);
    const isCompact = (this.canvas.clientWidth || this.canvas.width || 1280) < 900;

    // Programas
    const nebulaProg = linkProgram(gl, FULLSCREEN_VS, NEBULA_FS);
    const planetProg = linkProgram(gl, PLANET_VS, PLANET_FS);
    const diskProg = linkProgram(gl, DISK_VS, DISK_FS);
    const starProg = linkProgram(gl, STARBURST_VS, STARBURST_FS);
    const particleProg = linkProgram(gl, PARTICLES_VS, PARTICLES_FS);
    const lineProg = linkProgram(gl, LINES_VS, LINES_FS);
    const brightProg = linkProgram(gl, FULLSCREEN_VS, BRIGHT_FS);
    const blurProg = linkProgram(gl, FULLSCREEN_VS, BLUR_FS);
    const compProg = linkProgram(gl, FULLSCREEN_VS, COMPOSITE_FS);

    // VAO vazio para fullscreen triangles
    const emptyVao = gl.createVertexArray();

    // Esfera procedural
    const sphere = createSphereGeometry(28, 40);
    const sphereVao = gl.createVertexArray();
    gl.bindVertexArray(sphereVao);
    const spherePosBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, spherePosBuf);
    gl.bufferData(gl.ARRAY_BUFFER, sphere.positions, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const sphereNormBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, sphereNormBuf);
    gl.bufferData(gl.ARRAY_BUFFER, sphere.normals, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
    const sphereIdxBuf = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, sphereIdxBuf);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, sphere.indices, gl.STATIC_DRAW);

    // Quad unitário para disco/anéis e billboards starburst
    const quadVerts = new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]);
    const quadVao = gl.createVertexArray();
    gl.bindVertexArray(quadVao);
    const quadBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
    gl.bufferData(gl.ARRAY_BUFFER, quadVerts, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    // Partículas GPU
    const particles = buildParticleData(isCompact);
    const particleVao = gl.createVertexArray();
    gl.bindVertexArray(particleVao);
    const particleBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, particleBuf);
    gl.bufferData(gl.ARRAY_BUFFER, particles.data, gl.STATIC_DRAW);
    const pStride = 7 * 4;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, pStride, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, pStride, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, pStride, 16);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, pStride, 20);
    gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 1, gl.FLOAT, false, pStride, 24);

    // Filamentos (gl.LINES)
    const lines = buildLineData(particles.flockAnchors, particles.webNodes);
    const lineVao = gl.createVertexArray();
    gl.bindVertexArray(lineVao);
    const lineBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, lineBuf);
    gl.bufferData(gl.ARRAY_BUFFER, lines.data, gl.STATIC_DRAW);
    const lStride = 6 * 4;
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, lStride, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, lStride, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, lStride, 16);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, lStride, 20);

    gl.bindVertexArray(null);

    this.gpu = {
      useFloat,
      sceneFbo: null,
      bloomA: null,
      bloomB: null,
      programs: { nebulaProg, planetProg, diskProg, starProg, particleProg, lineProg, brightProg, blurProg, compProg },
      vaos: { emptyVao, sphereVao, quadVao, particleVao, lineVao },
      buffers: { spherePosBuf, sphereNormBuf, sphereIdxBuf, quadBuf, particleBuf, lineBuf },
      sphereIndexCount: sphere.indices.length,
      particleCount: particles.count,
      lineCount: lines.count,
      webNodes: particles.webNodes,
      uniforms: {
        nebula: getUniforms(gl, nebulaProg, [
          "uResolution", "uTime", "uCamRight", "uCamUp", "uCamForward", "uTanHalfFov",
          "uAct1", "uAct2", "uAct3", "uAct4", "uAct5", "uAct6", "uAct7",
          "uNebulaIntensity", "uWelcomeClimax", "uHarmonicWave", "uCosmicZoom",
        ]),
        planet: getUniforms(gl, planetProg, [
          "uViewProj", "uCenter", "uRadius", "uRotY", "uCamPos", "uLightDir",
          "uTime", "uMaturity", "uMode", "uPlanetType", "uSeedOffset", "uOpacity", "uTint",
        ]),
        disk: getUniforms(gl, diskProg, [
          "uViewProj", "uCenter", "uRadius", "uTilt", "uTime", "uOpacity", "uStyle", "uColorA", "uColorB",
        ]),
        star: getUniforms(gl, starProg, [
          "uViewProj", "uCamRight", "uCamUp", "uCenter", "uSize",
          "uColorCore", "uColorHalo", "uIntensity", "uSpikes", "uTime",
        ]),
        particle: getUniforms(gl, particleProg, [
          "uViewProj", "uTime", "uPixelRatio",
          "uAct1", "uAct2", "uAct3", "uAct4", "uAct5", "uAct6", "uAct7",
          "uProtoDisk", "uNewSparks", "uWelcomeClimax", "uCosmicZoom", "uHarmonicWave",
        ]),
        line: getUniforms(gl, lineProg, [
          "uViewProj", "uTime", "uPastoral", "uMission", "uCapela", "uCosmicZoom", "uHarmonicWave",
        ]),
        bright: getUniforms(gl, brightProg, ["uScene", "uThreshold"]),
        blur: getUniforms(gl, blurProg, ["uTex", "uDir"]),
        comp: getUniforms(gl, compProg, ["uScene", "uBloom", "uBloomStrength"]),
      },
    };
  }

  _initFallbackData() {
    const rng = createRng(18570418);
    const stars = [];
    for (let i = 0; i < 420; i++) {
      stars.push({
        x: (rng() - 0.5) * 44,
        y: (rng() - 0.5) * 26,
        z: (rng() - 0.5) * 40,
        elev: rng(),
        size: 0.7 + rng() * 2.3,
        hue: rng(),
      });
    }
    this.fallbackData = { stars };
  }

  _allocateFbos(w, h) {
    if (!this.gl || !this.gpu) return;
    const gl = this.gl;
    const safeW = Math.max(64, Math.floor(w));
    const safeH = Math.max(64, Math.floor(h));
    const bw = Math.max(32, Math.floor(safeW * 0.5));
    const bh = Math.max(32, Math.floor(safeH * 0.5));

    const freeFbo = (obj) => {
      if (!obj) return;
      if (obj.tex) gl.deleteTexture(obj.tex);
      if (obj.depth) gl.deleteRenderbuffer(obj.depth);
      if (obj.fbo) gl.deleteFramebuffer(obj.fbo);
    };

    freeFbo(this.gpu.sceneFbo);
    freeFbo(this.gpu.bloomA);
    freeFbo(this.gpu.bloomB);

    this.gpu.sceneFbo = createSceneFbo(gl, safeW, safeH, this.gpu.useFloat);
    this.gpu.bloomA = createFbo(gl, bw, bh, this.gpu.useFloat);
    this.gpu.bloomB = createFbo(gl, bw, bh, this.gpu.useFloat);
  }

  // -------------------------------------------------------------------------
  // Controles públicos de reprodução, câmera e roteiro
  // -------------------------------------------------------------------------

  setRoteiro(roteiro) {
    this.roteiro = roteiro || null;
    this.duration = resolveDuration(this.roteiro);
    this.currentTime = clamp(this.currentTime, 0, this.duration);
    this.renderAt(this.currentTime);
  }

  setMode(mode) {
    const next = mode === "livre" ? "livre" : "guiada";
    if (next === "livre" && this.mode !== "livre") {
      // Captura a pose guiada atual para que a transição manual não salte
      const sample = sampleGuidedCamera(this.currentTime, this.roteiro);
      const dx = this.camPos[0] - this.camTarget[0];
      const dy = this.camPos[1] - this.camTarget[1];
      const dz = this.camPos[2] - this.camTarget[2];
      const dist = Math.hypot(dx, dy, dz) || 10;
      const pitch = Math.asin(clamp(dy / dist, -0.99, 0.99));
      const yaw = Math.atan2(dx, dz);
      this.orbit = clampOrbitState({ distance: dist, pitch, yaw, target: this.camTarget }, sample.scaleIndex);
      this.transitionToGuided = null;
    }
    this.mode = next;
  }

  applyOrbitDelta(dx, dy) {
    if (this.mode !== "livre") {
      this.setMode("livre");
    }
    const sample = sampleGuidedCamera(this.currentTime, this.roteiro);
    const sensitivity = 0.0065;
    this.orbit = clampOrbitState(
      {
        ...this.orbit,
        yaw: this.orbit.yaw - finiteOr(dx, 0) * sensitivity,
        pitch: this.orbit.pitch + finiteOr(dy, 0) * sensitivity,
      },
      sample.scaleIndex
    );
    if (!this.playing) this.renderAt(this.currentTime);
  }

  applyZoomDelta(delta) {
    if (this.mode !== "livre") {
      this.setMode("livre");
    }
    const sample = sampleGuidedCamera(this.currentTime, this.roteiro);
    const factor = 1 + clamp(finiteOr(delta, 0), -400, 400) * 0.0018;
    this.orbit = clampOrbitState(
      {
        ...this.orbit,
        distance: this.orbit.distance * factor,
      },
      sample.scaleIndex
    );
    if (!this.playing) this.renderAt(this.currentTime);
  }

  resetToGuided(smooth = true) {
    if (!smooth) {
      this.mode = "guiada";
      this.transitionToGuided = null;
      if (!this.playing) this.renderAt(this.currentTime);
      return;
    }
    this.transitionToGuided = {
      fromPos: [...this.camPos],
      fromTarget: [...this.camTarget],
      fromFov: this.camFov,
      elapsed: 0,
      duration: 0.75,
    };
    this.mode = "guiada";
    if (!this.playing && !this.deterministic) {
      this._ensureRafForTransition();
    }
  }

  seek(timeSeconds) {
    this.currentTime = clamp(finiteOr(timeSeconds, 0), 0, this.duration);
    this.renderAt(this.currentTime);
    if (this.onTimeUpdate) this.onTimeUpdate(this.currentTime);
  }

  play() {
    if (this.destroyed || this.deterministic) return;
    this.playing = true;
    this.lastRafTs = typeof performance !== "undefined" ? performance.now() : Date.now();
    if (this.rafId === null && typeof requestAnimationFrame === "function") {
      this.rafId = requestAnimationFrame((ts) => this._tick(ts));
    }
  }

  pause() {
    this.playing = false;
    if (this.rafId !== null && typeof cancelAnimationFrame === "function") {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }

  resize(width, height, dpr = 1) {
    const safeW = Math.max(64, Math.floor(finiteOr(width, 1280)));
    const safeH = Math.max(64, Math.floor(finiteOr(height, 720)));
    const safeDpr = clamp(finiteOr(dpr, 1), 1, 2);
    const backingW = Math.floor(safeW * safeDpr);
    const backingH = Math.floor(safeH * safeDpr);

    if (backingW === this.width && backingH === this.height && this.gpu?.sceneFbo) {
      return false;
    }
    this.width = backingW;
    this.height = backingH;
    this.dpr = safeDpr;

    if (this.canvas) {
      this.canvas.width = backingW;
      this.canvas.height = backingH;
    }
    if (this.gl) {
      this._allocateFbos(backingW, backingH);
    }
    if (!this.playing && this.gpu) {
      this.renderAt(this.currentTime);
      return true;
    }
    return false;
  }

  _ensureRafForTransition() {
    if (this.rafId !== null || typeof requestAnimationFrame !== "function") return;
    this.lastRafTs = typeof performance !== "undefined" ? performance.now() : Date.now();
    this.rafId = requestAnimationFrame((ts) => this._tick(ts));
  }

  _tick(ts) {
    if (this.destroyed) {
      this.rafId = null;
      return;
    }
    const dt = clamp((ts - this.lastRafTs) / 1000, 0, 0.1);
    this.lastRafTs = ts;

    if (this.playing) {
      this.currentTime += dt;
      if (this.currentTime >= this.duration) {
        this.currentTime = this.duration;
        this.playing = false;
      }
      if (this.onTimeUpdate) this.onTimeUpdate(this.currentTime);
    }

    if (this.transitionToGuided) {
      this.transitionToGuided.elapsed += dt;
      if (this.transitionToGuided.elapsed >= this.transitionToGuided.duration) {
        this.transitionToGuided = null;
      }
    }

    this.renderAt(this.currentTime);

    if (this.playing || this.transitionToGuided) {
      this.rafId = requestAnimationFrame((nextTs) => this._tick(nextTs));
    } else {
      this.rafId = null;
    }
  }

  _updateCameraMatrices(sample) {
    let pos = sample.position;
    let target = sample.target;
    let fov = sample.fov;

    if (this.mode === "livre") {
      const o = clampOrbitState(this.orbit, sample.scaleIndex);
      this.orbit = o;
      const cosP = Math.cos(o.pitch);
      pos = [
        o.target[0] + o.distance * cosP * Math.sin(o.yaw),
        o.target[1] + o.distance * Math.sin(o.pitch),
        o.target[2] + o.distance * cosP * Math.cos(o.yaw),
      ];
      target = o.target;
    } else if (this.transitionToGuided) {
      const k = smoothstep(0, 1, this.transitionToGuided.elapsed / this.transitionToGuided.duration);
      pos = lerpVec3(this.transitionToGuided.fromPos, pos, k);
      target = lerpVec3(this.transitionToGuided.fromTarget, target, k);
      fov = lerp(this.transitionToGuided.fromFov, fov, k);
    }

    this.camPos = pos;
    this.camTarget = target;
    this.camFov = fov;

    const fwd = vec3Norm(vec3Sub(target, pos));
    const right = vec3Norm(vec3Cross(fwd, [0, 1, 0]));
    const up = vec3Cross(right, fwd);
    this.camForward = fwd;
    this.camRight = right;
    this.camUp = up;

    const aspect = this.width / Math.max(1, this.height);
    mat4Perspective(this.projMat, fov, aspect, 0.15, 280.0);
    mat4LookAt(this.viewMat, pos, target, [0, 1, 0]);
    mat4Multiply(this.viewProjMat, this.projMat, this.viewMat);
  }

  /**
   * Helper público para renderização determinística quadro a quadro (headless S5).
   */
  renderFrame(timeSeconds) {
    return this.renderAt(timeSeconds, true);
  }

  renderAt(timeSeconds, forceFinish = this.deterministic) {
    if (this.destroyed) return;
    const t = clamp(finiteOr(timeSeconds, 0), 0, this.duration);
    this.currentTime = t;

    const sample = sampleGuidedCamera(t, this.roteiro);
    this._updateCameraMatrices(sample);

    if (sample.actId !== this.lastActId) {
      this.lastActId = sample.actId;
      if (this.onActChange) this.onActChange(getActAtTime(t, this.roteiro));
    }

    if (this.backend === "webgl2" && this.gl && this.gpu) {
      this._renderWebGL2(sample);
      if (forceFinish) {
        this.gl.finish();
      }
    } else if (this.ctx2d) {
      this._renderCanvas2D(sample);
    }
  }

  _drawStarburst(gl, center, size, colorCore, colorHalo, intensity, spikes, t) {
    if (intensity <= 0.01) return;
    const u = this.gpu.uniforms.star;
    gl.uniform3fv(u.uCenter, center);
    gl.uniform1f(u.uSize, size);
    gl.uniform3fv(u.uColorCore, colorCore);
    gl.uniform3fv(u.uColorHalo, colorHalo);
    gl.uniform1f(u.uIntensity, intensity);
    gl.uniform1f(u.uSpikes, spikes);
    gl.uniform1f(u.uTime, t);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  _drawPlanet(gl, center, radius, rotY, maturity, mode, opacity, tint, planetType = 0.0, seedOffset = 0.0) {
    if (opacity <= 0.01) return;
    const u = this.gpu.uniforms.planet;
    gl.uniform3fv(u.uCenter, center);
    gl.uniform1f(u.uRadius, radius);
    gl.uniform1f(u.uRotY, rotY);
    gl.uniform1f(u.uMaturity, maturity);
    gl.uniform1f(u.uMode, mode);
    gl.uniform1f(u.uPlanetType, planetType);
    gl.uniform1f(u.uSeedOffset, seedOffset);
    gl.uniform1f(u.uOpacity, opacity);
    gl.uniform3fv(u.uTint, tint);
    gl.drawElements(gl.TRIANGLES, this.gpu.sphereIndexCount, gl.UNSIGNED_SHORT, 0);
  }

  _drawDisk(gl, center, radius, tilt, style, opacity, colorA, colorB, t) {
    if (opacity <= 0.01) return;
    const u = this.gpu.uniforms.disk;
    gl.uniform3fv(u.uCenter, center);
    gl.uniform1f(u.uRadius, radius);
    gl.uniform2fv(u.uTilt, tilt);
    gl.uniform1f(u.uTime, t);
    gl.uniform1f(u.uOpacity, opacity);
    gl.uniform1f(u.uStyle, style);
    gl.uniform3fv(u.uColorA, colorA);
    gl.uniform3fv(u.uColorB, colorB);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  _renderWebGL2(sample) {
    const gl = this.gl;
    const g = this.gpu;
    const p = sample.params;
    const t = sample.time;
    const tanHalfFov = Math.tan((this.camFov * Math.PI) / 360);

    // ---------------------------------------------------------
    // PASS 1: Cena Offscreen HDR
    // ---------------------------------------------------------
    gl.bindFramebuffer(gl.FRAMEBUFFER, g.sceneFbo.fbo);
    gl.viewport(0, 0, g.sceneFbo.width, g.sceneFbo.height);
    gl.clearColor(0.012, 0.020, 0.048, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    // 1A. Fundo Nebular Volumétrico + Onda Harmônica Onipresente
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.useProgram(g.programs.nebulaProg);
    gl.bindVertexArray(g.vaos.emptyVao);
    {
      const u = g.uniforms.nebula;
      gl.uniform2f(u.uResolution, g.sceneFbo.width, g.sceneFbo.height);
      gl.uniform1f(u.uTime, t);
      gl.uniform3fv(u.uCamRight, this.camRight);
      gl.uniform3fv(u.uCamUp, this.camUp);
      gl.uniform3fv(u.uCamForward, this.camForward);
      gl.uniform1f(u.uTanHalfFov, tanHalfFov);
      gl.uniform1f(u.uAct1, p.act1);
      gl.uniform1f(u.uAct2, p.act2);
      gl.uniform1f(u.uAct3, p.act3);
      gl.uniform1f(u.uAct4, p.act4);
      gl.uniform1f(u.uAct5, p.act5);
      gl.uniform1f(u.uAct6, p.act6);
      gl.uniform1f(u.uAct7, p.act7);
      gl.uniform1f(u.uNebulaIntensity, p.nebulaIntensity);
      gl.uniform1f(u.uWelcomeClimax, p.welcomeClimax);
      gl.uniform1f(u.uHarmonicWave, p.harmonicWave);
      gl.uniform1f(u.uCosmicZoom, p.cosmicZoom);
    }
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    // 1B. Esferas Planetárias & Estrelas (depth test ativo)
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(g.programs.planetProg);
    gl.bindVertexArray(g.vaos.sphereVao);
    {
      const u = g.uniforms.planet;
      gl.uniformMatrix4fv(u.uViewProj, false, this.viewProjMat);
      gl.uniform3fv(u.uCamPos, this.camPos);
      gl.uniform3fv(u.uLightDir, vec3Norm([0.58, 0.45, 0.68]));
      gl.uniform1f(u.uTime, t);
    }

    // Terra / Orbe Principal (emerge no Ato II, brilha nos Atos III–V)
    const earthVis = p.orbVisibility * clamp(smoothstep(34, 46, t), 0, 1);
    this._drawPlanet(gl, [0, 0, 0], 1.12, t * 0.14, p.planetMaturity, 0.0, earthVis, [1, 1, 1], 0.0, 0.0);

    // Sistema Binário de Capela + Orbe Jade-Aurora em Ascensão (Ato III)
    if (p.act3 > 0.01) {
      const binAng = t * 0.28;
      const capA = [-9.2 + Math.cos(binAng) * 0.95, 3.2 + Math.sin(binAng) * 0.22, -12.8 + Math.sin(binAng) * 0.6];
      const capB = [-9.2 - Math.cos(binAng) * 0.95, 3.2 - Math.sin(binAng) * 0.22, -12.8 - Math.sin(binAng) * 0.6];
      this._drawPlanet(gl, capA, 0.72, t * 0.2, 0.5, 1.0, p.act3, [1, 0.8, 0.35], 0.0, 1.1);
      this._drawPlanet(gl, capB, 0.56, -t * 0.25, 0.5, 1.0, p.act3, [1, 0.72, 0.30], 0.0, 2.3);
      // Mundo ascendendo à regeneração perto de Capela (jade-esmeralda com aurora)
      this._drawPlanet(gl, [-7.4, 2.35, -10.8], 0.44, t * 0.18, 0.74, 0.0, p.act3, [0.55, 0.95, 0.88], 4.0, 3.7);
    }

    // Mundos Receptores das Missões (Ato IV — 3 arquétipos distintos: desértico, glacial e gasoso anelado)
    if (p.act4 > 0.01) {
      const mWorlds = [
        { pos: [-4.2, -1.35, 1.2], r: 0.48, tint: [1.0, 0.82, 0.68], type: 1.0, seed: 5.4 },   // Desértico ocre-ferruginoso
        { pos: [4.1, -1.15, -1.5], r: 0.45, tint: [0.85, 0.96, 1.0], type: 2.0, seed: 8.9 },   // Glacial cristalino
        { pos: [0.4, -1.75, 4.3], r: 0.50, tint: [1.0, 0.90, 0.78], type: 3.0, seed: 12.6 },   // Gigante gasoso bandado
      ];
      for (const mw of mWorlds) {
        this._drawPlanet(gl, mw.pos, mw.r, t * 0.16, 0.25, 0.0, p.act4, mw.tint, mw.type, mw.seed);
      }
    }

    // 1C. Discos, Halos Toroidais e Ondas Duplas (aditivo, sem gravar depth)
    gl.depthMask(false);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
    gl.useProgram(g.programs.diskProg);
    gl.bindVertexArray(g.vaos.quadVao);
    gl.uniformMatrix4fv(g.uniforms.disk.uViewProj, false, this.viewProjMat);

    // Disco Protoplanetário (Ato II)
    this._drawDisk(gl, [0, 0, 0], 5.6, [0.22, -0.14], 0.0, p.protoDisk * 0.85, [0.95, 0.62, 0.24], [0.42, 0.68, 0.96], t);

    // Halo Toroidal de Misericórdia do Cristo da Terra (Ato III e V)
    const haloOp = clamp(p.act3 * (0.45 + 0.55 * p.welcomeClimax) + p.act5 * 0.55, 0, 1) * p.orbVisibility;
    this._drawDisk(gl, [0, 0.18, 0], 2.95 + 0.75 * p.welcomeClimax, [0.16, 0.08], 1.0, haloOp * 0.75, [1.0, 0.86, 0.44], [0.85, 0.94, 1.0], t);

    // Anéis planetários translúcidos para diversidade visual (Capela jade e gasoso no Ato IV)
    if (p.act3 > 0.01) {
      this._drawDisk(gl, [-7.4, 2.35, -10.8], 0.96, [0.34, -0.22], 3.0, p.act3 * 0.72, [0.56, 0.92, 0.88], [0.88, 0.98, 0.95], t);
    }

    // Anéis duplos azul (intelecto) / dourado (moral) nos mundos receptores (Ato IV)
    if (p.act4 > 0.01) {
      this._drawDisk(gl, [0.4, -1.75, 4.3], 1.18, [0.36, 0.18], 3.0, p.act4 * 0.82, [0.82, 0.68, 0.48], [0.62, 0.54, 0.46], t);
      this._drawDisk(gl, [4.1, -1.15, -1.5], 0.88, [-0.28, 0.30], 3.0, p.act4 * 0.52, [0.62, 0.84, 1.0], [0.88, 0.96, 1.0], t);
      this._drawDisk(gl, [-4.2, -1.35, 1.2], 2.2, [0.15, -0.1], 2.0, p.act4 * 0.88, [0.48, 0.78, 1.0], [0.98, 0.76, 0.34], t);
      this._drawDisk(gl, [4.1, -1.15, -1.5], 2.0, [-0.12, 0.12], 2.0, p.act4 * 0.88, [0.48, 0.78, 1.0], [0.98, 0.76, 0.34], t + 0.7);
      this._drawDisk(gl, [0.4, -1.75, 4.3], 2.1, [0.1, 0.16], 2.0, p.act4 * 0.88, [0.48, 0.78, 1.0], [0.98, 0.76, 0.34], t + 1.4);
    }

    // 1D. Filamentos (gl.LINES)
    gl.useProgram(g.programs.lineProg);
    gl.bindVertexArray(g.vaos.lineVao);
    {
      const u = g.uniforms.line;
      gl.uniformMatrix4fv(u.uViewProj, false, this.viewProjMat);
      gl.uniform1f(u.uTime, t);
      gl.uniform1f(u.uPastoral, p.pastoralMesh * p.orbVisibility);
      gl.uniform1f(u.uMission, p.missionArcs);
      gl.uniform1f(u.uCapela, p.capelaFlow);
      gl.uniform1f(u.uCosmicZoom, p.cosmicZoom);
      gl.uniform1f(u.uHarmonicWave, p.harmonicWave);
    }
    gl.drawArrays(gl.LINES, 0, g.lineCount);

    // 1E. Sistema GPU de Partículas (~56k desktop / ~24k compacto)
    gl.useProgram(g.programs.particleProg);
    gl.bindVertexArray(g.vaos.particleVao);
    {
      const u = g.uniforms.particle;
      gl.uniformMatrix4fv(u.uViewProj, false, this.viewProjMat);
      gl.uniform1f(u.uTime, t);
      gl.uniform1f(u.uPixelRatio, this.dpr);
      gl.uniform1f(u.uAct1, p.act1);
      gl.uniform1f(u.uAct2, p.act2);
      gl.uniform1f(u.uAct3, p.act3);
      gl.uniform1f(u.uAct4, p.act4);
      gl.uniform1f(u.uAct5, p.act5);
      gl.uniform1f(u.uAct6, p.act6);
      gl.uniform1f(u.uAct7, p.act7);
      gl.uniform1f(u.uProtoDisk, p.protoDisk);
      gl.uniform1f(u.uNewSparks, p.newSparks);
      gl.uniform1f(u.uWelcomeClimax, p.welcomeClimax);
      gl.uniform1f(u.uCosmicZoom, p.cosmicZoom);
      gl.uniform1f(u.uHarmonicWave, p.harmonicWave);
    }
    gl.drawArrays(gl.POINTS, 0, g.particleCount);

    // 1F. Faróis Crísticos e Coroa dos 12 Arcanjos (difração estelar de 8 pontas)
    gl.useProgram(g.programs.starProg);
    gl.bindVertexArray(g.vaos.quadVao);
    {
      const u = g.uniforms.star;
      gl.uniformMatrix4fv(u.uViewProj, false, this.viewProjMat);
      gl.uniform3fv(u.uCamRight, this.camRight);
      gl.uniform3fv(u.uCamUp, this.camUp);
    }

    // Estrela Central / Berçário no Ato I
    if (p.act1 > 0.01) {
      this._drawStarburst(gl, [0, 0.2, 0], 3.2, [1.0, 0.96, 0.84], [0.95, 0.66, 0.22], p.act1 * 0.78, 1.0, t);
      this._drawStarburst(gl, [-3.4, 1.6, -2.8], 1.9, [0.85, 0.94, 1.0], [0.34, 0.62, 1.0], p.act1 * 0.62, 0.7, t);
      this._drawStarburst(gl, [3.8, -1.0, -3.6], 2.1, [1.0, 0.90, 0.70], [0.90, 0.56, 0.18], p.act1 * 0.66, 0.7, t);
    }

    // Cristo Planetário (polo luminoso acima da Terra nos Atos II–V, joia dourada precisa)
    const christInt = clamp(p.act2 * 0.64 + p.act3 * (0.62 + 0.36 * p.welcomeClimax) + p.act4 * 0.72 + p.act5 * 0.88, 0, 1.05) * p.orbVisibility;
    const christPos = [0, 1.38 + 0.22 * p.act5, 0];
    this._drawStarburst(
      gl,
      christPos,
      1.85 + 0.62 * p.welcomeClimax + 0.38 * p.act5,
      [1.0, 0.98, 0.92],
      [0.98, 0.70, 0.20],
      christInt,
      1.0,
      t
    );

    // Coroa de 12 Arcanjos em harmonia kepleriana (Ato V)
    if (p.archangelCrown > 0.01 && p.orbVisibility > 0.01) {
      const nArch = 12;
      for (let i = 0; i < nArch; i++) {
        const ang = (i / nArch) * Math.PI * 2 + t * 0.22;
        const r = 2.65;
        const apos = [Math.cos(ang) * r, Math.sin(ang * 2) * 0.28, Math.sin(ang) * r];
        this._drawStarburst(gl, apos, 0.62, [1.0, 0.96, 0.84], [0.95, 0.70, 0.22], p.archangelCrown * p.orbVisibility * 0.92, 0.85, t + i);
      }
    }

    // Coroa de Capela (Ato III) — nítida sobre as duas estrelas gigantes douradas
    if (p.act3 > 0.01) {
      this._drawStarburst(gl, [-9.2, 3.2, -12.8], 2.9, [1.0, 0.92, 0.72], [0.98, 0.60, 0.16], p.act3 * 0.82, 0.8, t);
    }

    // Faróis Crísticos Hierárquicos (Atos VI e VII) — elegantes e em escala
    const cosmicShow = clamp(p.act6 * 1.1 + p.act7, 0, 1);
    if (cosmicShow > 0.01) {
      const beacons = [
        { pos: [0, 0, 0], size: 3.1, pulse: 0 },
        { pos: [15.0, 2.8, -10.0], size: 2.5, pulse: 1.2 },
        { pos: [-16.0, 6.0, -14.0], size: 2.6, pulse: 2.1 },
        { pos: [0.0, -8.5, 0.0], size: 3.2, pulse: 3.1 },
        { pos: [12.0, -5.0, 18.0], size: 2.1, pulse: 4.0 },
        { pos: [-19.0, -3.5, 11.0], size: 2.2, pulse: 5.0 },
      ];
      for (const b of beacons) {
        const beat = 0.84 + 0.16 * Math.sin(t * 1.4 - b.pulse * (1 - p.harmonicWave));
        this._drawStarburst(gl, b.pos, b.size * (0.78 + 0.25 * p.cosmicZoom), [1.0, 0.96, 0.86], [0.96, 0.68, 0.22], cosmicShow * 0.84 * beat, 0.95, t);
      }
    }

    gl.depthMask(true);

    // ---------------------------------------------------------
    // PASS 2: Bright-Pass + Separable Ping-Pong Gaussian Bloom
    // ---------------------------------------------------------
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.bindVertexArray(g.vaos.emptyVao);

    // Bright pass -> bloomA
    gl.bindFramebuffer(gl.FRAMEBUFFER, g.bloomA.fbo);
    gl.viewport(0, 0, g.bloomA.width, g.bloomA.height);
    gl.useProgram(g.programs.brightProg);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, g.sceneFbo.tex);
    gl.uniform1i(g.uniforms.bright.uScene, 0);
    gl.uniform1f(g.uniforms.bright.uThreshold, g.useFloat ? 0.68 : 0.52);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    // 2 iterações H/V de blur separável para bloom cinematográfico aveludado
    gl.useProgram(g.programs.blurProg);
    gl.uniform1i(g.uniforms.blur.uTex, 0);
    for (let iter = 0; iter < 2; iter++) {
      // Horizontal: bloomA -> bloomB
      gl.bindFramebuffer(gl.FRAMEBUFFER, g.bloomB.fbo);
      gl.bindTexture(gl.TEXTURE_2D, g.bloomA.tex);
      gl.uniform2f(g.uniforms.blur.uDir, (1.0 + iter * 0.9) / g.bloomA.width, 0.0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // Vertical: bloomB -> bloomA
      gl.bindFramebuffer(gl.FRAMEBUFFER, g.bloomA.fbo);
      gl.bindTexture(gl.TEXTURE_2D, g.bloomB.tex);
      gl.uniform2f(g.uniforms.blur.uDir, 0.0, (1.0 + iter * 0.9) / g.bloomA.height);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // ---------------------------------------------------------
    // PASS 3: Composição Final (ACES Filmic + Vinheta)
    // ---------------------------------------------------------
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.width, this.height);
    gl.useProgram(g.programs.compProg);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, g.sceneFbo.tex);
    gl.uniform1i(g.uniforms.comp.uScene, 0);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, g.bloomA.tex);
    gl.uniform1i(g.uniforms.comp.uBloom, 1);
    gl.uniform1f(g.uniforms.comp.uBloomStrength, 0.56 + 0.16 * p.welcomeClimax + 0.12 * p.harmonicWave);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    gl.bindVertexArray(null);
  }

  _renderCanvas2D(sample) {
    const ctx = this.ctx2d;
    if (!ctx) return;
    const w = this.width;
    const h = this.height;
    const p = sample.params;
    const t = sample.time;

    // Fundo sideral editorial #050811 -> #0B1222
    const bg = ctx.createRadialGradient(w * 0.5, h * 0.5, w * 0.05, w * 0.5, h * 0.5, w * 0.72);
    bg.addColorStop(0, p.harmonicWave > 0.35 ? "#1A2438" : "#0B1222");
    bg.addColorStop(1, "#050811");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Onda harmônica Ato VII
    if (p.harmonicWave > 0.02) {
      ctx.save();
      ctx.strokeStyle = `rgba(232, 185, 84, ${0.18 * p.harmonicWave})`;
      ctx.lineWidth = 2;
      for (let i = 0; i < 6; i++) {
        const rad = ((t * 45 + i * 95) % (Math.max(w, h) * 0.85));
        ctx.beginPath();
        ctx.ellipse(w * 0.5, h * 0.5, rad, rad * 0.62, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
    }

    // Estrelas 3D -> 2D
    const stars = this.fallbackData?.stars || [];
    for (const s of stars) {
      const ang = t * 0.03;
      const rx = s.x * Math.cos(ang) - s.z * Math.sin(ang);
      const rz = s.x * Math.sin(ang) + s.z * Math.cos(ang);
      const pr = projectLabelToScreen([rx, s.y, rz], this.viewProjMat, w, h);
      if (!pr.visible) continue;
      ctx.fillStyle = s.hue > 0.55
        ? `rgba(232, 185, 84, ${0.28 + 0.65 * s.elev})`
        : `rgba(168, 208, 255, ${0.25 + 0.65 * s.elev})`;
      ctx.beginPath();
      ctx.arc(pr.x, pr.y, s.size * this.dpr, 0, Math.PI * 2);
      ctx.fill();
    }

    // Capela -> Terra (Ato III)
    if (p.act3 > 0.02) {
      const cap = projectLabelToScreen([-9.2, 3.2, -12.8], this.viewProjMat, w, h);
      const ear = projectLabelToScreen([0, 0.2, 0], this.viewProjMat, w, h);
      if (cap.visible && ear.visible) {
        ctx.save();
        ctx.strokeStyle = `rgba(148, 68, 40, ${0.46 * p.act3})`;
        ctx.lineWidth = 2 * this.dpr;
        ctx.beginPath();
        ctx.moveTo(cap.x, cap.y);
        ctx.quadraticCurveTo((cap.x + ear.x) * 0.5, Math.min(cap.y, ear.y) - 45 * this.dpr, ear.x, ear.y);
        ctx.stroke();

        const cg = ctx.createRadialGradient(cap.x, cap.y, 2, cap.x, cap.y, 44 * this.dpr);
        cg.addColorStop(0, "#FFF7DE");
        cg.addColorStop(0.4, `rgba(232, 185, 84, ${0.7 * p.act3})`);
        cg.addColorStop(1, "rgba(232, 185, 84, 0)");
        ctx.fillStyle = cg;
        ctx.beginPath();
        ctx.arc(cap.x, cap.y, 44 * this.dpr, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }

    // Orbe Central + Cristo + 12 Arcanjos
    if (p.orbVisibility > 0.02) {
      const c = projectLabelToScreen([0, 0, 0], this.viewProjMat, w, h);
      if (c.visible) {
        const rad = Math.max(18, Math.min(110, 420 / Math.max(2, c.depth))) * this.dpr;
        const og = ctx.createRadialGradient(c.x - rad * 0.25, c.y - rad * 0.25, rad * 0.1, c.x, c.y, rad);
        og.addColorStop(0, p.planetMaturity < 0.3 ? "#D97736" : "#A8D0FF");
        og.addColorStop(0.7, p.planetMaturity < 0.3 ? "#4A2312" : "#264673");
        og.addColorStop(1, "rgba(11, 18, 34, 0)");
        ctx.fillStyle = og;
        ctx.beginPath();
        ctx.arc(c.x, c.y, rad, 0, Math.PI * 2);
        ctx.fill();

        // Farol do Cristo
        const cp = projectLabelToScreen([0, 1.4, 0], this.viewProjMat, w, h);
        if (cp.visible) {
          const hg = ctx.createRadialGradient(cp.x, cp.y, 1, cp.x, cp.y, 38 * this.dpr);
          hg.addColorStop(0, "#FFFFFF");
          hg.addColorStop(0.35, "rgba(232, 185, 84, 0.85)");
          hg.addColorStop(1, "rgba(232, 185, 84, 0)");
          ctx.fillStyle = hg;
          ctx.beginPath();
          ctx.arc(cp.x, cp.y, 38 * this.dpr, 0, Math.PI * 2);
          ctx.fill();
        }

        // Coroa de 12 Arcanjos
        if (p.archangelCrown > 0.05) {
          for (let i = 0; i < 12; i++) {
            const ang = (i / 12) * Math.PI * 2 + t * 0.22;
            const ap = projectLabelToScreen([Math.cos(ang) * 2.65, Math.sin(ang * 2) * 0.28, Math.sin(ang) * 2.65], this.viewProjMat, w, h);
            if (!ap.visible) continue;
            ctx.fillStyle = `rgba(255, 240, 196, ${0.88 * p.archangelCrown})`;
            ctx.beginPath();
            ctx.arc(ap.x, ap.y, 3.6 * this.dpr, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
    }
  }

  /**
   * Projeta os rótulos espaciais do ato atual para a camada HTML (#cosmos-overlay).
   */
  getLabelAnchors(timeSeconds = this.currentTime) {
    const sample = sampleGuidedCamera(timeSeconds, this.roteiro);
    const actInfo = getActAtTime(timeSeconds, this.roteiro);
    const rawLabels = Array.isArray(actInfo.rotulos_cena) ? actInfo.rotulos_cena : [];
    const defaultLabels = DEFAULT_ACTS[sample.actIndex]?.rotulos_cena || [];
    const source = rawLabels.length > 0 ? rawLabels : defaultLabels;
    const cssW = this.width / Math.max(1, this.dpr);
    const cssH = this.height / Math.max(1, this.dpr);

    return source.map((item, idx) => {
      if (typeof item === "string") {
        const anchor = defaultLabels[idx]?.pos || [0, 1.5 - idx * 0.9, 0];
        const proj = projectLabelToScreen(anchor, this.viewProjMat, cssW, cssH);
        return { id: `${sample.actId}_lbl_${idx}`, text: item, ...proj };
      }
      const pos = item.pos ?? item.posicao ?? item.position ?? defaultLabels[idx]?.pos ?? [0, 0, 0];
      const text = item.texto ?? item.label ?? item.titulo ?? "";
      const proj = projectLabelToScreen(pos, this.viewProjMat, cssW, cssH);
      return { id: item.id || `${sample.actId}_lbl_${idx}`, text, ...proj };
    });
  }

  destroy() {
    this.pause();
    this.destroyed = true;

    if (this.gl && this.gpu) {
      const gl = this.gl;
      const freeFbo = (obj) => {
        if (!obj) return;
        if (obj.tex) gl.deleteTexture(obj.tex);
        if (obj.depth) gl.deleteRenderbuffer(obj.depth);
        if (obj.fbo) gl.deleteFramebuffer(obj.fbo);
      };
      freeFbo(this.gpu.sceneFbo);
      freeFbo(this.gpu.bloomA);
      freeFbo(this.gpu.bloomB);

      Object.values(this.gpu.programs).forEach((prog) => gl.deleteProgram(prog));
      Object.values(this.gpu.vaos).forEach((vao) => gl.deleteVertexArray(vao));
      Object.values(this.gpu.buffers).forEach((buf) => gl.deleteBuffer(buf));
    }

    this.gpu = null;
    this.gl = null;
    this.ctx2d = null;
  }
}
