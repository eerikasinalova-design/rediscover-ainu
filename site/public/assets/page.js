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
    'hero.kicker': 'A story from Hokkaido, told at your table',
    'hero.title': 'While you wait, the wood remembers.',
    'hero.lede': 'After you order, a small wooden box is placed on your table. A voice begins to tell a story. Before your eyes, a plain wooden board slowly becomes a carved picture.',
    'cta.stand': 'Stand at the table',
    'question.line': 'Before the kappa could stand at the table, someone had to take it out of the wood.',
    'question.note': '4,181 frames of chisel work, rendered one by one.',
    'carve.1': 'A plain wooden board. A story waiting to appear.',
    'carve.2': 'The story begins. The first lines are carved into the wood.',
    'carve.3': 'The kappa\u2019s face. The dish on its head. The flowing river.',
    'carve.4': 'As you listen, the whole scene takes shape.',
    'carve.peak': 'Your meal arrives. The story stays with you.',
    'table.title': 'The wooden box at your table',
    'table.body': 'A small wooden box sits beside your plate. From inside, a voice tells a story from Hokkaido in English or Japanese. As you listen, an animated carving appears before you, as if invisible hands were cutting into the wood.',
    'table.r1': 'Height',
    'table.r2': 'Glass',
    'table.r3': 'Film',
    'table.r4': 'Narration',
    'screens.title': 'See and hear the story',
    'screens.body': 'Discover the kappa legend through pictures and narration. At the end of this page, watch the finished carving come to life.',
    'screens.en': 'English',
    'screens.enNote': 'Listen to the story in English.',
    'screens.bench': 'A glimpse of the workshop',
    'screens.benchNote': 'A short clip from the workshop, playing on repeat.',
    'cast.title': 'Around the table',
    'cast.body': 'Meet the people sharing the table\u2014and the kappa at the heart of the story. Choose a name to turn the figure and take a closer look.',
    'cast.n1': 'The waitress',
    'cast.r1': 'Brings the wooden box to the table',
    'cast.n2': 'The man at the window',
    'cast.r2': 'Raises his beer toward the snowy view',
    'cast.n3': 'The guest in cream',
    'cast.r3': 'Leans closer to look inside the box',
    'cast.n4': 'The guest in black',
    'cast.r4': 'Watches the carving appear',
    'cast.n5': 'The elder in gray',
    'cast.r5': 'Turns to see what is happening',
    'cast.n6': 'The kappa',
    'cast.r6': 'The river spirit whose image appears in the wood',
    'close.title': 'A story is waiting at your table.',
    'close.lede': 'A few minutes before your meal become a memory you take home.',
    'close.cta': 'Play the story again',
    'films.label': 'The finished carving',
    'nav.skip': 'Skip to the story',
    'carve.kicker': 'Carved before your eyes',
    'hero.lede2': 'Stories once shared around a fire find a new place at your table.',
    'hero.lede3': 'Watch the picture take shape, one cut at a time.',
    'table.body2': 'A hidden projector and an angled glass panel create the illusion.',
    'table.body3': 'Each restaurant can choose the story it shares.',
    'table.avail': 'Available in English and Japanese',
    'screens.jpNote': 'Listen to the story in Japanese.',
    'foot': '\u00a9 2026 \u00b7 Created at a hackathon \u00b7 Sapporo, Hokkaido',
  },
  ja: {
    'hero.kicker': '北海道の物語を、あなたのテーブルで',
    'hero.title': '料理を待つあいだ、木が物語を語りだす。',
    'hero.lede': '注文をすると、小さな木箱がテーブルに置かれます。語りが始まると、何も彫られていない木の板に、少しずつ絵が浮かび上がります。',
    'cta.stand': 'テーブルの前に立つ',
    'question.line': 'カッパが食卓に立つ前に、誰かが木から取り出さなければなりませんでした。',
    'question.note': '4,181フレームの彫刻作業を、一つずつレンダリング。',
    'carve.1': '何も彫られていない木の板。ここから、物語が姿を現します。',
    'carve.2': '語りが始まり、木に最初の線が刻まれます。',
    'carve.3': '河童の顔。頭の皿。流れる川。',
    'carve.4': '耳を傾けるうちに、風景全体が形になっていきます。',
    'carve.peak': '料理が届く。物語は、あなたの心に残ります。',
    'table.title': 'テーブルの上の木箱',
    'table.body': 'お皿のそばに置かれた小さな木箱。中から聞こえてくる声が、北海道の物語を英語または日本語で語ります。耳を傾けていると、まるで見えない手が木を彫っているかのように、目の前で木彫りの絵が形になっていきます。',
    'table.r1': '高さ',
    'table.r2': 'ガラス',
    'table.r3': '映画',
    'table.r4': 'ナレーション',
    'screens.title': '絵と声で楽しむ物語',
    'screens.body': '絵と語りで、河童の伝説にふれてみてください。このページの最後では、木彫りの絵が完成するまでの映像をご覧いただけます。',
    'screens.en': '英語',
    'screens.enNote': '英語の語りで楽しむ物語。',
    'screens.bench': '工房のひとこま',
    'screens.benchNote': '工房の様子を、短い繰り返し映像で。',
    'cast.title': 'テーブルを囲む人々',
    'cast.body': 'テーブルを囲む人々と、物語の中心にいる河童。名前を選ぶと、それぞれの姿が回転し、別の角度から見ることができます。',
    'cast.n1': 'ウェイトレス',
    'cast.r1': 'テーブルに木箱を運びます',
    'cast.n2': '窓辺の男',
    'cast.r2': '雪景色に向かってビールを掲げます',
    'cast.n3': 'クリーム色の客',
    'cast.r3': '身を乗り出して木箱をのぞき込みます',
    'cast.n4': '黒い服の客',
    'cast.r4': '木彫りの絵が現れるのを見つめます',
    'cast.n5': '灰色の長老',
    'cast.r5': '何が始まったのかと振り向きます',
    'cast.n6': 'カッパ',
    'cast.r6': '木にその姿が刻まれる、水辺の精霊です',
    'close.title': 'あなたのテーブルで、物語が待っています。',
    'close.lede': '料理を待つひとときが、心に残る思い出になります。',
    'close.cta': 'もう一度再生する',
    'films.label': '完成した木彫りの絵',
    'nav.skip': '物語へ',
    'carve.kicker': '目の前で彫られていく',
    'hero.lede2': 'かつて火を囲んで語られた物語を、今度はあなたのテーブルで。',
    'hero.lede3': 'ひと彫りずつ、絵が形になっていく様子をご覧ください。',
    'table.body2': '箱の中に隠されたプロジェクターと、斜めに置かれたガラスが、この不思議な光景を生み出します。',
    'table.body3': 'お店ごとに、伝える物語を選べます。',
    'table.avail': '英語・日本語に対応',
    'screens.jpNote': '日本語の語りで楽しむ物語。',
    'foot': '© 2026 · ハッカソンで制作 · 北海道札幌',
  },
  sk: {
    'hero.kicker': 'Príbeh z Hokkaida, rozprávaný pri vašom stole',
    'hero.title': 'Kým čakáte, drevo si pamätá.',
    'hero.lede': 'Po objednaní sa na váš stôl postaví malá drevená skrinka. Ozve sa rozprávanie. Pred vašimi očami sa z obyčajnej dosky pomaly rodí vyrezávaný obraz.',
    'cta.stand': 'Postavte sa k stolu',
    'question.line': 'Skôr než kappa mohla stáť pri stole, niekto ju musel vybrať z dreva.',
    'question.note': '4 181 snímok rytia, vykreslených jedna za druhou.',
    'carve.1': 'Obyčajná drevená doska. Príbeh, ktorý len čaká, aby sa zjavil.',
    'carve.2': 'Príbeh sa začína. Prvé línie sa rezú do dreva.',
    'carve.3': 'Kappa tvár. Miska na hlave. Tečúca rieka.',
    'carve.4': 'Kým počúvate, celá scéna nadobúda tvar.',
    'carve.peak': 'Jedlo prichádza. Príbeh zostáva s vami.',
    'table.title': 'Drevená skrinka pri vašom stole',
    'table.body': 'Malá drevená skrinka stojí pri vašom tanieri. Zvnútra rozpráva hlas príbeh z Hokkaida po anglicky alebo japonsky. Kým počúvate, pred vami sa zjavuje animovaná rezba, akoby neviditeľné ruky rezali do dreva.',
    'table.r1': 'Výška',
    'table.r2': 'Sklo',
    'table.r3': 'Film',
    'table.r4': 'Rozprávanie',
    'screens.title': 'Príbeh, ktorý vidíte a počujete',
    'screens.body': 'Objavte legendu o kappovi cez obrazy a rozprávanie. Na konci tejto stránky uvidíte, ako hotová rezba ožíva.',
    'screens.en': 'Po anglicky',
    'screens.enNote': 'Príbeh v anglickom rozprávaní.',
    'screens.bench': 'Pohľad do dielne',
    'screens.benchNote': 'Krátka ukážka z dielne, v opakovaní.',
    'cast.title': 'Okolo stola',
    'cast.body': 'Spoznajte ľudí pri stole — a kappu, srdce príbehu. Vyberte meno a figura sa otočí, aby ste si ju pozreli zblízka.',
    'cast.n1': 'Čašníčka',
    'cast.r1': 'Prináša drevenú skrinku na stôl',
    'cast.n2': 'Muž pri okne',
    'cast.r2': 'Zdvíha pivo k zasneženému výhľadu',
    'cast.n3': 'Hosť v krémovej',
    'cast.r3': 'Nakláňa sa bližšie, aby nahliadla do skrinky',
    'cast.n4': 'Hosťka v čiernej',
    'cast.r4': 'Sleduje, ako sa rezba zjavuje',
    'cast.n5': 'Sedý v šedom',
    'cast.r5': 'Otáča sa, aby videl, čo sa deje',
    'cast.n6': 'Kappa',
    'cast.r6': 'Riečny duch, ktorého podoba sa zjavuje v dreve',
    'close.title': 'Pri vašom stole čaká príbeh.',
    'close.lede': 'Niekoľko minút pred jedlom sa stane spomienkou, ktorú si odnesiete.',
    'close.cta': 'Prehrať príbeh znova',
    'films.label': 'Hotový vyrezávaný obraz',
    'nav.skip': 'Preskočiť na príbeh',
    'carve.kicker': 'Rezané pred vašimi očami',
    'hero.lede2': 'Príbehy, ktoré sa kedysi rozprávali pri ohni, našli nové miesto pri vašom stole.',
    'hero.lede3': 'Sledujte, ako obraz berie tvar — jeden rez po druhom.',
    'table.body2': 'Illúziu vytvára ukrytý projektor a sklo nastavené pod uhlom.',
    'table.body3': 'Každá reštaurácia si môže vybrať príbeh, ktorý rozpráva.',
    'table.avail': 'Dostupné v angličtine a japončine',
    'screens.jpNote': 'Príbeh v japonskom rozprávaní.',
    'foot': '© 2026 · Vytvorené na hackathone · Sapporo, Hokkaido',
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
