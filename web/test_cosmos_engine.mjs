import test from "node:test";
import assert from "node:assert/strict";

import {
  COSMOS_DURATION_SECONDS,
  COSMOS_SCALES,
  DEFAULT_ACTS,
  CosmosEngine,
  clampOrbitState,
  detectRenderBackend,
  getActAtTime,
  getScaleProgress,
  projectLabelToScreen,
  sampleGuidedCamera,
} from "./static/cosmos_engine.js";

import {
  CosmosAudioController,
  DUCKING_GAIN_FACTOR,
  buildNarrationCueText,
  clampVolume,
  getAudioActMood,
  selectPtBrVoice,
} from "./static/cosmos_audio.js";

function assertFiniteVec3(vec, label) {
  assert.equal(Array.isArray(vec), true, `${label} deve ser array`);
  assert.equal(vec.length, 3, `${label} deve ter 3 componentes`);
  for (let i = 0; i < 3; i++) {
    assert.equal(Number.isFinite(vec[i]), true, `${label}[${i}] deve ser finito, recebeu ${vec[i]}`);
  }
}

function makeFakeAudioContext() {
  const calls = { resumed: 0, closed: 0, oscStarted: 0 };
  const makeParam = (initial = 0) => ({
    value: initial,
    setTargetAtTime(v) { this.value = v; },
    setValueAtTime(v) { this.value = v; },
    exponentialRampToValueAtTime(v) { this.value = v; },
  });
  return {
    calls,
    state: "suspended",
    currentTime: 0,
    destination: {},
    resume() {
      calls.resumed += 1;
      this.state = "running";
      return Promise.resolve();
    },
    close() {
      calls.closed += 1;
      this.state = "closed";
      return Promise.resolve();
    },
    createGain() {
      return { gain: makeParam(1), connect() {}, disconnect() {} };
    },
    createBiquadFilter() {
      return { type: "lowpass", frequency: makeParam(680), Q: makeParam(0.85), connect() {}, disconnect() {} };
    },
    createOscillator() {
      return {
        type: "sine",
        frequency: makeParam(220),
        connect() {},
        disconnect() {},
        start() { calls.oscStarted += 1; },
        stop() {},
      };
    },
  };
}

function makeFakeSpeechSynth(voices = [{ name: "Luciana", lang: "pt-BR" }]) {
  const events = { spoken: [], canceled: 0 };
  return {
    events,
    getVoices() { return voices; },
    speak(utt) { events.spoken.push(utt); },
    cancel() { events.canceled += 1; },
  };
}

// ---------------------------------------------------------------------------
// UT-008: Motor 3D (funções puras, câmera, clamp e fallback 2D)
// ---------------------------------------------------------------------------

test("UT-008: clampOrbitState protege contra NaN, Infinity e extremos ±1e9", () => {
  const extremeCases = [
    undefined,
    null,
    {},
    { distance: NaN, pitch: NaN, yaw: NaN, target: [NaN, Infinity, -Infinity] },
    { distance: 1e9, pitch: 1e9, yaw: 1e9, target: [1e9, -1e9, 1e9] },
    { distance: -1e9, pitch: -1e9, yaw: -1e9, target: [-500, 500, 0] },
    { distance: 0, pitch: 3.14, yaw: Infinity },
  ];

  for (let s = 0; s < COSMOS_SCALES.length; s++) {
    for (const input of extremeCases) {
      const out = clampOrbitState(input, s);
      assert.equal(Number.isFinite(out.distance), true);
      assert.ok(out.distance > 0, `distance deve ser > 0 na escala ${s}`);
      assert.ok(out.pitch >= -1.48 && out.pitch <= 1.48, `pitch fora de [-1.48, 1.48]: ${out.pitch}`);
      assert.equal(Number.isFinite(out.yaw), true);
      assert.ok(out.yaw >= -Math.PI && out.yaw <= Math.PI, `yaw fora de [-PI, PI]: ${out.yaw}`);
      assertFiniteVec3(out.target, "orbit.target");
    }
  }
});

test("UT-008: sampleGuidedCamera percorre suavemente os 7 atos (0..270s) sem NaN mesmo sem roteiro", () => {
  assert.equal(COSMOS_DURATION_SECONDS, 270);
  assert.equal(DEFAULT_ACTS.length, 7);
  assert.equal(COSMOS_SCALES.length, 8);

  const times = [-10, 0, 20, 40, 60, 80, 110, 130, 150, 170, 190, 205, 225, 245, 260, 270, 999, NaN];
  for (const t of times) {
    const cam = sampleGuidedCamera(t);
    assert.equal(Number.isFinite(cam.time), true);
    assert.ok(cam.time >= 0 && cam.time <= 270);
    assertFiniteVec3(cam.position, `cam.position@${t}`);
    assertFiniteVec3(cam.target, `cam.target@${t}`);
    assert.equal(Number.isFinite(cam.fov), true);
    assert.ok(cam.fov >= 28 && cam.fov <= 72);
    assert.ok(cam.scaleIndex >= 0 && cam.scaleIndex <= 7);
    assert.ok(cam.scaleProgress >= 0 && cam.scaleProgress <= 1);
    for (const [k, v] of Object.entries(cam.params)) {
      assert.equal(Number.isFinite(v), true, `params.${k} não finito em t=${t}`);
    }
  }

  // Verifica clímax de acolhimento no Ato III aos 110s
  const climax110 = sampleGuidedCamera(110);
  const start80 = sampleGuidedCamera(80);
  assert.ok(climax110.params.welcomeClimax > start80.params.welcomeClimax);

  // Verifica progressão monotônica de escala no Ato VI (205..245s)
  const sp205 = getScaleProgress(205);
  const sp225 = getScaleProgress(225);
  const sp245 = getScaleProgress(245);
  const sp270 = getScaleProgress(270);
  assert.ok(sp205 < sp225 && sp225 < sp245 && sp245 < sp270);
});

test("UT-008: getActAtTime mapeia os 7 atos contíguos corretamente", () => {
  assert.equal(getActAtTime(0).id, "ATO_1");
  assert.equal(getActAtTime(39.9).id, "ATO_1");
  assert.equal(getActAtTime(40).id, "ATO_2");
  assert.equal(getActAtTime(80).id, "ATO_3");
  assert.equal(getActAtTime(130).id, "ATO_4");
  assert.equal(getActAtTime(170).id, "ATO_5");
  assert.equal(getActAtTime(205).id, "ATO_6");
  assert.equal(getActAtTime(245).id, "ATO_7");
  assert.equal(getActAtTime(270).id, "ATO_7");
});

test("UT-008: detectRenderBackend seleciona canvas2d quando webgl2 é null (US-002.EC-1)", () => {
  assert.equal(detectRenderBackend(null), "canvas2d");
  assert.equal(detectRenderBackend({}), "canvas2d");
  assert.equal(detectRenderBackend({ getContext: (name) => (name === "webgl2" ? null : {}) }), "canvas2d");
  assert.equal(detectRenderBackend({ getContext: () => { throw new Error("disabled"); } }), "canvas2d");
  assert.equal(detectRenderBackend({ getContext: (name) => (name === "webgl2" ? { version: 2 } : null) }), "webgl2");

  // Instância real de CosmosEngine com canvas sem webgl2 degrada com segurança para Canvas 2D
  const fake2d = {
    createRadialGradient: () => ({ addColorStop() {} }),
    fillRect() {}, beginPath() {}, ellipse() {}, stroke() {}, arc() {}, fill() {},
    moveTo() {}, quadraticCurveTo() {}, save() {}, restore() {},
  };
  const fakeCanvas = {
    width: 640,
    height: 360,
    getContext: (name) => (name === "webgl2" ? null : name === "2d" ? fake2d : null),
  };
  const engine = new CosmosEngine(fakeCanvas, { deterministic: true });
  assert.equal(engine.backend, "canvas2d");
  assert.equal(engine.webgl2Unavailable, true);
  engine.applyZoomDelta(1e9);
  engine.applyOrbitDelta(1e6, -1e6);
  assert.ok(Number.isFinite(engine.orbit.distance) && Number.isFinite(engine.orbit.pitch));
  const anchors = engine.getLabelAnchors(95);
  assert.ok(anchors.length >= 1);
  engine.destroy();
});

test("UT-008: projectLabelToScreen projeta centro da tela e descarta pontos atrás da câmera", () => {
  const identity = new Float32Array([
    1, 0, 0, 0,
    0, 1, 0, 0,
    0, 0, 1, 0,
    0, 0, 0, 1,
  ]);
  const center = projectLabelToScreen([0, 0, 0], identity, 1280, 720);
  assert.equal(center.visible, true);
  assert.equal(Math.round(center.x), 640);
  assert.equal(Math.round(center.y), 360);

  const behind = projectLabelToScreen([0, 0, 0], new Float32Array(16), 1280, 720);
  assert.equal(behind.visible, false);
});

// ---------------------------------------------------------------------------
// UT-009: Controlador de Áudio Web (narrationEnabled=false, sem autoplay, pause)
// ---------------------------------------------------------------------------

test("UT-009: narrationEnabled inicia false e nenhum AudioContext é criado antes de play()", () => {
  let ctxCreated = 0;
  const speech = makeFakeSpeechSynth();
  const audio = new CosmosAudioController({
    audioContextFactory: () => {
      ctxCreated += 1;
      return makeFakeAudioContext();
    },
    speechSynthesis: speech,
    utteranceFactory: (text) => ({ text, lang: "", rate: 1, pitch: 1, volume: 1 }),
  });

  const initial = audio.getState();
  assert.equal(initial.narrationEnabled, false);
  assert.equal(initial.playing, false);
  assert.equal(initial.audioContextCreated, false);
  assert.equal(ctxCreated, 0);
  assert.equal(speech.events.spoken.length, 0);

  // Mesmo alterando volume/seek/narration antes de play(), não deve criar AudioContext
  audio.setVolume(0.6);
  audio.seek(95);
  audio.setNarrationEnabled(true);
  assert.equal(ctxCreated, 0);
  assert.equal(speech.events.spoken.length, 0);

  // Apenas play() explícito inicia o contexto
  audio.setNarrationEnabled(false);
  audio.play();
  assert.equal(ctxCreated, 1);
  assert.equal(audio.getState().playing, true);
  assert.equal(audio.getState().ducked, false);

  // Ativar narração durante play() dispara speechSynthesis pt-BR e ducking (-7 dB)
  audio.setNarrationEnabled(true);
  assert.equal(speech.events.spoken.length, 1);
  assert.equal(speech.events.spoken[0].lang, "pt-BR");
  assert.equal(audio.getState().ducked, true);
  assert.ok(audio.musicBus.gain.value <= DUCKING_GAIN_FACTOR + 0.01);

  // Desativar narração cancela fala imediatamente e restaura volume
  audio.setNarrationEnabled(false);
  assert.ok(speech.events.canceled >= 1);
  assert.equal(audio.getState().ducked, false);
  assert.equal(audio.musicBus.gain.value, 1.0);

  // pause() interrompe imediatamente áudio, scheduler e síntese (US-002.EC-2)
  const cancelsBefore = speech.events.canceled;
  audio.pause();
  assert.equal(audio.getState().playing, false);
  assert.ok(speech.events.canceled > cancelsBefore);
  assert.equal(audio.masterGain.gain.value, 0.0);

  audio.destroy();
});

test("UT-009: aviso discreto quando não há voz pt-BR e crossfade com mídia pré-renderizada", () => {
  const notices = [];
  const speechNoPt = makeFakeSpeechSynth([{ name: "English", lang: "en-US" }]);
  const audio = new CosmosAudioController({
    audioContextFactory: () => makeFakeAudioContext(),
    speechSynthesis: speechNoPt,
    utteranceFactory: (text) => ({ text, lang: "", rate: 1, pitch: 1, volume: 1 }),
    onNotice: (n) => notices.push(n),
  });

  audio.setNarrationEnabled(true);
  audio.play();
  assert.equal(notices.length, 1);
  audio.pause();

  // Streaming pré-renderizado desabilita fallback procedural
  const fakeEls = [];
  audio.destroy();
  const audio2 = new CosmosAudioController({
    trilhaOrquestralUrl: "/api/cosmos/midia/trilha_orquestral",
    trilhaNarradaUrl: "/api/cosmos/midia/trilha_narrada",
    audioElementFactory: (url) => {
      const el = { url, paused: true, volume: 1, currentTime: 0, play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; } };
      fakeEls.push(el);
      return el;
    },
    speechSynthesis: null,
  });
  audio2.play();
  assert.equal(audio2.getMode(), "media_orquestral");
  assert.equal(audio2.getState().audioContextCreated, false);
  audio2.setNarrationEnabled(true);
  assert.equal(audio2.getMode(), "media_narrada");
  audio2.pause();
  assert.ok(fakeEls.every((e) => e.paused));
  audio2.destroy();
});

test("UT-009: helpers puros de áudio (volume, tonalidade por ato, voz pt-BR, narração)", () => {
  assert.equal(clampVolume(-5), 0);
  assert.equal(clampVolume(2), 1);
  assert.equal(clampVolume(NaN, 0.5), 0.5);
  assert.equal(getAudioActMood(10).key, "D Lydian");
  assert.equal(getAudioActMood(95).key, "B Minor");
  assert.equal(getAudioActMood(115).key, "D Major");
  assert.equal(selectPtBrVoice([{ lang: "en-US" }, { lang: "pt-BR", name: "BR" }]).name, "BR");
  assert.equal(selectPtBrVoice([{ lang: "en-US" }]), null);
  assert.ok(buildNarrationCueText({ id: "ATO_3" }).includes("Capela"));
});
