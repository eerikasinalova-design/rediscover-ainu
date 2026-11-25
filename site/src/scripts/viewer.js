// Three.js viewer for the kappa relief GLB.
// Orbit controls + auto-rotate, ACES tone mapping, warm studio lighting.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const mount = document.getElementById('viewer-canvas');
if (!mount) {
  // not on this page
} else {
  const loading = document.getElementById('viewer-loading');

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0e0b08);

  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
  camera.position.set(0, 0.35, 3.2);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.1;
  renderer.shadowMap.enabled = false;
  mount.appendChild(renderer.domElement);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.autoRotate = true;
  controls.autoRotateSpeed = 1.2;
  controls.minDistance = 1.2;
  controls.maxDistance = 8;
  controls.target.set(0, 0, 0);

  // pause auto-rotate while the user is interacting, resume after idle
  let idleTimer;
  controls.addEventListener('start', () => {
    controls.autoRotate = false;
    clearTimeout(idleTimer);
  });
  controls.addEventListener('end', () => {
    idleTimer = setTimeout(() => (controls.autoRotate = true), 3000);
  });

  // --- lighting: warm key, cool rim, soft fill ---
  const key = new THREE.DirectionalLight(0xffe4c0, 2.6);
  key.position.set(2.5, 3, 2);
  scene.add(key);

  const rim = new THREE.DirectionalLight(0x88b4ff, 1.4);
  rim.position.set(-3, 1.5, -2.5);
  scene.add(rim);

  const fill = new THREE.HemisphereLight(0x3a3f52, 0x201409, 0.9);
  scene.add(fill);

  const accent = new THREE.PointLight(0xff9a5c, 6, 6);
  accent.position.set(-1.2, -0.8, 1.5);
  scene.add(accent);

  // --- model ---
  const loader = new GLTFLoader();
  loader.load(
    '/models/kappa_relief.glb',
    (gltf) => {
      const model = gltf.scene;
      // normalize size + center
      const box = new THREE.Box3().setFromObject(model);
      const size = box.getSize(new THREE.Vector3());
      const center = box.getCenter(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z) || 1;
      const scale = 2.2 / maxDim;
      model.scale.setScalar(scale);
      model.position.sub(center.multiplyScalar(scale));

      // make sure materials respond nicely to our lights
      model.traverse((o) => {
        if (o.isMesh) {
          o.material.envMapIntensity = 0.7;
          if (o.material.map) o.material.map.colorSpace = THREE.SRGBColorSpace;
        }
      });

      scene.add(model);
      if (loading) loading.remove();
    },
    undefined,
    (err) => {
      console.error('GLB load failed', err);
      if (loading) loading.textContent = 'Failed to load 3D model.';
    }
  );

  // --- sizing ---
  function resize() {
    const w = mount.clientWidth || 1;
    const h = Math.max(360, Math.min(w * 0.7, 560));
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    mount.style.height = h + 'px';
  }
  window.addEventListener('resize', resize);
  resize();

  // --- loop ---
  renderer.setAnimationLoop(() => {
    controls.update();
    renderer.render(scene, camera);
  });
}
