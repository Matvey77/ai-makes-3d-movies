import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import {
  createMallFloorTextures,
  createContactShadowTexture,
  createCoachSignTexture,
  createKioskFrontTexture,
  createPromoBoardTexture,
} from './textures.js';

// Corridor yaw calibrated so back mall wall & beige floor stripes gently slope
// down-right across the 16:9 photo frame, matching the reference photo!
const CORRIDOR_YAW = -0.54;

/**
 * Procedural shopping-mall IBL environment via PMREMGenerator.
 */
export function buildMallEnvironment(renderer) {
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0xe6dfd3);

  const room = new THREE.Mesh(
    new THREE.BoxGeometry(16, 8, 16),
    new THREE.MeshBasicMaterial({ color: 0xe6dfd2, side: THREE.BackSide })
  );
  room.position.y = 3.5;
  envScene.add(room);

  const warmWall = new THREE.Mesh(
    new THREE.PlaneGeometry(14, 6),
    new THREE.MeshBasicMaterial({ color: 0xf0e1ca })
  );
  warmWall.position.set(0, 2.5, 7.8);
  warmWall.rotation.y = Math.PI;
  envScene.add(warmWall);

  // Crisp mall ceiling light strips (balanced intensity so blue paint stays rich!)
  const stripMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 2.34, 2.24) });
  for (const z of [-4.2, -1.5, 1.5, 4.2]) {
    const strip = new THREE.Mesh(new THREE.PlaneGeometry(10.5, 0.48), stripMat);
    strip.position.set(0, 7.2, z);
    strip.rotation.x = Math.PI / 2;
    envScene.add(strip);
  }

  // Overhead circular recessed downlights
  const spotMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.4, 3.28, 3.05) });
  const spotGeo = new THREE.CircleGeometry(0.28, 16);
  for (let ix = -2; ix <= 2; ix++) {
    for (let iz = -2; iz <= 2; iz++) {
      const spot = new THREE.Mesh(spotGeo, spotMat);
      spot.position.set(ix * 2.3, 7.1, iz * 2.3);
      spot.rotation.x = Math.PI / 2;
      envScene.add(spot);
    }
  }

  const displayPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(5.5, 4.0),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 2.32, 2.48) })
  );
  displayPanel.position.set(7.6, 2.5, 0);
  displayPanel.rotation.y = -Math.PI / 2;
  envScene.add(displayPanel);

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const envRT = pmrem.fromScene(envScene, 0.032);

  envScene.traverse(obj => {
    if (obj.geometry) obj.geometry.dispose();
    if (obj.material) obj.material.dispose();
  });
  pmrem.dispose();

  return envRT;
}

/**
 * Builds:
 * 1) `floorGroup` — real planar `Reflector` beneath an expansive 16m x 16m translucent
 *    glossy porcelain tile floor with warm beige corridor stripes and contact AO shadow.
 * 2) `mallBgGroup` — full-scale shopping mall atrium backdrop positioned realistically
 *    at ~8.2m behind the ride-on so it occupies the upper horizon strip exactly like
 *    the reference photo, plus overhead ceiling downlights & COACH fascia sign
 *    placed on the exact optical reflection ray so "CO∀CH" and glowing ceiling-light
 *    rows shine softly in the polished floor tiles!
 */
export function buildMallEnvironmentScene(renderer) {
  const floorGroup = new THREE.Group();
  floorGroup.name = 'floor';

  const mallBgGroup = new THREE.Group();
  mallBgGroup.name = 'mall_bg';

  const floorCorridor = new THREE.Group();
  floorCorridor.rotation.y = CORRIDOR_YAW;
  floorCorridor.position.set(0.4, 0, 2.6);
  floorGroup.add(floorCorridor);

  const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  const reflW = Math.max(512, Math.round(window.innerWidth * dpr * 0.7));
  const reflH = Math.max(512, Math.round(window.innerHeight * dpr * 0.7));

  const reflectorGeo = new THREE.PlaneGeometry(18.0, 18.0);
  const reflector = new Reflector(reflectorGeo, {
    clipBias: 0.003,
    textureWidth: reflW,
    textureHeight: reflH,
    color: 0xd0c7b8,
    multisample: 2,
  });
  reflector.rotation.x = -Math.PI / 2;
  reflector.position.y = 0.0;
  floorCorridor.add(reflector);

  // Translucent glossy porcelain tiles letting ~28% of real planar reflections shine through
  const tex = createMallFloorTextures();
  const floorTileMat = new THREE.MeshPhysicalMaterial({
    map: tex.map,
    roughnessMap: tex.roughnessMap,
    bumpMap: tex.bumpMap,
    bumpScale: 0.002,
    roughness: 0.36,
    metalness: 0.03,
    clearcoat: 0.9,
    clearcoatRoughness: 0.10,
    transparent: true,
    opacity: 0.72,
    envMapIntensity: 0.65,
  });

  const tileGeo = new THREE.PlaneGeometry(16.0, 16.0);
  tileGeo.rotateX(-Math.PI / 2);
  const tileMesh = new THREE.Mesh(tileGeo, floorTileMat);
  tileMesh.position.y = 0.002;
  tileMesh.receiveShadow = true;
  floorCorridor.add(tileMesh);

  // Soft contact AO shadow directly beneath the ride-on bumper
  const aoMat = new THREE.MeshBasicMaterial({
    map: createContactShadowTexture(),
    transparent: true,
    depthWrite: false,
    opacity: 0.85,
  });
  const aoGeo = new THREE.PlaneGeometry(1.48, 0.96);
  aoGeo.rotateX(-Math.PI / 2);
  const aoMesh = new THREE.Mesh(aoGeo, aoMat);
  aoMesh.position.set(0, 0.0035, 0);
  floorGroup.add(aoMesh);

  // =========================================================================
  // SHOPPING MALL ATRIUM BACKDROP (realistic ~8.2m back wall depth matching photo!)
  // =========================================================================
  const bgCorridor = new THREE.Group();
  bgCorridor.rotation.y = CORRIDOR_YAW;
  bgCorridor.position.set(0.4, 0, 2.6);
  mallBgGroup.add(bgCorridor);

  const wallWhiteMat = new THREE.MeshStandardMaterial({ color: 0xe9e6e0, roughness: 0.82 });
  const darkFrameMat = new THREE.MeshStandardMaterial({ color: 0x262423, roughness: 0.52 });
  const warmWoodMat = new THREE.MeshStandardMaterial({ color: 0xcfb288, roughness: 0.64 });
  const sageGreenMat = new THREE.MeshStandardMaterial({ color: 0x4c5d4f, roughness: 0.85 });
  const darkPosterMat = new THREE.MeshStandardMaterial({ color: 0x5c4c42, roughness: 0.78 });
  const brightLightMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const warmLightMat = new THREE.MeshBasicMaterial({ color: 0xfff8e8 });

  const wallZ = 6.2; // World distance ~8.4m behind the ride-on!

  // 1. Wide back atrium wall
  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(24, 5.5), wallWhiteMat);
  backWall.position.set(0, 2.75, wallZ);
  backWall.rotation.y = Math.PI;
  bgCorridor.add(backWall);

  // 2. Dark sage-green accent wall behind kiosk (center-back)
  const greenPanel = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 4.4), sageGreenMat);
  greenPanel.position.set(-0.2, 2.2, wallZ - 0.04);
  greenPanel.rotation.y = Math.PI;
  bgCorridor.add(greenPanel);

  // 3. Far-left luxury boutique opening (+X = +2.4 .. +6.4, wallZ)
  const portalTop = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.18, 0.22), darkFrameMat);
  portalTop.position.set(4.3, 3.6, wallZ - 0.08);
  bgCorridor.add(portalTop);
  for (const px of [2.2, 6.4]) {
    const col = new THREE.Mesh(new THREE.BoxGeometry(0.18, 3.6, 0.22), darkFrameMat);
    col.position.set(px, 1.8, wallZ - 0.08);
    bgCorridor.add(col);
  }
  const boutiqueBack = new THREE.Mesh(
    new THREE.BoxGeometry(4.1, 3.6, 0.12),
    new THREE.MeshStandardMaterial({ color: 0xecdec8, roughness: 0.72 })
  );
  boutiqueBack.position.set(4.3, 1.8, wallZ + 1.4);
  bgCorridor.add(boutiqueBack);
  for (let i = 0; i < 3; i++) {
    const shelf = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.1, 0.45), warmWoodMat);
    shelf.position.set(2.9 + i * 1.25, 0.55, wallZ + 1.05);
    bgCorridor.add(shelf);
  }
  const displayTable = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.9, 0.7), darkFrameMat);
  displayTable.position.set(4.8, 0.45, wallZ + 0.4);
  bgCorridor.add(displayTable);

  // Bright tall vertical illuminated storefront screen on far-left edge (creates bright vertical reflection on far-left tiles!)
  const lightboxFrame = new THREE.Mesh(new THREE.BoxGeometry(2.2, 4.2, 0.18), darkFrameMat);
  lightboxFrame.position.set(6.8, 2.1, wallZ - 0.12);
  bgCorridor.add(lightboxFrame);
  const lightboxScreen = new THREE.Mesh(
    new THREE.PlaneGeometry(2.0, 4.0),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(1.45, 1.48, 1.55) })
  );
  lightboxScreen.position.set(6.8, 2.1, wallZ - 0.22);
  lightboxScreen.rotation.y = Math.PI;
  bgCorridor.add(lightboxScreen);

  // 4. White promotional pop-up counter/kiosk centered neatly behind boy's head (wallZ - 0.85)
  const kioskGroup = new THREE.Group();
  kioskGroup.position.set(-0.55, 0, wallZ - 0.85);
  const kioskBody = new THREE.Mesh(new THREE.BoxGeometry(1.85, 1.22, 0.65), wallWhiteMat);
  kioskBody.position.y = 0.61;
  kioskGroup.add(kioskBody);
  const kioskFront = new THREE.Mesh(
    new THREE.PlaneGeometry(1.80, 1.18),
    new THREE.MeshStandardMaterial({ map: createKioskFrontTexture(), roughness: 0.62 })
  );
  kioskFront.position.set(0, 0.61, -0.33);
  kioskFront.rotation.y = Math.PI;
  kioskGroup.add(kioskFront);
  bgCorridor.add(kioskGroup);

  // 5. Two slanted white-framed mall promo stands with red headers to the right of kiosk
  const boardMat = new THREE.MeshStandardMaterial({ map: createPromoBoardTexture(), roughness: 0.65 });
  for (const [bx, rotY] of [[-2.5, 0.08], [-3.55, 0.06]]) {
    const stand = new THREE.Group();
    stand.position.set(bx, 0, wallZ - 0.65);
    stand.rotation.y = rotY;
    const panel = new THREE.Mesh(new THREE.BoxGeometry(0.88, 1.88, 0.05), wallWhiteMat);
    panel.position.y = 1.08;
    panel.rotation.x = 0.07;
    stand.add(panel);
    const poster = new THREE.Mesh(new THREE.PlaneGeometry(0.80, 1.76), boardMat);
    poster.position.set(0, 1.08, -0.028);
    poster.rotation.y = Math.PI;
    poster.rotation.x = -0.07;
    stand.add(poster);
    for (const fx of [-0.32, 0.32]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.25, 8), wallWhiteMat);
      leg.position.set(fx, 0.125, 0);
      stand.add(leg);
    }
    bgCorridor.add(stand);
  }

  // 6. Warm dark graphic poster wall on far right
  const rightPoster = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 4.2), darkPosterMat);
  rightPoster.position.set(-5.6, 2.1, wallZ - 0.04);
  rightPoster.rotation.y = Math.PI;
  bgCorridor.add(rightPoster);

  // 7. Real overhead recessed ceiling downlights (FrontSide facing -Y: visible strictly in Reflector!)
  // Bright HDR white so rows of crisp glowing oval reflections sparkle across the left mall tiles!
  const brightDownlightMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 3.18, 3.1), side: THREE.FrontSide });
  const warmDownlightMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 2.5, 2.35), side: THREE.FrontSide });
  const ceilingLightGeo = new THREE.CircleGeometry(0.18, 18);
  ceilingLightGeo.rotateX(Math.PI / 2);
  for (let row = 0; row < 5; row++) {
    for (let col = 0; col < 5; col++) {
      const lx = 5.4 - col * 0.88 + (row % 2) * 0.14;
      const lz = 0.8 + row * 1.12;
      const disc = new THREE.Mesh(ceilingLightGeo, col < 3 ? brightDownlightMat : warmDownlightMat);
      disc.position.set(lx, 3.4, lz);
      bgCorridor.add(disc);
    }
  }

  // 8. Illuminated overhead "COACH" boutique fascia sign placed along the exact optical reflection
  //    ray so its crisp inverted "CO∀CH" glow falls onto the glossy tiles right in front-left of the cat!
  const coachMat = new THREE.MeshBasicMaterial({
    map: createCoachSignTexture(),
    color: new THREE.Color(2.4, 2.4, 2.4),
    transparent: true,
    opacity: 0.95,
    side: THREE.FrontSide,
  });
  const coachSign = new THREE.Mesh(new THREE.PlaneGeometry(1.65, 0.41), coachMat);
  coachSign.position.set(2.35, 2.55, 2.35);
  coachSign.rotation.x = Math.PI / 2;
  coachSign.rotation.z = -0.14;
  bgCorridor.add(coachSign);

  return {
    floorGroup,
    mallBgGroup,
    reflector,
    floorTileMat,
    resizeReflector(w, h) {
      const scale = Math.min(window.devicePixelRatio || 1, 1.5) * 0.7;
      reflector.getRenderTarget().setSize(
        Math.max(256, Math.round(w * scale)),
        Math.max(256, Math.round(h * scale))
      );
    },
  };
}
