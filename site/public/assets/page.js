// ================================================================
// Rediscover Ainu — the scroll build's glue.
//   1. lazy GLB viewers that free their WebGL context when scrolled
//      away (hero cabinet is scroll-spun; cast + close are drag
//      turntables; everything falls back to its poster),
//   2. the cast exhibit (one viewer, the list swaps the model),
//   3. honest verify-state publishers for the two bespoke stages
//      (hero cabinet angle, carve gauge depth — both functions of
//      scroll, never of ambient animation),
//   4. the EN / JA / SK switcher for hero + close strings.
// three.js arrives through the import map in index.astro.
// ================================================================

import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { GLTFLoader } from './vendor/GLTFLoader.js';
import { DRACOLoader } from './vendor/DRACOLoader.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

const ROOT = document.documentElement;
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const COARSE = matchMedia('(pointer: coarse)').matches;
const AUTO_ROTATE = !REDUCED && ROOT.dataset.motion !== 'off';

/* ----------------------------------------------------------------
   GLB viewers
   ---------------------------------------------------------------- */

const draco = new DRACOLoader();
draco.setDecoderPath('models/draco/');
const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(draco);

function environmentFor(renderer) {
  // One PMREM environment per renderer context (GPU resources are
  // context-bound, so each viewer builds its own and frees its own).
  const pmrem = new THREE.PMREMGenerator(renderer);
  const texture = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  return { texture, pmrem };
}

function frameObject(camera, object, fov, margin, aspect) {
  const box = new THREE.Box3().setFromObject(object);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const vFov = THREE.MathUtils.degToRad(fov);
  const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
  const dist = Math.max(
    (size.y / 2) / Math.tan(vFov / 2),
    (size.x / 2) / Math.tan(hFov / 2)
  ) * margin;
  camera.fov = fov;
  camera.near = Math.max(dist / 50, 0.01);
  camera.far = dist * 20;
  camera.aspect = aspect;
  camera.position.set(center.x, center.y + size.y * 0.04, center.z + dist);
  camera.lookAt(center.x, center.y, center.z);
  camera.updateProjectionMatrix();
  return { center, size, dist };
}

function createViewer(frame) {
  const src = frame.dataset.product;
  const scrollSpun = frame.dataset.viewMode === 'scroll';
  const fov = Number(frame.dataset.viewFov || 30);
  const margin = Number(frame.dataset.viewMargin || 1.22);
  const speed = Number(frame.dataset.viewRotate || 0.7);
  const bgNone = frame.dataset.viewBg === 'none'; // float on the page ground
  const bgHex = frame.dataset.viewBg || '#0A0806';
  const poster = frame.querySelector('.view__poster');
  const canvas = document.createElement('canvas');
  canvas.className = 'view__canvas';
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', frame.dataset.viewLabel || '3D view');
  canvas.addEventListener('webglcontextlost', () => {
    if (poster) poster.style.visibility = ''; // the still returns when the GL context dies
  });
  if (poster && poster.nextSibling) {
    frame.insertBefore(canvas, poster.nextSibling);
  } else {
    frame.appendChild(canvas);
  }

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  } catch {
    return { dispose() {}, setP() {}, load() {} }; // poster stays; no error copy anywhere
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  if (!bgNone) scene.background = new THREE.Color(bgHex);
  const env = environmentFor(renderer);
  scene.environment = env.texture;
  scene.environmentIntensity = 0.5;

  scene.add(new THREE.HemisphereLight(0xfff1dd, 0x241a10, 0.85));
  const key = new THREE.DirectionalLight(0xffe9cf, 1.7);
  key.position.set(2.5, 3, 2);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xcfdce8, 0.7);
  rim.position.set(-3, 1.5, -2.5);
  scene.add(rim);

  const camera = new THREE.PerspectiveCamera(fov, 1, 0.01, 100);
  let controls = null;
  let resumeTimer = 0;
  let raf = 0;
  let visible = false;
  let ready = false;
  let model = null;
  let fit = null;
  let disposed = false;
  let loadToken = 0;

  const disposeTree = (root) => {
    root.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose();
      const m = obj.material;
      if (m) {
        for (const slot of Object.values(m)) {
          if (slot && slot.isTexture) slot.dispose();
        }
        m.dispose();
      }
    });
  };

  const loadModel = (next) => {
    const token = ++loadToken;
    gltfLoader.load(
      next || src,
      (gltf) => {
        if (disposed || token !== loadToken) return;
        if (model) {
          scene.remove(model);
          disposeTree(model);
        }
        model = gltf.scene;
        scene.add(model);
        resize();
        fit = frameObject(camera, model, fov, margin, frame.clientWidth / frame.clientHeight);
        if (!controls && !scrollSpun) {
          controls = new OrbitControls(camera, renderer.domElement);
          controls.enableDamping = true;
          controls.dampingFactor = 0.06;
          controls.enablePan = false;
          controls.enableZoom = false; // the wheel belongs to the page
          controls.autoRotate = AUTO_ROTATE;
          controls.autoRotateSpeed = speed;
          if (COARSE) controls.enabled = false; // phones: turntable only
          controls.addEventListener('start', () => {
            controls.autoRotate = false;
            clearTimeout(resumeTimer);
          });
          controls.addEventListener('end', () => {
            clearTimeout(resumeTimer);
            resumeTimer = setTimeout(() => { controls.autoRotate = AUTO_ROTATE; }, 3000);
          });
          controls.target.copy(fit.center);
          controls.update();
          renderer.domElement.style.touchAction = 'pan-y'; // controls force 'none'; give scroll back
        }
        if (visible) raf = requestAnimationFrame(loop);
      },
      undefined,
      () => {
        // Load failed: the poster (or the previous figure) remains.
        if (token === loadToken && !model) frame.dataset.viewFailed = '1';
      }
    );
  };

  loadModel(src);

  // The poster leaves only when the frame really draws the model: a
  // broken shader stack renders an empty frame and the poster stays.
  // Opaque grounds are compared in sRGB bytes (the framebuffer's
  // space); transparent grounds fall back to the zero-pixel count.
  const bgBytes = [parseInt(bgHex.slice(1, 3), 16), parseInt(bgHex.slice(3, 5), 16), parseInt(bgHex.slice(5, 7), 16)];
  const hasContent = () => {
    try {
      const gl = renderer.getContext();
      const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
      const buf = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      let diff = 0, zero = 0;
      const N = 24;
      for (let yi = 0; yi < N; yi++) {
        for (let xi = 0; xi < N; xi++) {
          const k = ((yi * h / N | 0) * w + (xi * w / N | 0)) * 4;
          const r = buf[k], g = buf[k + 1], b = buf[k + 2];
          if (r < 8 && g < 8 && b < 8) zero++;
          if (!bgNone && (Math.abs(r - bgBytes[0]) > 24 || Math.abs(g - bgBytes[1]) > 24 || Math.abs(b - bgBytes[2]) > 24)) diff++;
        }
      }
      if (bgNone) return zero < N * N * 0.85;
      return zero < N * N * 0.9 && diff > 4;
    } catch { return true; } // unreadable: assume it drew
  };
  const loop = (t) => {
    if (disposed || !visible) return;
    if (controls) controls.update();
    renderer.render(scene, camera);
    if (!ready) {
      if (hasContent()) {
        ready = true;
        if (poster) poster.style.visibility = 'hidden';
      }
    }
    raf = requestAnimationFrame(loop);
  };

  const resize = () => {
    const w = frame.clientWidth;
    const h = frame.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    if (fit) {
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
  };
  const ro = new ResizeObserver(resize);
  ro.observe(frame);

  /* the hero cabinet: scroll IS the turntable. p arrives from the
     act's --sc-p; a horizontal drag swings it on top of that. */
  let dragOffset = 0;
  let dragging = false;
  let lastX = 0;
  if (scrollSpun) {
    canvas.addEventListener('pointerdown', (e) => {
      dragging = true;
      lastX = e.clientX;
    });
    addEventListener('pointermove', (e) => {
      if (!dragging) return;
      dragOffset += (e.clientX - lastX) * 0.006;
      lastX = e.clientX;
    });
    addEventListener('pointerup', () => { dragging = false; });
    addEventListener('pointercancel', () => { dragging = false; });
  }
  const setP = (p) => {
    if (!model || !fit || !scrollSpun) return;
    model.rotation.y = -0.55 + p * 2.4 + dragOffset;
    const d = fit.dist * (1 - p * 0.06); // the camera leans in as you approach
    camera.position.set(fit.center.x, fit.center.y + fit.size.y * 0.04, fit.center.z + d);
    camera.lookAt(fit.center.x, fit.center.y, fit.center.z);
  };
  const angleDeg = () => {
    if (!model) return null;
    const deg = (model.rotation.y * 180 / Math.PI) % 360;
    return Math.round((deg + 360) % 360);
  };

  function dispose() {
    disposed = true;
    cancelAnimationFrame(raf);
    clearTimeout(resumeTimer);
    ro.disconnect();
    if (controls) controls.dispose();
    if (model) disposeTree(model);
    scene.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose();
      const m = obj.material;
      if (m) {
        for (const slot of Object.values(m)) {
          if (slot && slot.isTexture) slot.dispose();
        }
        m.dispose();
      }
    });
    env.texture.dispose();
    env.pmrem.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
    canvas.remove();
  }

  return {
    show() {
      visible = true;
      resize();
      if (ready && !raf) raf = requestAnimationFrame(loop);
    },
    hide() {
      visible = false;
      cancelAnimationFrame(raf);
      raf = 0;
    },
    load(next, label) {
      loadModel(next);
      if (label) canvas.setAttribute('aria-label', label);
    },
    setP,
    angleDeg,
    dispose,
  };
}

// Lazy lifecycle: build near the viewport, free once clearly past it.
const viewers = new Map();
const io = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    const frame = entry.target;
    let v = viewers.get(frame);
    if (entry.isIntersecting) {
      if (!v) {
        v = createViewer(frame);
        viewers.set(frame, v);
      }
      v.show();
    } else if (v) {
      v.hide();
      setTimeout(() => {
        if (!viewers.get(frame)) return;
        const r = frame.getBoundingClientRect();
        if (r.bottom < -300 || r.top > innerHeight + 300) {
          v.dispose();
          viewers.delete(frame);
        }
      }, 2500);
    }
  }
}, { rootMargin: '160px' });

for (const frame of document.querySelectorAll('[data-product]')) io.observe(frame);

// The cast exhibit: one viewer, the list swaps the model in place.
const castList = document.getElementById('cast-list');
const castView = document.getElementById('cast-view');
if (castList && castView) {
  for (const row of castList.querySelectorAll('button[data-model]')) {
    row.addEventListener('click', () => {
      const src = row.dataset.model;
      if (castView.dataset.product === src) return;
      castView.dataset.product = src;
      for (const r of castList.querySelectorAll('button[data-model]')) {
        r.setAttribute('aria-pressed', String(r === row));
      }
      const v = viewers.get(castView);
      if (v) v.load(src, row.dataset.label);
    });
  }
}

/* ----------------------------------------------------------------
   Honest verify-state: the two bespoke stages publish signatures of
   painted values, and both are functions of scroll (and explicit
   user drag) only. No ambient rotation is published — an
   ever-changing signature would make every dead-scroll check moot.
   ---------------------------------------------------------------- */

const heroAct = document.querySelector('.act-hero');
const heroStage = heroAct ? heroAct.querySelector('[data-sc-stage]') : null;
const carveAct = document.querySelector('.act-carve');
const carveStage = carveAct ? carveAct.querySelector('[data-sc-stage]') : null;
const closeAct = document.querySelector('.act-close');
const closeStage = closeAct ? closeAct.querySelector('[data-sc-stage]') : null;

const publish = () => {
  if (heroAct && heroStage) {
    const p = parseFloat(heroAct.style.getPropertyValue('--sc-p')) || 0;
    const v = viewers.get(document.querySelector('.hero-viewer'));
    if (v) {
      v.setP(p);
      const deg = v.angleDeg();
      if (deg !== null) heroStage.dataset.scVerifyState = 'cabinet=' + deg;
    }
  }
  if (carveAct && carveStage) {
    const p = parseFloat(carveAct.style.getPropertyValue('--sc-p')) || 0;
    const depth = Math.round(p * 100);
    const stage = p >= 0.78 ? 4 : p >= 0.62 ? 3 : p >= 0.44 ? 2 : p >= 0.24 ? 1 : 0;
    carveStage.dataset.scVerifyState = 'depth=' + depth + ' stage=' + stage;
  }
  if (closeAct && closeStage) {
    // The close is an authored hold: declare it only while it actually
    // holds (the act covers the viewport's middle), never page-wide.
    const r = closeAct.getBoundingClientRect();
    const holding = r.top <= innerHeight * 0.5 && r.bottom >= innerHeight * 0.5;
    if (holding) {
      closeStage.setAttribute('data-sc-verify-state', 'relief=ready');
      closeStage.setAttribute('data-sc-verify-hold', 'true');
    } else {
      closeStage.removeAttribute('data-sc-verify-state');
      closeStage.removeAttribute('data-sc-verify-hold');
    }
  }
  requestAnimationFrame(publish);
};
requestAnimationFrame(publish);

/* ----------------------------------------------------------------
   Language switcher — hero, question, close and cast strings.
   Kinetic headlines that were already split keep their engine-split
   state; a swap replaces their text and they render plain (fully
   legible, no re-animation), which is the graceful path.
   ---------------------------------------------------------------- */

const DICT = {
  en: {
    'hero.kicker': 'A kappa legend from Jozankei',
    'hero.title': 'Carved for the dinner table.',
    'hero.lede': 'A kappa carved frame by frame, standing in the wood. Tonight it waits at a table in Jozankei.',
    'cta.stand': 'Stand at the table',
    'question.line': 'Before the kappa could stand at the table, someone had to take it out of the wood.',
    'question.note': '4,181 frames of chisel work, rendered one by one.',
    'carve.1': 'A block of pale wood, and something waiting in it.',
    'carve.2': 'The first pass opens the surface.',
    'carve.3': 'Scales. The dish. The water.',
    'carve.4': 'The face arrives under your hand.',
    'carve.peak': 'You carved the kappa yourself.',
    'table.title': 'The cabinet at your table',
    'table.body': 'A walnut cabinet the size of a night stand stands beside the table. A projector bounces the film off a pane of glass set at forty-five degrees, and the kappa appears to stand inside the wood.',
    'table.r1': 'Height',
    'table.r2': 'Glass',
    'table.r3': 'Film',
    'table.r4': 'Languages',
    'screens.title': 'The animatics',
    'screens.body': 'The legend, drawn and narrated. The final print waits at the end of this page.',
    'screens.en': 'English',
    'screens.enNote': 'The legend, told in one minute and forty-five seconds.',
    'screens.bench': 'At the bench',
    'screens.benchNote': 'Five seconds from the workshop, on loop.',
    'cast.title': 'Cast & Crew of the Table',
    'cast.body': 'Five people and a kappa sat at this table. Choose a name; the figure turns.',
    'cast.n1': 'The waitress',
    'cast.r1': 'Presents the carved box',
    'cast.n2': 'The man at the window',
    'cast.r2': 'Lifts his beer to the snow',
    'cast.n3': 'The guest in cream',
    'cast.r3': 'Leans in to see the box',
    'cast.n4': 'The guest in black',
    'cast.r4': 'Watches the kappa appear',
    'cast.n5': 'The elder in gray',
    'cast.r5': 'Turns from the table to look',
    'cast.n6': 'The kappa',
    'cast.r6': 'Carved at the end of this page',
    'close.title': 'It waits at the table.',
    'close.lede': 'Carved, staged, and lit. The rest happens in the room.',
    'close.cta': 'Carve it again',
    'films.label': 'The final print',
  },
  ja: {
    'hero.kicker': 'ジョザンケイのカッパ伝承',
    'hero.title': '食卓のために彫られたカッパ。',
    'hero.lede': '一枚ずつ彫り上げたカッパが、木の中に立っています。今夜はジョザンケイの食卓で待っています。',
    'cta.stand': 'テーブルの前に立つ',
    'question.line': 'カッパが食卓に立つ前に、誰かが木から取り出さなければなりませんでした。',
    'question.note': '4,181フレームの彫刻作業を、一つずつレンダリング。',
    'carve.1': '淡い木の塊と、その中で待つ何か。',
    'carve.2': '最初の一刃が表面を開く。',
    'carve.3': '鱗。皿。水。',
    'carve.4': '顔が手元で現れる。',
    'carve.peak': 'カッパはあなたが彫った。',
    'table.title': '食卓のそばのキャビネット',
    'table.body': 'ナイトスタンドほどの大きさのウォールナットのキャビネットが食卓のそばに立ち、プロジェクターが45度のガラスに映像を反射させ、カッパが木の中に立って見えます。',
    'table.r1': '高さ',
    'table.r2': 'ガラス',
    'table.r3': '映画',
    'table.r4': '言語',
    'screens.title': '絵コンテ',
    'screens.body': '伝承を絵と声で。完成版はこのページの末尾に。',
    'screens.en': '英語',
    'screens.enNote': '伝承を1分45秒で。',
    'screens.bench': '作業台にて',
    'screens.benchNote': '工房の5秒、ループで。',
    'cast.title': '食卓のキャストとクルー',
    'cast.body': '五人と一匹のカッパがこの食卓に座りました。名前を選ぶと、像が回ります。',
    'cast.n1': 'ウェイトレス',
    'cast.r1': '彫られた箱を運ぶ',
    'cast.n2': '窓辺の男',
    'cast.r2': '雪に向かってビールを上げる',
    'cast.n3': 'クリーム色の客',
    'cast.r3': '箱を覗き込む',
    'cast.n4': '黒い服の客',
    'cast.r4': 'カッパが現れるのを見る',
    'cast.n5': '灰色の長老',
    'cast.r5': '食卓から振り返る',
    'cast.n6': 'カッパ',
    'cast.r6': 'このページの終わりに彫られています',
    'close.title': 'カッパは食卓で待っています。',
    'close.lede': '彫り、舞台を整え、灯りを入れました。あとは部屋の中で起こります。',
    'close.cta': 'もう一度彫る',
    'films.label': '完成版',
  },
  sk: {
    'hero.kicker': 'Kappa legenda z Jozankei',
    'hero.title': 'Vytesané pre večeru.',
    'hero.lede': 'Kappa vytesaná snímku po snímke stojí v dreve. Dnes večer čaká pri stole v Jozankei.',
    'cta.stand': 'Postavte sa k stolu',
    'question.line': 'Skôr než kappa mohla stáť pri stole, niekto ju musel vybrať z dreva.',
    'question.note': '4 181 snímok rytia, vykreslených jedna za druhou.',
    'carve.1': 'Blok svetlého dreva a niečo, čo v ňom čaká.',
    'carve.2': 'Prvý ťah otvára povrch.',
    'carve.3': 'Šupiny. Miska. Voda.',
    'carve.4': 'Tvár sa rodí pod vašou rukou.',
    'carve.peak': 'Kappu ste vytesali sami.',
    'table.title': 'Skriňa pri vašom stole',
    'table.body': 'Orechová skriňa veľkosti nočného stolíka stojí pri stole. Projektor odrazí film na sklo nastavené na štyridsaťpätť stupňov a kappa sa javí stáť v dreve.',
    'table.r1': 'Výška',
    'table.r2': 'Sklo',
    'table.r3': 'Film',
    'table.r4': 'Jazyky',
    'screens.title': 'Animatiky',
    'screens.body': 'Legenda, nakreslená a rozprávaná. Konečná verzia čaká na konci tejto stránky.',
    'screens.en': 'Po anglicky',
    'screens.enNote': 'Legenda za minútu a štyridsaťpäť sekúnd.',
    'screens.bench': 'Pri dielni',
    'screens.benchNote': 'Pätť sekúnd z dielne, v slzučke.',
    'cast.title': 'Obsadenie stola',
    'cast.body': 'Pri tomto stole sedelo päť ľudí a jedna kappa. Vyberte meno; figura sa otočí.',
    'cast.n1': 'Čašníčka',
    'cast.r1': 'Nesie vytesanú skrinku',
    'cast.n2': 'Muž pri okne',
    'cast.r2': 'Zdvíha pivo k snehu',
    'cast.n3': 'Hosť v krémovej',
    'cast.r3': 'Nakláňa sa ku skrinke',
    'cast.n4': 'Hosťka v čiernej',
    'cast.r4': 'Sleduje, ako sa kappa zjaví',
    'cast.n5': 'Sedý v šedom',
    'cast.r5': 'Otočí sa od stola',
    'cast.n6': 'Kappa',
    'cast.r6': 'Vytesaná na konci tejto stránky',
    'close.title': 'Čaká pri stole.',
    'close.lede': 'Vytesané, uvádzané, osvetlené. Zvyšok sa odohrá v miestnosti.',
    'close.cta': 'Vytešajte ju znova',
    'films.label': 'Konečná verzia',
  },
};

function setLang(lang) {
  const d = DICT[lang] || DICT.en;
  for (const el of document.querySelectorAll('[data-i18n]')) {
    const value = d[el.dataset.i18n];
    if (value) el.textContent = value;
  }
  ROOT.lang = lang;
  try { localStorage.setItem('ra-lang', lang); } catch {}
  for (const btn of document.querySelectorAll('[data-lang]')) {
    btn.setAttribute('aria-pressed', String(btn.dataset.lang === lang));
  }
}

for (const btn of document.querySelectorAll('[data-lang]')) {
  btn.addEventListener('click', () => setLang(btn.dataset.lang));
}

let initial = 'en';
try { initial = localStorage.getItem('ra-lang') || 'en'; } catch {}
setLang(DICT[initial] ? initial : 'en');
