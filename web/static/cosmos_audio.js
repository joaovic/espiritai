/**
 * A Sinfonia das Moradas — Controlador de Áudio Orquestral/Espacial & Narração
 * ES Module nativo zero-dependência (CC0 / Síntese procedural original).
 *
 * Não instancia AudioContext nem acessa window/speechSynthesis no carregamento
 * do módulo para permanecer 100% testável em Node.js (UT-009).
 */

import { COSMOS_DURATION_SECONDS, getActAtTime } from "./cosmos_engine.js";

// -7 dB de atenuação suave (ducking) durante a narração
export const DUCKING_GAIN_FACTOR = Math.pow(10, -7 / 20); // ~0.4467

const DEFAULT_NARRATIONS = {
  ATO_1: "Nos primórdios luminosos de um universo em contínua expansão, a criação divina jamais cessa. Nebulosas condensam-se em novos sóis e berçários de mundos.",
  ATO_2: "Em torno do jovem orbe em formação, o Cristo Planetário e seus trabalhadores estabilizam a atmosfera enquanto novas centelhas espirituais continuam a ser criadas.",
  ATO_3: "No sistema binário de Capela, um mundo ascende à regeneração. Espíritos exilados, preservando seu brilho intelectual, são acolhidos pela misericórdia do Cristo da Terra.",
  ATO_4: "Das esferas superiores, caravanas de Espíritos missionários descem voluntariamente aos mundos menos adiantados, irradiando ondas de intelecto e moral.",
  ATO_5: "Cercado pela coroa luminosa dos Arcanjos, o Cristo mantém fios invisíveis de amor ligando cada centelha do rebanho ao Pai.",
  ATO_6: "Da esfera planetária à Via Láctea, ao Grupo Local, ao Aglomerado de Virgem e a Laniakea, uma hierarquia luminosa de inteligências sustenta o equilíbrio cósmico.",
  ATO_7: "Bilhões de mundos e humanidades evoluem em harmonia sob a onda criadora onipresente de Deus, em criação perpétua.",
};

// Progressão harmônica em Ré Lídio / Ré Maior (modulação para Si menor no Ato III 80..110s)
const ACT_HARMONIES = [
  { id: "ATO_1", key: "D Lydian", rootHz: 146.83, chordHz: [146.83, 220.0, 293.66, 369.99, 415.30] }, // Dmaj7#11 suave
  { id: "ATO_2", key: "D Major", rootHz: 146.83, chordHz: [146.83, 220.0, 293.66, 329.63, 369.99] },  // Dadd9
  { id: "ATO_3_EXILE", key: "B Minor", rootHz: 123.47, chordHz: [123.47, 185.0, 246.94, 293.66, 369.99] }, // Bm9 (80..110s)
  { id: "ATO_3_WELCOME", key: "D Major", rootHz: 146.83, chordHz: [146.83, 220.0, 293.66, 369.99, 440.0] }, // D luminoso (110..130s)
  { id: "ATO_4", key: "G Lydian", rootHz: 196.0, chordHz: [196.0, 246.94, 293.66, 369.99, 493.88] },  // Gmaj7
  { id: "ATO_5", key: "A Major", rootHz: 220.0, chordHz: [146.83, 220.0, 277.18, 329.63, 440.0] },   // D/A -> A
  { id: "ATO_6", key: "D Lydian", rootHz: 146.83, chordHz: [146.83, 220.0, 293.66, 369.99, 415.30, 587.33] }, // Expansão ampla
  { id: "ATO_7", key: "D Major", rootHz: 146.83, chordHz: [146.83, 220.0, 293.66, 369.99, 440.0, 587.33] },   // Plenitude harmônica
];

/**
 * Normaliza volume para [0..1] protegendo contra NaN/Infinity/undefined.
 */
export function clampVolume(value, fallback = 0.78) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  if (n < 0) return 0;
  if (n > 1) return 1;
  return n;
}

/**
 * Retorna a tonalidade/acorde procedural correspondente ao instante da jornada.
 */
export function getAudioActMood(timeSeconds) {
  const t = Number.isFinite(Number(timeSeconds)) ? Math.max(0, Math.min(COSMOS_DURATION_SECONDS, Number(timeSeconds))) : 0;
  if (t < 40) return ACT_HARMONIES[0];
  if (t < 80) return ACT_HARMONIES[1];
  if (t < 110) return ACT_HARMONIES[2];
  if (t < 130) return ACT_HARMONIES[3];
  if (t < 170) return ACT_HARMONIES[4];
  if (t < 205) return ACT_HARMONIES[5];
  if (t < 245) return ACT_HARMONIES[6];
  return ACT_HARMONIES[7];
}

/**
 * Seleciona a melhor voz pt-BR disponível no speechSynthesis.
 */
export function selectPtBrVoice(voices) {
  if (!Array.isArray(voices) || voices.length === 0) return null;
  const exact = voices.find((v) => /^pt[-_]?br$/i.test(String(v?.lang || "")));
  if (exact) return exact;
  const generic = voices.find((v) => /^pt/i.test(String(v?.lang || "")));
  return generic || null;
}

/**
 * Extrai o texto de narração do ato atual.
 */
export function buildNarrationCueText(act) {
  if (!act || typeof act !== "object") return "";
  const direct = String(act.narracao_ptbr || act.narracao || "").trim();
  if (direct) return direct;
  return DEFAULT_NARRATIONS[act.id] || "";
}

// ---------------------------------------------------------------------------
// Controlador principal CosmosAudioController
// ---------------------------------------------------------------------------

export class CosmosAudioController {
  constructor(options = {}) {
    this.options = options || {};
    this.roteiro = this.options.roteiro || null;
    this.onStateChange = typeof this.options.onStateChange === "function" ? this.options.onStateChange : null;
    this.onNotice = typeof this.options.onNotice === "function" ? this.options.onNotice : null;

    // Estado inicial obrigatório (US-004.AC-1): narração desligada por padrão!
    this.narrationEnabled = false;
    this.playing = false;
    this.volume = clampVolume(this.options.volume, 0.78);
    this.currentTime = 0;
    this.ducked = false;
    this.destroyed = false;

    this.mediaUrls = {
      trilhaOrquestralUrl: this.options.trilhaOrquestralUrl || null,
      trilhaNarradaUrl: this.options.trilhaNarradaUrl || null,
    };

    // Injeção de dependências opcional (permite testes puros em Node.js)
    this._audioContextFactory = this.options.audioContextFactory || null;
    this._audioElementFactory = this.options.audioElementFactory || null;
    this._speechSynth =
      "speechSynthesis" in this.options
        ? this.options.speechSynthesis
        : typeof globalThis.speechSynthesis !== "undefined"
          ? globalThis.speechSynthesis
          : null;
    this._utteranceFactory =
      this.options.utteranceFactory ||
      (typeof globalThis.SpeechSynthesisUtterance === "function"
        ? (text) => new globalThis.SpeechSynthesisUtterance(text)
        : null);

    // Zero criação/ativação de AudioContext antes de play() explícito (US-004.EC-2)!
    this.audioCtx = null;
    this.masterGain = null;
    this.musicBus = null;
    this.synthPadOscs = [];
    this.synthFilter = null;
    this.synthSchedulerId = null;
    this.lastChordId = null;
    this.lastSpokenActId = null;

    this.elOrquestral = null;
    this.elNarrada = null;
    this.crossfadeTimer = null;
    this.noticeShownNoVoice = false;
    this._lastDriftCheckTs = 0;
  }

  _emitState() {
    if (this.onStateChange) {
      this.onStateChange(this.getState());
    }
  }

  _emitNotice(message, level = "info") {
    if (this.onNotice && message) {
      this.onNotice({ message, level });
    }
  }

  getMode() {
    if (this.mediaUrls.trilhaOrquestralUrl) {
      return this.narrationEnabled && this.mediaUrls.trilhaNarradaUrl ? "media_narrada" : "media_orquestral";
    }
    return "procedural_webaudio";
  }

  getState() {
    const act = getActAtTime(this.currentTime, this.roteiro);
    return {
      playing: this.playing,
      narrationEnabled: this.narrationEnabled,
      volume: this.volume,
      ducked: this.ducked,
      mode: this.getMode(),
      currentTime: this.currentTime,
      currentActId: act.id,
      audioContextCreated: Boolean(this.audioCtx),
      hasMediaOrquestral: Boolean(this.mediaUrls.trilhaOrquestralUrl),
      hasMediaNarrada: Boolean(this.mediaUrls.trilhaNarradaUrl),
    };
  }

  setRoteiro(roteiro) {
    this.roteiro = roteiro || null;
  }

  setMediaAvailability({ trilhaOrquestralUrl = null, trilhaNarradaUrl = null } = {}) {
    this.mediaUrls = {
      trilhaOrquestralUrl: trilhaOrquestralUrl || null,
      trilhaNarradaUrl: trilhaNarradaUrl || null,
    };
    if (this.playing) {
      this._syncActiveOutput();
    }
    this._emitState();
  }

  _ensureAudioContext() {
    if (this.audioCtx) return this.audioCtx;
    let ctx = null;
    if (typeof this._audioContextFactory === "function") {
      ctx = this._audioContextFactory();
    } else if (typeof globalThis.AudioContext === "function") {
      ctx = new globalThis.AudioContext();
    } else if (typeof globalThis.webkitAudioContext === "function") {
      ctx = new globalThis.webkitAudioContext();
    }
    if (!ctx) return null;

    this.audioCtx = ctx;
    if (typeof ctx.createGain === "function") {
      this.masterGain = ctx.createGain();
      this.musicBus = ctx.createGain();
      this.musicBus.gain.value = this.ducked ? DUCKING_GAIN_FACTOR : 1.0;
      this.masterGain.gain.value = this.volume;
      this.musicBus.connect(this.masterGain);
      this.masterGain.connect(ctx.destination);
    }
    return ctx;
  }

  _ensureMediaElements() {
    const makeEl = (url) => {
      if (!url) return null;
      const el = typeof this._audioElementFactory === "function"
        ? this._audioElementFactory(url)
        : typeof globalThis.Audio === "function"
          ? new globalThis.Audio(url)
          : null;
      if (!el) return null;
      el.preload = "auto";
      el.loop = false;
      try {
        el.currentTime = this.currentTime;
      } catch {
        // Ignora caso metadata ainda não esteja pronta
      }
      return el;
    };

    if (this.mediaUrls.trilhaOrquestralUrl && !this.elOrquestral) {
      this.elOrquestral = makeEl(this.mediaUrls.trilhaOrquestralUrl);
    }
    if (this.mediaUrls.trilhaNarradaUrl && !this.elNarrada) {
      this.elNarrada = makeEl(this.mediaUrls.trilhaNarradaUrl);
    }
  }

  _clearCrossfade() {
    if (this.crossfadeTimer !== null) {
      clearInterval(this.crossfadeTimer);
      this.crossfadeTimer = null;
    }
  }

  _crossfadeMedia(toNarrated) {
    this._clearCrossfade();
    if (!this.elOrquestral && !this.elNarrada) return;
    const steps = 10;
    let step = 0;
    const apply = (alpha) => {
      if (this.elOrquestral) {
        this.elOrquestral.volume = clampVolume(this.volume * (1 - alpha), 0);
      }
      if (this.elNarrada) {
        this.elNarrada.volume = clampVolume(this.volume * alpha, 0);
      }
    };
    const startAlpha = toNarrated ? 0 : 1;
    const endAlpha = toNarrated ? 1 : 0;
    apply(startAlpha);
    this.crossfadeTimer = setInterval(() => {
      step += 1;
      const frac = Math.min(1, step / steps);
      apply(startAlpha + (endAlpha - startAlpha) * frac);
      if (frac >= 1) this._clearCrossfade();
    }, 35);
  }

  _setDucking(active) {
    this.ducked = Boolean(active);
    const targetGain = this.ducked ? DUCKING_GAIN_FACTOR : 1.0;
    if (this.musicBus && this.audioCtx) {
      const now = this.audioCtx.currentTime || 0;
      if (typeof this.musicBus.gain.setTargetAtTime === "function") {
        this.musicBus.gain.setTargetAtTime(targetGain, now, 0.14);
      } else {
        this.musicBus.gain.value = targetGain;
      }
    }
    if (this.elOrquestral && !this.elNarrada) {
      this.elOrquestral.volume = clampVolume(this.volume * targetGain, 0);
    }
  }

  _startProceduralSynth() {
    const ctx = this._ensureAudioContext();
    if (!ctx || typeof ctx.createOscillator !== "function" || !this.musicBus) return;

    if (this.synthPadOscs.length === 0) {
      // Filtro passa-baixa sedoso estilo ensemble de cordas/coral espacial
      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 680;
      filter.Q.value = 0.85;
      filter.connect(this.musicBus);
      this.synthFilter = filter;

      const mood = getAudioActMood(this.currentTime);
      this.lastChordId = mood.id;

      // 6 vozes aditivas suaves com leve desafinação estéreo/coral
      const numVoices = 6;
      for (let i = 0; i < numVoices; i++) {
        const osc = ctx.createOscillator();
        const vGain = ctx.createGain();
        osc.type = i % 2 === 0 ? "triangle" : "sine";
        const freq = mood.chordHz[i % mood.chordHz.length];
        osc.frequency.value = freq * (1 + (i - 2.5) * 0.0022);
        vGain.gain.value = i < 2 ? 0.085 : 0.052;
        osc.connect(vGain);
        vGain.connect(filter);
        osc.start();
        this.synthPadOscs.push({ osc, gain: vGain });
      }
    }

    if (this.masterGain && typeof this.masterGain.gain.setTargetAtTime === "function") {
      this.masterGain.gain.setTargetAtTime(this.volume, ctx.currentTime || 0, 0.12);
    }

    if (this.synthSchedulerId === null) {
      this.synthSchedulerId = setInterval(() => {
        if (!this.playing || !this.audioCtx) return;
        this._updateProceduralHarmony(this.currentTime);
      }, 900);
    }
  }

  _updateProceduralHarmony(timeSeconds) {
    if (!this.audioCtx || this.synthPadOscs.length === 0) return;
    const mood = getAudioActMood(timeSeconds);
    const now = this.audioCtx.currentTime || 0;

    if (mood.id !== this.lastChordId) {
      this.lastChordId = mood.id;
      for (let i = 0; i < this.synthPadOscs.length; i++) {
        const voice = this.synthPadOscs[i];
        const freq = mood.chordHz[i % mood.chordHz.length] * (1 + (i - 2.5) * 0.0022);
        if (typeof voice.osc.frequency.setTargetAtTime === "function") {
          voice.osc.frequency.setTargetAtTime(freq, now, 0.85);
        } else {
          voice.osc.frequency.value = freq;
        }
      }
      if (this.synthFilter && typeof this.synthFilter.frequency.setTargetAtTime === "function") {
        // Respiração tímbrica mais íntima no Ato III (exílio), mais aberta nos Atos VI–VII
        const cutoff = mood.id === "ATO_3_EXILE" ? 520 : mood.id === "ATO_7" ? 1150 : 780;
        this.synthFilter.frequency.setTargetAtTime(cutoff, now, 1.1);
      }
    }

    // Harpa / sino cristalino ocasional (síntese aditiva simples)
    if (typeof this.audioCtx.createOscillator === "function" && this.musicBus) {
      const noteIdx = Math.floor(timeSeconds * 0.7) % mood.chordHz.length;
      const harp = this.audioCtx.createOscillator();
      const env = this.audioCtx.createGain();
      harp.type = "sine";
      harp.frequency.value = mood.chordHz[noteIdx] * 2.0;
      env.gain.setValueAtTime(0.0001, now);
      env.gain.exponentialRampToValueAtTime(0.038, now + 0.06);
      env.gain.exponentialRampToValueAtTime(0.0001, now + 2.4);
      harp.connect(env);
      env.connect(this.musicBus);
      harp.start(now);
      harp.stop(now + 2.5);
    }
  }

  _stopProceduralSynth() {
    if (this.synthSchedulerId !== null) {
      clearInterval(this.synthSchedulerId);
      this.synthSchedulerId = null;
    }
    if (this.masterGain && this.audioCtx) {
      const now = this.audioCtx.currentTime || 0;
      if (typeof this.masterGain.gain.setTargetAtTime === "function") {
        this.masterGain.gain.setTargetAtTime(0.0, now, 0.04);
      } else {
        this.masterGain.gain.value = 0.0;
      }
    }
  }

  _stopSpeech() {
    if (this._speechSynth && typeof this._speechSynth.cancel === "function") {
      try {
        this._speechSynth.cancel();
      } catch {
        // Ignora erro silencioso de speechSynthesis em ambientes restritos
      }
    }
    this._setDucking(false);
    this.lastSpokenActId = null;
  }

  _speakCurrentActIfNeeded() {
    if (!this.playing || !this.narrationEnabled || this.mediaUrls.trilhaNarradaUrl) {
      return;
    }
    const act = getActAtTime(this.currentTime, this.roteiro);
    if (act.id === this.lastSpokenActId) return;

    if (!this._speechSynth || typeof this._speechSynth.speak !== "function" || !this._utteranceFactory) {
      if (!this.noticeShownNoVoice) {
        this.noticeShownNoVoice = true;
        this._emitNotice("Narração por voz indisponível neste navegador (gere a trilha narrada via CLI ou ative síntese pt-BR).", "warning");
      }
      return;
    }

    const voices = typeof this._speechSynth.getVoices === "function" ? this._speechSynth.getVoices() : [];
    const ptVoice = selectPtBrVoice(voices);
    if (voices.length > 0 && !ptVoice && !this.noticeShownNoVoice) {
      this.noticeShownNoVoice = true;
      this._emitNotice("Nenhuma voz pt-BR encontrada no navegador; usando voz padrão do sistema.", "info");
    }

    const text = buildNarrationCueText(act);
    if (!text) return;

    try {
      if (typeof this._speechSynth.cancel === "function") {
        this._speechSynth.cancel();
      }
      const utt = this._utteranceFactory(text);
      utt.lang = "pt-BR";
      utt.rate = 0.94;
      utt.pitch = 0.98;
      utt.volume = this.volume;
      if (ptVoice) utt.voice = ptVoice;
      utt.onend = () => {
        if (this.lastSpokenActId === act.id) {
          this._setDucking(false);
        }
      };
      utt.onerror = () => {
        this._setDucking(false);
      };
      this.lastSpokenActId = act.id;
      this._setDucking(true);
      this._speechSynth.speak(utt);
    } catch {
      this._setDucking(false);
    }
  }

  _syncActiveOutput() {
    if (!this.playing) return;

    if (this.mediaUrls.trilhaOrquestralUrl) {
      this._stopProceduralSynth();
      this._ensureMediaElements();
      if (this.elOrquestral) {
        this.elOrquestral.play?.()?.catch?.(() => {});
      }
      if (this.elNarrada) {
        this.elNarrada.play?.()?.catch?.(() => {});
      }
      if (this.narrationEnabled && this.mediaUrls.trilhaNarradaUrl) {
        this._stopSpeech();
        this._crossfadeMedia(true);
      } else {
        this._crossfadeMedia(false);
        if (this.narrationEnabled) {
          this._speakCurrentActIfNeeded();
        } else {
          this._stopSpeech();
        }
      }
    } else {
      // Fallback procedural Web Audio API (US-004.EC-1)
      this._startProceduralSynth();
      if (this.narrationEnabled) {
        this._speakCurrentActIfNeeded();
      } else {
        this._stopSpeech();
      }
    }
  }

  // -------------------------------------------------------------------------
  // API Pública
  // -------------------------------------------------------------------------

  play() {
    if (this.destroyed) return;
    this.playing = true;

    if (!this.mediaUrls.trilhaOrquestralUrl) {
      const ctx = this._ensureAudioContext();
      if (ctx && ctx.state === "suspended" && typeof ctx.resume === "function") {
        Promise.resolve(ctx.resume()).catch(() => {});
      }
    }

    this._syncActiveOutput();
    this._emitState();
  }

  pause() {
    this.playing = false;
    this._clearCrossfade();
    this._stopSpeech();
    this._stopProceduralSynth();

    if (this.elOrquestral && typeof this.elOrquestral.pause === "function") {
      try {
        this.elOrquestral.pause();
      } catch {
        // noop
      }
    }
    if (this.elNarrada && typeof this.elNarrada.pause === "function") {
      try {
        this.elNarrada.pause();
      } catch {
        // noop
      }
    }

    this._emitState();
  }

  seek(timeSeconds) {
    const t = Math.max(0, Math.min(COSMOS_DURATION_SECONDS, Number.isFinite(Number(timeSeconds)) ? Number(timeSeconds) : 0));
    const prevAct = getActAtTime(this.currentTime, this.roteiro).id;
    this.currentTime = t;
    const nextAct = getActAtTime(this.currentTime, this.roteiro).id;

    if (this.elOrquestral) {
      try { this.elOrquestral.currentTime = t; } catch { /* noop */ }
    }
    if (this.elNarrada) {
      try { this.elNarrada.currentTime = t; } catch { /* noop */ }
    }

    if (prevAct !== nextAct) {
      this._updateProceduralHarmony(t);
      if (this.playing && this.narrationEnabled && !this.mediaUrls.trilhaNarradaUrl) {
        this.lastSpokenActId = null;
        this._speakCurrentActIfNeeded();
      }
    }
  }

  /**
   * Sincroniza o tempo corrente a partir do loop visual (sem forçar seek em HTML audio).
   */
  syncTime(timeSeconds) {
    const t = Math.max(0, Math.min(COSMOS_DURATION_SECONDS, Number.isFinite(Number(timeSeconds)) ? Number(timeSeconds) : 0));
    const prevAct = getActAtTime(this.currentTime, this.roteiro).id;
    this.currentTime = t;
    const nextAct = getActAtTime(t, this.roteiro).id;

    if (this.playing && this.elOrquestral && this.elNarrada) {
      const now = typeof performance !== "undefined" ? performance.now() : Date.now();
      if (now - this._lastDriftCheckTs >= 1500) {
        this._lastDriftCheckTs = now;
        const orq = this.elOrquestral;
        const nar = this.elNarrada;
        const ready =
          Number(orq.readyState) >= 2 &&
          Number(nar.readyState) >= 2 &&
          !orq.seeking &&
          !nar.seeking;
        if (ready && Number.isFinite(orq.currentTime) && Number.isFinite(nar.currentTime)) {
          if (Math.abs(orq.currentTime - nar.currentTime) > 0.18) {
            const useNarration = this.narrationEnabled && Boolean(this.mediaUrls.trilhaNarradaUrl);
            const active = useNarration ? nar : orq;
            const inactive = useNarration ? orq : nar;
            try {
              inactive.currentTime = active.currentTime;
            } catch {
              // Ignora erro transitório de seek em buffering
            }
          }
        }
      }
    }

    if (this.playing && prevAct !== nextAct) {
      this._updateProceduralHarmony(t);
      if (this.narrationEnabled && !this.mediaUrls.trilhaNarradaUrl) {
        this.lastSpokenActId = null;
        this._speakCurrentActIfNeeded();
      }
    }
  }

  setVolume(value) {
    this.volume = clampVolume(value, this.volume);
    const effectiveMusic = this.volume * (this.ducked ? DUCKING_GAIN_FACTOR : 1.0);
    if (this.masterGain && this.audioCtx) {
      const now = this.audioCtx.currentTime || 0;
      if (typeof this.masterGain.gain.setTargetAtTime === "function") {
        this.masterGain.gain.setTargetAtTime(this.volume, now, 0.05);
      } else {
        this.masterGain.gain.value = this.volume;
      }
    }
    if (this.elOrquestral && !(this.narrationEnabled && this.elNarrada)) {
      this.elOrquestral.volume = clampVolume(effectiveMusic, 0);
    }
    if (this.elNarrada && this.narrationEnabled) {
      this.elNarrada.volume = clampVolume(this.volume, 0);
    }
    this._emitState();
  }

  setNarrationEnabled(enabled) {
    this.narrationEnabled = Boolean(enabled);
    if (!this.narrationEnabled) {
      this._stopSpeech();
      if (this.elOrquestral || this.elNarrada) {
        this._crossfadeMedia(false);
      }
    } else if (this.playing) {
      if (this.mediaUrls.trilhaNarradaUrl) {
        this._stopSpeech();
        this._crossfadeMedia(true);
      } else {
        this.lastSpokenActId = null;
        this._speakCurrentActIfNeeded();
      }
    }
    this._emitState();
  }

  destroy() {
    this.pause();
    this.destroyed = true;

    for (const v of this.synthPadOscs) {
      try { v.osc.stop(); } catch { /* noop */ }
      try { v.osc.disconnect(); } catch { /* noop */ }
    }
    this.synthPadOscs = [];

    if (this.audioCtx && typeof this.audioCtx.close === "function") {
      try {
        Promise.resolve(this.audioCtx.close()).catch(() => {});
      } catch {
        // noop
      }
    }
    this.audioCtx = null;
    this.masterGain = null;
    this.musicBus = null;
    this.synthFilter = null;
    this.elOrquestral = null;
    this.elNarrada = null;
  }
}
