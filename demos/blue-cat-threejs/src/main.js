import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { buildCatCar } from './catCar.js';
import { buildRider } from './rider.js';
import { buildMallEnvironment, buildMallEnvironmentScene } from './mallFloor.js';

// Calibrated to match the reference photo (16:9 wide standing angle looking down ~26°,
// with the glossy reflective mall floor & COACH reflection framing the left third).
const PRESETS = {
  photo: { pos: [1.06, 1.32, -1.62], target: [0.18, 0.38, 0.16] },
  front: { pos: [1.58, 0.62, -0.02], target: [0.12, 0.48, 0.0] },
  side:  { pos: [0.02, 0.56, -1.82], target: [-0.02, 0.47, 0.0] },
  rear:  { pos: [-1.42, 0.88, -0.94], target: [-0.05, 0.46, 0.0] },
  head:  { pos: [0.94, 0.72, -0.62], target: [0.33, 0.60, 0.0] },
  top:   { pos: [0.06, 2.38, -0.08], target: [0.0, 0.36, 0.0] },
};

const wrap = document.getElementById('canvas-wrap');
const statusEl = document.getElementById('status');
const statsEl = document.getElementById('stats');

// --- Renderer (Three.js r187 modern defaults) ---
const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(wrap.clientWidth, wrap.clientHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.94;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
wrap.appendChild(renderer.domElement);

// --- Scene, Subtle Mall Depth Haze & Procedural IBL ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xe6dfd4);
scene.fog = new THREE.Fog(0xe6dfd4, 6.2, 16.5);

const envRT = buildMallEnvironment(renderer);
scene.environment = envRT.texture;
scene.environmentIntensity = 0.58;

// --- Camera & OrbitControls ---
const camera = new THREE.PerspectiveCamera(44, wrap.clientWidth / wrap.clientHeight, 0.02, 45);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.minDistance = 0.35;
controls.maxDistance = 5.5;
controls.maxPolarAngle = Math.PI * 0.492;

// --- Shopping Mall Overhead & Storefront Lighting ---
const hemiLight = new THREE.HemisphereLight(0xfffaf0, 0xc3b7a5, 0.65);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight(0xfff7ea, 2.15);
keyLight.position.set(2.0, 4.4, -1.8);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -1.6;
keyLight.shadow.camera.right = 1.6;
keyLight.shadow.camera.top = 1.6;
keyLight.shadow.camera.bottom = -1.6;
keyLight.shadow.camera.near = 0.5;
keyLight.shadow.camera.far = 11;
keyLight.shadow.bias = -0.00035;
keyLight.shadow.normalBias = 0.018;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xe0ecff, 0.65);
fillLight.position.set(-2.4, 2.5, 2.2);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xfff2dc, 0.45);
rimLight.position.set(-1.5, 1.9, -2.1);
scene.add(rimLight);

// --- Assemble 3D Scene ---
const modelContainer = new THREE.Group();
modelContainer.name = 'blue_cat_rideon_scene';
scene.add(modelContainer);

const car = buildCatCar();
modelContainer.add(car.root);

const rider = buildRider(car.anchors);
modelContainer.add(rider.root);

const mall = buildMallEnvironmentScene(renderer);
scene.add(mall.floorGroup);
scene.add(mall.mallBgGroup);

const layerGroups = {
  ...car.groups,
  rider: rider.root,
  floor: mall.floorGroup,
  mall_bg: mall.mallBgGroup,
};

// Compute live mesh & triangle counts of the main 3D subject
let meshCount = 0;
let triCount = 0;
modelContainer.traverse(obj => {
  if (obj.isMesh) {
    meshCount++;
    const geom = obj.geometry;
    const count = obj.isInstancedMesh ? obj.count : 1;
    const tris = geom.index ? geom.index.count / 3 : geom.attributes.position.count / 3;
    triCount += Math.round(tris * count);
  }
});

statsEl.innerHTML =
  `Элементов модели: ${meshCount} • Треугольников: ${triCount.toLocaleString('ru-RU')}<br/>` +
  `100% процедурный Three.js r187 + Reflector<br/>` +
  `ЛКМ: вращение • ПКМ: сдвиг • H: скрыть HUD`;
statusEl.textContent = `Готово • ${meshCount} элементов (Three.js r187)`;

// --- Smooth Camera Presets via THREE.Timer ---
let camAnim = null;

function setPreset(name, instant = false) {
  const p = PRESETS[name];
  if (!p) return;
  document.querySelectorAll('.presets button').forEach(b => {
    b.classList.toggle('active', b.dataset.view === name);
  });
  if (instant) {
    camAnim = null;
    camera.position.set(...p.pos);
    controls.target.set(...p.target);
    controls.update();
    return;
  }
  camAnim = {
    t: 0,
    p0: camera.position.clone(),
    p1: new THREE.Vector3(...p.pos),
    t0: controls.target.clone(),
    t1: new THREE.Vector3(...p.target),
  };
}
setPreset('photo', true);

controls.addEventListener('start', () => {
  camAnim = null;
});

// --- UI Event Wiring ---
document.querySelectorAll('.presets button').forEach(btn => {
  btn.addEventListener('click', () => setPreset(btn.dataset.view));
});

document.querySelectorAll('.layers input').forEach(cb => {
  cb.addEventListener('change', () => {
    for (const key of cb.dataset.groups.split(',')) {
      const grp = layerGroups[key.trim()];
      if (grp) grp.visible = cb.checked;
    }
  });
});

let ledEnabled = true;
let animEnabled = true;

document.getElementById('opt-led').addEventListener('change', ev => {
  ledEnabled = ev.target.checked;
  car.controls.ledMaterial.emissiveIntensity = ledEnabled ? 1.45 : 0.0;
  car.controls.startBtnLedMat.emissiveIntensity = ledEnabled ? 0.9 : 0.0;
});

document.getElementById('opt-anim').addEventListener('change', ev => {
  animEnabled = ev.target.checked;
  if (!animEnabled) {
    car.controls.steeringPivot.rotation.y = 0;
    rider.controls.upperBodyPivot.position.copy(rider.controls.baseUpperPos);
    rider.controls.headPivot.rotation.copy(rider.controls.baseHeadRot);
  }
});

document.getElementById('opt-reflect').addEventListener('change', ev => {
  const on = ev.target.checked;
  mall.reflector.visible = on;
  mall.floorTileMat.opacity = on ? 0.72 : 1.0;
  mall.floorTileMat.transparent = on;
  mall.floorTileMat.needsUpdate = true;
});

const hudEl = document.getElementById('hud');
const toggleHudBtn = document.getElementById('toggle-hud');
toggleHudBtn.addEventListener('click', () => {
  const collapsed = hudEl.classList.toggle('collapsed');
  toggleHudBtn.textContent = collapsed ? '+' : '−';
});

window.addEventListener('keydown', ev => {
  if (ev.key === 'h' || ev.key === 'H' || ev.key === 'р' || ev.key === 'Р') {
    document.body.classList.toggle('hud-hidden');
  }
});

// --- GLB Export via GLTFExporter.parseAsync (exports car + rider cleanly, skipping Reflector) ---
async function exportSceneToGlb() {
  const exporter = new GLTFExporter();
  const prevStatus = statusEl.textContent;
  statusEl.textContent = 'Экспорт в .glb...';
  try {
    const buffer = await exporter.parseAsync(modelContainer, {
      binary: true,
      onlyVisible: true,
    });
    const blob = new Blob([buffer], { type: 'model/gltf-binary' });
    const sizeKb = Math.round(blob.size / 1024);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'blue_cat_rideon_threejs.glb';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    statusEl.textContent = `Экспортировано: blue_cat_rideon_threejs.glb (${sizeKb} КБ)`;
    return blob.size;
  } catch (err) {
    console.error('GLB export failed:', err);
    statusEl.textContent = prevStatus;
    throw err;
  }
}

document.getElementById('btn-export-glb').addEventListener('click', () => {
  exportSceneToGlb();
});

// --- ResizeObserver ---
const ro = new ResizeObserver(() => {
  const w = Math.max(wrap.clientWidth, 1);
  const h = Math.max(wrap.clientHeight, 1);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
  mall.resizeReflector(w, h);
});
ro.observe(wrap);

// --- Animation Loop with THREE.Timer (r187) ---
const timer = new THREE.Timer();
timer.connect(document);

renderer.setAnimationLoop(() => {
  timer.update();
  const dt = Math.min(timer.getDelta(), 0.05);
  const elapsed = timer.getElapsed();

  if (camAnim) {
    camAnim.t = Math.min(1, camAnim.t + dt * 2.1);
    const s = camAnim.t * camAnim.t * (3 - 2 * camAnim.t);
    camera.position.lerpVectors(camAnim.p0, camAnim.p1, s);
    controls.target.lerpVectors(camAnim.t0, camAnim.t1, s);
    if (camAnim.t >= 1) camAnim = null;
  }

  if (ledEnabled) {
    car.controls.ledMaterial.emissiveIntensity = animEnabled
      ? 1.25 + 0.40 * Math.sin(elapsed * 2.6)
      : 1.45;
  }

  if (animEnabled) {
    rider.controls.upperBodyPivot.position.y =
      rider.controls.baseUpperPos.y + Math.sin(elapsed * 2.0) * 0.004;
    rider.controls.headPivot.rotation.y =
      rider.controls.baseHeadRot.y + Math.sin(elapsed * 1.1) * 0.065;
    rider.controls.headPivot.rotation.z =
      rider.controls.baseHeadRot.z + Math.sin(elapsed * 1.7) * 0.02;
    car.controls.steeringPivot.rotation.y = Math.sin(elapsed * 1.2) * 0.07;

    for (const cap of car.controls.spinningCaps) {
      cap.mesh.rotation.z += dt * (cap.side < 0 ? 0.50 : -0.50);
    }
  }

  controls.update();
  renderer.render(scene, camera);
});

// Clean GPU teardown on unload
window.addEventListener('beforeunload', () => {
  ro.disconnect();
  timer.dispose();
  controls.dispose();
  envRT.dispose();
  mall.reflector.dispose();
  scene.traverse(obj => {
    if (obj.geometry) obj.geometry.dispose();
    const mats = Array.isArray(obj.material) ? obj.material : obj.material ? [obj.material] : [];
    for (const m of mats) {
      for (const v of Object.values(m)) {
        if (v && v.isTexture) v.dispose();
      }
      m.dispose();
    }
  });
  renderer.dispose();
});

// Helper hook for automated visual comparison & verification
window.__SCENE_DEBUG__ = {
  setPreset,
  setHudHidden(hidden) {
    document.body.classList.toggle('hud-hidden', hidden);
  },
  meshCount,
  triCount,
  async testGlbExport() {
    const exporter = new GLTFExporter();
    const buf = await exporter.parseAsync(modelContainer, { binary: true, onlyVisible: true });
    return buf.byteLength;
  },
};
