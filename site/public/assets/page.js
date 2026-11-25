// ================================================================
// Rediscover Ainu — page script.
// Three responsibilities, all quiet by design:
//   1. lazy GLB viewers (relief, cabinet, six table figures) that
//      free their WebGL context when scrolled away,
//   2. the 120-frame carving player,
//   3. the EN / JA / SK switcher for the hero and CTA strings.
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

const sharedEnv = { texture: null, pmrem: null };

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
  return { center, dist };
}

function createViewer(frame) {
  const src = frame.dataset.product;
  const tile = frame.dataset.productPlace === 'tile';
  const fov = Number(frame.dataset.viewFov || (tile ? 32 : 30));
  const margin = Number(frame.dataset.viewMargin || (tile ? 1.3 : 1.22));
  const speed = Number(frame.dataset.viewRotate || (tile ? 0.9 : 0.7));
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
    return { dispose() {} }; // poster stays; no error copy anywhere
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  // The frame's ground, painted by the renderer: an exact match to the
  // section (a Color background clears, it is not tone mapped). If the
  // GL stack is broken the background never paints and the poster shows.
  scene.background = new THREE.Color(frame.dataset.viewBg || '#0d0a07');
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

  const loadModel = (src) => {
    const token = ++loadToken;
    gltfLoader.load(
      src,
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
        if (controls) {
          controls.target.copy(fit.center);
          controls.minDistance = fit.dist * 0.55;
          controls.maxDistance = fit.dist * 1.7;
          controls.update();
        } else if (fit) {
          controls = new OrbitControls(camera, renderer.domElement);
          controls.enableDamping = true;
          controls.dampingFactor = 0.06;
          controls.enablePan = false;
          controls.enableZoom = !tile;
          controls.autoRotate = AUTO_ROTATE;
          controls.autoRotateSpeed = speed;
          if (tile && COARSE) controls.enabled = false; // phones: turntable only
          controls.addEventListener('start', () => {
            controls.autoRotate = false;
            clearTimeout(resumeTimer);
          });
          controls.addEventListener('end', () => {
            clearTimeout(resumeTimer);
            resumeTimer = setTimeout(() => { controls.autoRotate = AUTO_ROTATE; }, 3000);
          });
          controls.target.copy(fit.center);
          controls.minDistance = fit.dist * 0.55;
          controls.maxDistance = fit.dist * 1.7;
          controls.update();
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

  const clock = { last: 0 };
  // The poster leaves only when the frame really draws the model: a
  // broken shader stack renders an empty frame and the poster stays.
  // The expected ground is compared in sRGB bytes (the framebuffer's
  // space), not the scene colour's linear components.
  const bgHex = frame.dataset.viewBg || '#0d0a07';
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
          if (Math.abs(r - bgBytes[0]) > 24 || Math.abs(g - bgBytes[1]) > 24 || Math.abs(b - bgBytes[2]) > 24) diff++;
        }
      }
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
    clock.last = t;
    raf = requestAnimationFrame(loop);
  };

  const resize = () => {
    const w = frame.clientWidth;
    const h = frame.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    if (fit && controls) {
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
  };
  const ro = new ResizeObserver(resize);
  ro.observe(frame);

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
    load(src, label) {
      loadModel(src);
      if (label) canvas.setAttribute('aria-label', label);
    },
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
   The carving player — 120 sampled frames of the 480-frame render
   ---------------------------------------------------------------- */

const stage = document.getElementById('carve-frame');
if (stage) {
  const FRAMES = 120;
  const STEP = 4;
  const FPS = 18;
  const playBtn = document.getElementById('carve-play');
  const scrub = document.getElementById('carve-scrub');
  const count = document.getElementById('carve-count');
  const srcFor = (i) => 'frames/f' + String(1 + i * STEP).padStart(4, '0') + '.jpg';
  const cache = new Map();
  const fetchFrame = (i) => {
    if (!cache.has(i)) {
      const im = new Image();
      im.src = srcFor(i);
      cache.set(i, im);
    }
  };
  for (let k = 50; k < 56; k++) fetchFrame(k);

  let i = 50;
  let playing = false;
  let raf = 0;
  let last = 0;

  const show = (n) => {
    i = ((n % FRAMES) + FRAMES) % FRAMES;
    fetchFrame(i);
    stage.src = srcFor(i);
    scrub.value = String(i);
    count.textContent = (1 + i * STEP) + ' / 480';
  };

  const tick = (t) => {
    if (!playing) return;
    if (t - last >= 1000 / FPS) {
      last = t;
      show(i + 1);
    }
    raf = requestAnimationFrame(tick);
  };

  const setPlaying = (on) => {
    playing = on;
    playBtn.setAttribute('aria-pressed', String(on));
    playBtn.setAttribute('aria-label', on ? 'Pause the carving sequence' : 'Play the carving sequence');
    if (on) raf = requestAnimationFrame(tick);
    else cancelAnimationFrame(raf);
  };

  playBtn.addEventListener('click', () => setPlaying(!playing));
  scrub.addEventListener('input', () => {
    if (playing) setPlaying(false);
    show(Number(scrub.value));
  });
  new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting && playing) setPlaying(false);
  }, { threshold: 0.15 }).observe(stage);
}

/* ----------------------------------------------------------------
   Language switcher — hero and CTA strings only
   ---------------------------------------------------------------- */

const DICT = {
  en: {
    'hero.kicker': 'Rediscover Ainu — a kappa legend from Jozankei',
    'hero.title': 'The kappa relief',
    'hero.lede': 'A kappa carved frame by frame, staged in a Pepper\u2019s ghost cabinet at the dinner table.',
    'cta.3d': 'See it in 3D',
    'cta.film': 'Watch the film',
    'close.title': 'See it at the table.',
    'close.cta': 'See it in 3D',
  },
  ja: {
    'hero.kicker': 'Rediscover Ainu — ジョザンケイのカッパ伝承',
    'hero.title': 'カッパのレリーフ',
    'hero.lede': '一枚ずつ彫り上げたカッパを、ペッパーズゴーストのキャビネットで食卓へ。',
    'cta.3d': '3Dで見る',
    'cta.film': '映画を見る',
    'close.title': '食卓でご覧ください。',
    'close.cta': '3Dで見る',
  },
  sk: {
    'hero.kicker': 'Rediscover Ainu — kappa legenda z Jozankei',
    'hero.title': 'Kappa reliéf',
    'hero.lede': 'Kappa vytesaná snímku po snímke, v skrinke Pepper\u2019s ghost pri hostinnej tabuľi.',
    'cta.3d': 'Pozrite si ju v 3D',
    'cta.film': 'Pozrite si film',
    'close.title': 'Uvidíte ju pri stole.',
    'close.cta': 'Pozrite si ju v 3D',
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
