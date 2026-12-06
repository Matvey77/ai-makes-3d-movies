import * as THREE from 'three';
import {
  createCatHeadTexture,
  createCatEyeTexture,
  createSpeakerGrillTextures,
  createChestMedallionTexture,
  createNoseBadgeTexture,
  createWheelCapTextures,
  createDiamondPlateTextures,
  createLeatherBumpTexture,
} from './textures.js';

function createStadiumShape(halfStraight, radius, curveSegs = 32) {
  const shape = new THREE.Shape();
  shape.absarc(halfStraight, 0, radius, -Math.PI / 2, Math.PI / 2, false);
  shape.absarc(-halfStraight, 0, radius, Math.PI / 2, (3 * Math.PI) / 2, false);
  shape.closePath();
  shape.curveSegments = curveSegs;
  return shape;
}

function createStadiumLoopCurve(halfStraight, radius, y, samples = 80) {
  const shape = createStadiumShape(halfStraight, radius, 36);
  const pts2 = shape.getSpacedPoints(samples);
  pts2.pop();
  const pts3 = pts2.map(p => new THREE.Vector3(p.x, y, -p.y));
  return new THREE.CatmullRomCurve3(pts3, true, 'centripetal');
}

function createTaperedTubeGeometry(curve, tubularSegs, radialSegs, radiusFn) {
  const frames = curve.computeFrenetFrames(tubularSegs, false);
  const positions = [];
  const normals = [];
  const uvs = [];
  const indices = [];

  const P = new THREE.Vector3();
  const N = new THREE.Vector3();
  const V = new THREE.Vector3();

  for (let i = 0; i <= tubularSegs; i++) {
    const t = i / tubularSegs;
    curve.getPointAt(t, P);
    const r = radiusFn(t);
    const normal = frames.normals[i];
    const binormal = frames.binormals[i];

    for (let j = 0; j <= radialSegs; j++) {
      const v = (j / radialSegs) * Math.PI * 2;
      const sinV = Math.sin(v);
      const cosV = -Math.cos(v);
      N.set(
        cosV * normal.x + sinV * binormal.x,
        cosV * normal.y + sinV * binormal.y,
        cosV * normal.z + sinV * binormal.z
      ).normalize();
      V.copy(P).addScaledVector(N, r);
      positions.push(V.x, V.y, V.z);
      normals.push(N.x, N.y, N.z);
      uvs.push(t, j / radialSegs);
    }
  }

  for (let i = 1; i <= tubularSegs; i++) {
    for (let j = 1; j <= radialSegs; j++) {
      const a = (radialSegs + 1) * (i - 1) + (j - 1);
      const b = (radialSegs + 1) * i + (j - 1);
      const c = (radialSegs + 1) * i + j;
      const d = (radialSegs + 1) * (i - 1) + j;
      indices.push(a, b, d, b, c, d);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function enableShadows(root) {
  root.traverse(obj => {
    if (obj.isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });
}

export function buildCatCar() {
  const root = new THREE.Group();
  root.name = 'cat_car_root';

  // --- Shared High-Realism PBR Materials ---
  const blueShellMat = new THREE.MeshPhysicalMaterial({
    color: 0x025cc4,
    roughness: 0.12,
    metalness: 0.03,
    clearcoat: 1.0,
    clearcoatRoughness: 0.032,
    reflectivity: 0.96,
  });

  const whiteGlossMat = new THREE.MeshPhysicalMaterial({
    color: 0xf1f3f6,
    roughness: 0.2,
    metalness: 0.02,
    clearcoat: 0.88,
    clearcoatRoughness: 0.09,
  });

  const creamStripMat = new THREE.MeshPhysicalMaterial({
    color: 0xe6e2d8,
    roughness: 0.34,
    metalness: 0.02,
    clearcoat: 0.45,
  });

  const pearlGrayMat = new THREE.MeshPhysicalMaterial({
    color: 0xcfd5dc,
    roughness: 0.22,
    metalness: 0.05,
    clearcoat: 0.85,
    clearcoatRoughness: 0.09,
  });

  const champagneTrimMat = new THREE.MeshPhysicalMaterial({
    color: 0xb8b2a6,
    roughness: 0.36,
    metalness: 0.16,
    clearcoat: 0.45,
  });

  const blackRubberMat = new THREE.MeshStandardMaterial({
    color: 0x202226,
    roughness: 0.56,
    metalness: 0.05,
  });

  const darkHousingMat = new THREE.MeshStandardMaterial({
    color: 0x22262d,
    roughness: 0.42,
    metalness: 0.25,
  });

  const silverMetalMat = new THREE.MeshStandardMaterial({
    color: 0xc2c9d2,
    roughness: 0.26,
    metalness: 0.82,
  });

  const chromeScrewMat = new THREE.MeshStandardMaterial({
    color: 0xdfe6ee,
    roughness: 0.18,
    metalness: 0.92,
  });

  const speakerTex = createSpeakerGrillTextures();
  const speakerLedMat = new THREE.MeshStandardMaterial({
    map: speakerTex.map,
    emissive: new THREE.Color(0x1680ff),
    emissiveMap: speakerTex.emissiveMap,
    emissiveIntensity: 1.45,
    roughness: 0.32,
    metalness: 0.15,
  });

  const startBtnLedMat = new THREE.MeshStandardMaterial({
    color: 0xbcd8ff,
    emissive: 0x4ca6ff,
    emissiveIntensity: 0.9,
    roughness: 0.15,
    metalness: 0.6,
  });

  const leatherBump = createLeatherBumpTexture();
  const saddleMat = new THREE.MeshPhysicalMaterial({
    color: 0x16181c,
    roughness: 0.34,
    metalness: 0.05,
    clearcoat: 0.4,
    clearcoatRoughness: 0.24,
    bumpMap: leatherBump,
    bumpScale: 0.0022,
  });

  const diamondTex = createDiamondPlateTextures();
  const footrestMat = new THREE.MeshStandardMaterial({
    color: 0xd9e0e8,
    metalness: 0.9,
    roughness: 0.28,
    bumpMap: diamondTex.bumpMap,
    bumpScale: 0.0045,
    roughnessMap: diamondTex.roughnessMap,
  });

  const wheelCapTex = createWheelCapTextures();
  const wheelCapMat = new THREE.MeshPhysicalMaterial({
    map: wheelCapTex.map,
    bumpMap: wheelCapTex.bumpMap,
    bumpScale: 0.004,
    roughness: 0.3,
    metalness: 0.22,
    clearcoat: 0.45,
    clearcoatRoughness: 0.15,
  });

  // Reusable tiny stainless screw helper
  const screwGeo = new THREE.CylinderGeometry(0.0042, 0.0042, 0.004, 12);
  function makeScrew(x, y, z, rx = 0, ry = 0, rz = 0) {
    const s = new THREE.Mesh(screwGeo, chromeScrewMat);
    s.position.set(x, y, z);
    s.rotation.set(rx, ry, rz);
    return s;
  }

  // =========================================================================
  // 1. BASE — Thick ribbed black rubber bumper + glossy blue deck + white piping
  // =========================================================================
  const baseGroup = new THREE.Group();
  baseGroup.name = 'base';

  // Hidden caster wheels touching y=0
  const casterGeo = new THREE.CylinderGeometry(0.02, 0.02, 0.016, 14);
  casterGeo.rotateX(Math.PI / 2);
  for (const [cx, cz] of [[0.34, -0.18], [0.34, 0.18], [-0.34, -0.18], [-0.34, 0.18]]) {
    const caster = new THREE.Mesh(casterGeo, blackRubberMat);
    caster.position.set(cx, 0.02, cz);
    baseGroup.add(caster);
  }

  // Recessed undercarriage skirt
  const underShape = createStadiumShape(0.24, 0.265);
  const underGeo = new THREE.ExtrudeGeometry(underShape, {
    depth: 0.025,
    bevelEnabled: true,
    bevelThickness: 0.005,
    bevelSize: 0.005,
    bevelSegments: 2,
    curveSegments: 28,
  });
  underGeo.rotateX(-Math.PI / 2);
  const underMesh = new THREE.Mesh(underGeo, blackRubberMat);
  underMesh.position.y = 0.016;
  baseGroup.add(underMesh);

  // Thick black ribbed rubber bumper ring
  const bumperShape = createStadiumShape(0.265, 0.315);
  const bumperGeo = new THREE.ExtrudeGeometry(bumperShape, {
    depth: 0.094,
    bevelEnabled: true,
    bevelThickness: 0.021,
    bevelSize: 0.019,
    bevelSegments: 6,
    curveSegments: 40,
  });
  bumperGeo.rotateX(-Math.PI / 2);
  const bumperMesh = new THREE.Mesh(bumperGeo, blackRubberMat);
  bumperMesh.position.y = 0.034;
  baseGroup.add(bumperMesh);

  // 2 subtle sleek protective rubber ribs wrapping bumper
  for (const ry of [0.064, 0.098]) {
    const ribCurve = createStadiumLoopCurve(0.265, 0.334, ry, 84);
    const ribGeo = new THREE.TubeGeometry(ribCurve, 96, 0.0046, 10, true);
    baseGroup.add(new THREE.Mesh(ribGeo, blackRubberMat));
  }

  // Glossy bright blue lower deck/skirt
  const deckShape = createStadiumShape(0.256, 0.292);
  const deckGeo = new THREE.ExtrudeGeometry(deckShape, {
    depth: 0.044,
    bevelEnabled: true,
    bevelThickness: 0.016,
    bevelSize: 0.014,
    bevelSegments: 6,
    curveSegments: 40,
  });
  deckGeo.rotateX(-Math.PI / 2);
  const deckMesh = new THREE.Mesh(deckGeo, blueShellMat);
  deckMesh.position.y = 0.134;
  baseGroup.add(deckMesh);

  // Crisp white outer trim piping between black bumper and blue deck
  const outerTrimCurve = createStadiumLoopCurve(0.262, 0.313, 0.146, 84);
  baseGroup.add(new THREE.Mesh(new THREE.TubeGeometry(outerTrimCurve, 104, 0.0095, 12, true), whiteGlossMat));

  // Front U-shaped white floor trim curving around the chest column to front wheel arches (crop_body_wheels.png!)
  const frontUTrimPts = [];
  for (let i = 0; i <= 28; i++) {
    const a = -Math.PI * 0.56 + (i / 28) * Math.PI * 1.12;
    frontUTrimPts.push(new THREE.Vector3(0.26 + Math.cos(a) * 0.236, 0.186, Math.sin(a) * 0.236));
  }
  const frontUTrimCurve = new THREE.CatmullRomCurve3(frontUTrimPts);
  baseGroup.add(new THREE.Mesh(new THREE.TubeGeometry(frontUTrimCurve, 44, 0.0085, 10, false), whiteGlossMat));

  root.add(baseGroup);

  // =========================================================================
  // 2. BODY — Contoured blue hull, chest badges, sensors, champagne trim arch, twin pods
  // =========================================================================
  const bodyGroup = new THREE.Group();
  bodyGroup.name = 'body';

  // Sculpted front chest / neck column
  const chestGeo = new THREE.SphereGeometry(1, 40, 32);
  const cPos = chestGeo.attributes.position;
  for (let i = 0; i < cPos.count; i++) {
    let x = cPos.getX(i);
    let y = cPos.getY(i);
    let z = cPos.getZ(i);
    const taper = 1.0 - 0.17 * Math.max(0, y);
    x *= 0.205 * taper;
    y *= 0.205;
    z *= 0.214 * taper;
    x += 0.022 * Math.cos(y * 5.0);
    cPos.setXYZ(i, x, y, z);
  }
  chestGeo.computeVertexNormals();
  const chestMesh = new THREE.Mesh(chestGeo, blueShellMat);
  chestMesh.position.set(0.268, 0.34, 0);
  bodyGroup.add(chestMesh);

  // Smooth contoured scooter main hull
  const hullShape = new THREE.Shape();
  hullShape.moveTo(-0.42, 0.184);
  hullShape.lineTo(0.35, 0.184);
  hullShape.quadraticCurveTo(0.445, 0.21, 0.44, 0.32);
  hullShape.quadraticCurveTo(0.38, 0.46, 0.19, 0.462);
  hullShape.bezierCurveTo(0.05, 0.45, -0.06, 0.375, -0.19, 0.38);
  hullShape.bezierCurveTo(-0.31, 0.385, -0.37, 0.45, -0.425, 0.455);
  hullShape.quadraticCurveTo(-0.475, 0.435, -0.475, 0.32);
  hullShape.quadraticCurveTo(-0.47, 0.20, -0.42, 0.184);

  const hullGeo = new THREE.ExtrudeGeometry(hullShape, {
    depth: 0.286,
    bevelEnabled: true,
    bevelThickness: 0.056,
    bevelSize: 0.042,
    bevelSegments: 16,
    curveSegments: 48,
  });
  hullGeo.translate(0, 0, -0.143);
  bodyGroup.add(new THREE.Mesh(hullGeo, blueShellMat));

  // Smooth rear haunches blend
  const rumpGeo = new THREE.SphereGeometry(0.195, 32, 24);
  rumpGeo.scale(1.12, 0.88, 1.09);
  const rumpMesh = new THREE.Mesh(rumpGeo, blueShellMat);
  rumpMesh.position.set(-0.295, 0.308, 0);
  bodyGroup.add(rumpMesh);

  // Sweeping champagne-silver contour piping: continuous proud line framing speaker arch & wrapping behind saddle!
  for (const side of [-1, 1]) {
    const trimPts = [
      new THREE.Vector3(0.062, 0.192, side * 0.200),
      new THREE.Vector3(0.044, 0.280, side * 0.208),
      new THREE.Vector3(-0.025, 0.328, side * 0.210),
      new THREE.Vector3(-0.145, 0.348, side * 0.212),
      new THREE.Vector3(-0.275, 0.402, side * 0.210),
      new THREE.Vector3(-0.382, 0.462, side * 0.175),
      new THREE.Vector3(-0.435, 0.488, side * 0.095),
      new THREE.Vector3(-0.452, 0.494, 0),
    ];
    const trimCurve = new THREE.CatmullRomCurve3(trimPts);
    bodyGroup.add(new THREE.Mesh(new THREE.TubeGeometry(trimCurve, 60, 0.0085, 10, false), champagneTrimMat));
  }

  // Dark recessed pocket behind the twin side speaker pods
  for (const side of [-1, 1]) {
    const recess = new THREE.Mesh(new THREE.BoxGeometry(0.21, 0.105, 0.022), darkHousingMat);
    recess.position.set(-0.055, 0.244, side * 0.184);
    bodyGroup.add(recess);
  }

  // Twin side mini-speaker pods with radial 12-wedge blue LED texture (crop_boy.png!)
  for (const side of [-1, 1]) {
    const podConfigs = [
      { x: 0.002, y: 0.252, r: 0.040 },
      { x: -0.092, y: 0.248, r: 0.036 },
    ];
    for (const cfg of podConfigs) {
      const pod = new THREE.Group();
      pod.position.set(cfg.x, cfg.y, side * 0.195);
      pod.rotation.x = side * -0.10;

      // Light-gray chunky cylinder housing
      const housing = new THREE.Mesh(
        new THREE.CylinderGeometry(cfg.r, cfg.r * 1.07, 0.034, 28),
        pearlGrayMat
      );
      housing.rotation.x = Math.PI / 2;
      pod.add(housing);

      // Radial blue-wedge LED speaker grill face
      const faceGeo = new THREE.CircleGeometry(cfg.r * 0.78, 28);
      if (side < 0) faceGeo.rotateY(Math.PI);
      const face = new THREE.Mesh(faceGeo, speakerLedMat);
      face.position.z = side * 0.0176;
      pod.add(face);

      bodyGroup.add(pod);
    }
  }

  // Small recessed black circular sensor / bumper button on front blue fender ahead of front wheels (crop_cat_head.png!)
  for (const side of [-1, 1]) {
    const sensorRing = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.015, 0.012, 18), darkHousingMat);
    sensorRing.rotation.z = Math.PI / 2;
    sensorRing.rotation.y = side * -0.52;
    sensorRing.position.set(0.352, 0.248, side * 0.205);
    bodyGroup.add(sensorRing);
  }

  // Upper chest raised white vertical-oval emblem medallion right under cat chin (crop_cat_head.png!)
  const medallionMat = new THREE.MeshPhysicalMaterial({
    map: createChestMedallionTexture(),
    roughness: 0.22,
    clearcoat: 0.85,
    clearcoatRoughness: 0.08,
  });
  const medallionGroup = new THREE.Group();
  medallionGroup.position.set(0.474, 0.402, 0);
  medallionGroup.rotation.z = 0.22;
  const medBack = new THREE.Mesh(new THREE.CylinderGeometry(0.044, 0.048, 0.014, 32), whiteGlossMat);
  medBack.rotation.z = Math.PI / 2;
  medBack.scale.set(1.26, 1.0, 0.88);
  const medDisc = new THREE.Mesh(new THREE.CircleGeometry(0.042, 32), medallionMat);
  medDisc.scale.set(0.88, 1.22, 1);
  medDisc.rotation.y = Math.PI / 2;
  medDisc.position.x = 0.0085;
  medallionGroup.add(medBack, medDisc);
  bodyGroup.add(medallionGroup);

  // Lower oval front nose sticker decal ("小爱", crop_body_wheels.png!)
  const noseBadgeMat = new THREE.MeshPhysicalMaterial({
    map: createNoseBadgeTexture(),
    roughness: 0.18,
    clearcoat: 0.92,
    clearcoatRoughness: 0.06,
  });
  const noseBadgeGroup = new THREE.Group();
  noseBadgeGroup.position.set(0.486, 0.278, 0);
  noseBadgeGroup.rotation.z = 0.28;
  const ovalBack = new THREE.Mesh(new THREE.CylinderGeometry(0.056, 0.058, 0.012, 36), silverMetalMat);
  ovalBack.rotation.z = Math.PI / 2;
  ovalBack.scale.set(1, 0.78, 1.2);
  const ovalBadge = new THREE.Mesh(new THREE.CircleGeometry(0.055, 36), noseBadgeMat);
  ovalBadge.scale.set(1.2, 0.78, 1);
  ovalBadge.rotation.y = Math.PI / 2;
  ovalBadge.position.x = 0.007;
  noseBadgeGroup.add(ovalBack, ovalBadge);
  bodyGroup.add(noseBadgeGroup);

  root.add(bodyGroup);

  // =========================================================================
  // 3. WHEELS — 4 plump pearl-white wheel domes with 3 screws + 6-blade shutter aperture caps
  // =========================================================================
  const wheelsGroup = new THREE.Group();
  wheelsGroup.name = 'wheels';
  const spinningCaps = [];

  function createSideWheelPod(radius, side) {
    const pod = new THREE.Group();

    const lathePts = [
      new THREE.Vector2(radius * 0.72, 0.0),
      new THREE.Vector2(radius * 1.04, 0.014),
      new THREE.Vector2(radius * 1.08, 0.048),
      new THREE.Vector2(radius * 0.99, 0.082),
      new THREE.Vector2(radius * 0.80, 0.095),
      new THREE.Vector2(radius * 0.72, 0.085),
    ];
    const housingGeo = new THREE.LatheGeometry(lathePts, 40);
    housingGeo.rotateX(side > 0 ? Math.PI / 2 : -Math.PI / 2);
    pod.add(new THREE.Mesh(housingGeo, pearlGrayMat));

    // 3 tiny stainless mounting screws around the white dome lip (visible in crop_body_wheels.png!)
    for (const ang of [Math.PI * 0.5, Math.PI * 1.08, -Math.PI * 0.08]) {
      const s = makeScrew(
        Math.cos(ang) * radius * 0.95,
        Math.sin(ang) * radius * 0.95,
        side * 0.078,
        Math.PI / 2,
        0,
        0
      );
      pod.add(s);
    }

    // Exact 6-blade camera-shutter aperture cap
    const capGeo = new THREE.CircleGeometry(radius * 0.77, 40);
    if (side < 0) capGeo.rotateY(Math.PI);
    const cap = new THREE.Mesh(capGeo, wheelCapMat);
    cap.position.z = side * 0.088;
    pod.add(cap);
    spinningCaps.push({ mesh: cap, side });

    return pod;
  }

  for (const w of [
    { x: 0.21, y: 0.258, z: -0.196, r: 0.114, side: -1 },
    { x: 0.21, y: 0.258, z: 0.196, r: 0.114, side: 1 },
    { x: -0.30, y: 0.256, z: -0.193, r: 0.106, side: -1 },
    { x: -0.30, y: 0.256, z: 0.193, r: 0.106, side: 1 },
  ]) {
    const pod = createSideWheelPod(w.r, w.side);
    pod.position.set(w.x, w.y, w.z);
    wheelsGroup.add(pod);
  }
  root.add(wheelsGroup);

  // =========================================================================
  // 4. FOOTRESTS — Mirror-shiny diamond-plate aluminum sheet with 4 corner screws
  // =========================================================================
  const footrestsGroup = new THREE.Group();
  footrestsGroup.name = 'footrests';

  const padShape = new THREE.Shape();
  {
    const x = -0.155, y = -0.06, w = 0.31, h = 0.12, r = 0.016;
    padShape.moveTo(x + r, y);
    padShape.lineTo(x + w - r, y);
    padShape.quadraticCurveTo(x + w, y, x + w, y + r);
    padShape.lineTo(x + w, y + h - r);
    padShape.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    padShape.lineTo(x + r, y + h);
    padShape.quadraticCurveTo(x, y + h, x, y + h - r);
    padShape.lineTo(x, y + r);
    padShape.quadraticCurveTo(x, y, x + r, y);
  }
  const padGeo = new THREE.ExtrudeGeometry(padShape, {
    depth: 0.008,
    bevelEnabled: true,
    bevelThickness: 0.0025,
    bevelSize: 0.0025,
    bevelSegments: 2,
  });
  padGeo.rotateX(-Math.PI / 2);

  for (const side of [-1, 1]) {
    const padGroup = new THREE.Group();
    padGroup.position.set(-0.045, 0.186, side * 0.238);
    padGroup.rotation.x = side * 0.06;
    padGroup.add(new THREE.Mesh(padGeo, footrestMat));
    for (const [sx, sz] of [[-0.135, -0.044], [0.135, -0.044], [-0.135, 0.044], [0.135, 0.044]]) {
      padGroup.add(makeScrew(sx, 0.011, sz));
    }
    footrestsGroup.add(padGroup);
  }
  root.add(footrestsGroup);

  // =========================================================================
  // 5. SEAT & YOKE STEERING — Pebbled saddle + power button + motorcycle-yoke handlebar
  // =========================================================================
  const seatSteerGroup = new THREE.Group();
  seatSteerGroup.name = 'seat_steer';

  // Contoured glossy-satin black vinyl saddle
  const saddleShape = new THREE.Shape();
  saddleShape.moveTo(-0.375, 0.456);
  saddleShape.quadraticCurveTo(-0.28, 0.398, -0.16, 0.395);
  saddleShape.quadraticCurveTo(-0.02, 0.396, 0.11, 0.438);
  saddleShape.quadraticCurveTo(0.13, 0.462, 0.09, 0.468);
  saddleShape.quadraticCurveTo(-0.04, 0.434, -0.16, 0.434);
  saddleShape.quadraticCurveTo(-0.28, 0.438, -0.358, 0.486);
  saddleShape.quadraticCurveTo(-0.396, 0.494, -0.375, 0.456);

  const saddleGeo = new THREE.ExtrudeGeometry(saddleShape, {
    depth: 0.214,
    bevelEnabled: true,
    bevelThickness: 0.036,
    bevelSize: 0.024,
    bevelSegments: 6,
    curveSegments: 24,
  });
  saddleGeo.translate(0, 0, -0.107);
  seatSteerGroup.add(new THREE.Mesh(saddleGeo, saddleMat));

  // Shiny chrome/blue-lit circular start/power button on front saddle (crop_boy.png!)
  const btnBezel = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.018, 0.008, 22), chromeScrewMat);
  btnBezel.position.set(-0.005, 0.470, 0);
  btnBezel.rotation.z = -0.14;
  seatSteerGroup.add(btnBezel);
  const btnCore = new THREE.Mesh(new THREE.CylinderGeometry(0.010, 0.010, 0.009, 20), startBtnLedMat);
  btnCore.position.set(-0.005, 0.471, 0);
  btnCore.rotation.z = -0.14;
  seatSteerGroup.add(btnCore);

  // Metal steering shaft emerging from flanged mounting collar on blue cowl (crop_cat_head.png!)
  const shaftFlange = new THREE.Mesh(new THREE.CylinderGeometry(0.030, 0.036, 0.014, 22), silverMetalMat);
  shaftFlange.position.set(0.118, 0.458, 0);
  shaftFlange.rotation.z = 0.42;
  seatSteerGroup.add(shaftFlange);

  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.015, 0.11, 20), silverMetalMat);
  shaft.position.set(0.098, 0.498, 0);
  shaft.rotation.z = 0.42;
  seatSteerGroup.add(shaft);

  // Compact motorcycle/yoke steering assembly (exact match to crop_cat_head.png & crop_boy.png!)
  const steeringPivot = new THREE.Group();
  steeringPivot.name = 'steering_wheel';
  steeringPivot.position.set(0.068, 0.562, 0);
  steeringPivot.rotation.z = 0.48; // tilted comfortably toward rider

  // Chunky matte-black cylindrical steering pod right under yoke
  const steerPod = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.034, 0.066, 26), darkHousingMat);
  steerPod.position.y = -0.044;
  steeringPivot.add(steerPod);

  // Silver-gray angled crossbar yoke plate
  const yokeBar = new THREE.Mesh(new THREE.BoxGeometry(0.056, 0.022, 0.155), silverMetalMat);
  yokeBar.position.y = -0.004;
  steeringPivot.add(yokeBar);

  // Glossy white domed central console cap (prominent white hub visible in photo!)
  const whiteCap = new THREE.Mesh(new THREE.SphereGeometry(0.052, 28, 18, 0, Math.PI * 2, 0, Math.PI * 0.55), whiteGlossMat);
  whiteCap.scale.set(1.02, 0.58, 1.12);
  whiteCap.position.y = 0.002;
  steeringPivot.add(whiteCap);

  // Chrome dial/button in center of white console cap
  const dialRing = new THREE.Mesh(new THREE.CylinderGeometry(0.020, 0.022, 0.008, 22), chromeScrewMat);
  dialRing.position.y = 0.032;
  steeringPivot.add(dialRing);

  // Compact rounded dark-gray oval handlebar grip loops on left & right sides (exact crop_cat_head.png!)
  for (const side of [-1, 1]) {
    const gripLoop = new THREE.Mesh(new THREE.TorusGeometry(0.030, 0.0115, 14, 28), darkHousingMat);
    gripLoop.rotation.x = Math.PI / 2;
    gripLoop.scale.set(1.25, 0.92, 1.0);
    gripLoop.position.set(0.0, 0.002, side * 0.095);
    steeringPivot.add(gripLoop);

    // Light-gray grip outer accent ring
    const gripTrim = new THREE.Mesh(new THREE.TorusGeometry(0.030, 0.0035, 8, 24), silverMetalMat);
    gripTrim.rotation.x = Math.PI / 2;
    gripTrim.scale.set(1.25, 0.92, 1.0);
    gripTrim.position.set(0.0, 0.012, side * 0.095);
    steeringPivot.add(gripTrim);
  }
  seatSteerGroup.add(steeringPivot);

  root.add(seatSteerGroup);

  // =========================================================================
  // 6. TAIL — Sculpted molded glossy blue spiral cat tail fin (crop_boy.png!)
  // =========================================================================
  const tailGroup = new THREE.Group();
  tailGroup.name = 'tail';

  // Sculpted wide molded tail base fin rising behind saddle
  const tailBase = new THREE.Mesh(new THREE.SphereGeometry(0.068, 24, 18), blueShellMat);
  tailBase.scale.set(1.1, 1.3, 0.72);
  tailBase.position.set(-0.445, 0.495, 0);
  tailGroup.add(tailBase);

  // Plump glossy blue outer spiral coil wrapping seamlessly out of tail base
  const tailCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.415, 0.44, 0),
    new THREE.Vector3(-0.485, 0.475, 0),
    new THREE.Vector3(-0.528, 0.545, 0),
    new THREE.Vector3(-0.492, 0.606, 0),
    new THREE.Vector3(-0.432, 0.598, 0),
    new THREE.Vector3(-0.422, 0.548, 0),
    new THREE.Vector3(-0.456, 0.535, 0),
  ]);
  const tailGeo = createTaperedTubeGeometry(tailCurve, 48, 20, t => 0.038 * (1 - 0.32 * t));
  tailGroup.add(new THREE.Mesh(tailGeo, blueShellMat));

  const tailTip = new THREE.Mesh(new THREE.SphereGeometry(0.0255, 18, 14), blueShellMat);
  tailTip.position.set(-0.456, 0.535, 0);
  tailGroup.add(tailTip);
  root.add(tailGroup);

  // =========================================================================
  // 7. HEAD — Glossy cat head, white collar sweep, double eyelashes, 3-lobe tuft, ears
  // =========================================================================
  const headAssembly = new THREE.Group();
  headAssembly.name = 'head_assembly';
  headAssembly.position.set(0.328, 0.618, 0);
  headAssembly.rotation.z = -0.14;

  const headGroup = new THREE.Group();
  headGroup.name = 'head';

  const headGeo = new THREE.SphereGeometry(1, 64, 48);
  const hPos = headGeo.attributes.position;
  for (let i = 0; i < hPos.count; i++) {
    let x = hPos.getX(i);
    let y = hPos.getY(i);
    let z = hPos.getZ(i);
    const cheekBoost = 1.0 + 0.068 * Math.exp(-Math.pow((y + 0.24) / 0.44, 2));
    const muzzleOut = 1.0 + 0.058 * Math.max(0, x) * Math.exp(-Math.pow((y + 0.2) / 0.55, 2));
    x *= 0.208 * muzzleOut;
    y *= 0.194;
    z *= 0.214 * cheekBoost;
    hPos.setXYZ(i, x, y, z);
  }
  headGeo.computeVertexNormals();

  const headPaintMat = new THREE.MeshPhysicalMaterial({
    map: createCatHeadTexture(),
    roughness: 0.15,
    metalness: 0.03,
    clearcoat: 1.0,
    clearcoatRoughness: 0.045,
  });
  headGroup.add(new THREE.Mesh(headGeo, headPaintMat));

  // Oversized oval anime eyes + pearl-gray bezel with screw + DOUBLE forked eyelashes (crop_cat_head.png!)
  for (const side of [-1, 1]) {
    const eyePivot = new THREE.Group();
    const azimuth = side * 0.65;
    const rSurface = 0.206;
    eyePivot.position.set(
      Math.cos(azimuth) * rSurface,
      -0.022,
      Math.sin(azimuth) * (rSurface * 1.04)
    );
    eyePivot.lookAt(
      Math.cos(azimuth) * 1.5,
      -0.042,
      Math.sin(azimuth) * 1.55
    );

    // Pale pearl-gray molded orbital eye bezel
    const eyeBezel = new THREE.Mesh(
      new THREE.TorusGeometry(0.064, 0.0085, 12, 36),
      pearlGrayMat
    );
    eyeBezel.scale.set(0.88, 1.08, 0.62);
    eyePivot.add(eyeBezel);

    // Tiny chrome Phillips screw on outer-top eye rim (crop_cat_head.png!)
    const lashDir = side < 0 ? 1 : -1;
    eyePivot.add(makeScrew(lashDir * 0.038, 0.042, 0.008, Math.PI / 2, 0, 0));

    // Glossy convex anime eye lens with planar frontal UV mapping
    const eyeLensGeo = new THREE.SphereGeometry(0.062, 32, 20, 0, Math.PI * 2, 0, Math.PI * 0.45);
    eyeLensGeo.rotateX(Math.PI / 2);
    eyeLensGeo.scale(0.88, 1.08, 0.34);
    const ePos = eyeLensGeo.attributes.position;
    const eUv = eyeLensGeo.attributes.uv;
    for (let i = 0; i < ePos.count; i++) {
      eUv.setXY(
        i,
        0.5 + ePos.getX(i) / (2 * 0.062 * 0.88),
        0.5 + ePos.getY(i) / (2 * 0.062 * 1.08)
      );
    }
    eUv.needsUpdate = true;

    const eyeMat = new THREE.MeshPhysicalMaterial({
      map: createCatEyeTexture(side),
      roughness: 0.05,
      metalness: 0.02,
      clearcoat: 1.0,
      clearcoatRoughness: 0.025,
    });
    const eyeLens = new THREE.Mesh(eyeLensGeo, eyeMat);
    eyeLens.position.z = -0.006;
    eyePivot.add(eyeLens);

    // SIGNATURE DOUBLE FORKED BLACK EYELASHES at upper-outer corner (exact crop_cat_head.png!)
    const upperLash = new THREE.CatmullRomCurve3([
      new THREE.Vector3(lashDir * 0.036, 0.046, 0.008),
      new THREE.Vector3(lashDir * 0.055, 0.057, 0.002),
      new THREE.Vector3(lashDir * 0.070, 0.068, -0.007),
    ]);
    const lowerLash = new THREE.CatmullRomCurve3([
      new THREE.Vector3(lashDir * 0.042, 0.037, 0.008),
      new THREE.Vector3(lashDir * 0.064, 0.042, 0.001),
      new THREE.Vector3(lashDir * 0.082, 0.046, -0.008),
    ]);
    eyePivot.add(new THREE.Mesh(createTaperedTubeGeometry(upperLash, 10, 8, t => 0.0074 * (1 - 0.78 * t)), blackRubberMat));
    eyePivot.add(new THREE.Mesh(createTaperedTubeGeometry(lowerLash, 10, 8, t => 0.0082 * (1 - 0.78 * t)), blackRubberMat));

    headGroup.add(eyePivot);
  }

  // Glossy black cute button nose on front of white muzzle
  const noseGeo = new THREE.SphereGeometry(0.019, 20, 14);
  noseGeo.scale(0.75, 0.9, 1.15);
  const noseMesh = new THREE.Mesh(noseGeo, blackRubberMat);
  noseMesh.position.set(0.216, -0.046, 0);
  headGroup.add(noseMesh);

  // Sculpted 3-ridge pearl-gray glossy forehead hair tuft + 2 tiny screws (crop_cat_head.png!)
  const bangsGroup = new THREE.Group();
  bangsGroup.position.set(0.146, 0.126, 0);
  bangsGroup.rotation.z = -0.62;
  const bangLobes = [
    { pos: [0.002, 0.014, 0.0], scale: [0.072, 0.036, 0.042], rotY: 0.0 },
    { pos: [-0.012, 0.006, -0.044], scale: [0.062, 0.032, 0.036], rotY: -0.26 },
    { pos: [-0.012, 0.006, 0.044], scale: [0.062, 0.032, 0.036], rotY: 0.26 },
  ];
  for (const b of bangLobes) {
    const lobe = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 18), pearlGrayMat);
    lobe.scale.set(...b.scale);
    lobe.position.set(...b.pos);
    lobe.rotation.y = b.rotY;
    bangsGroup.add(lobe);
  }
  bangsGroup.add(makeScrew(-0.045, 0.024, -0.032, 0, 0, 0.2));
  bangsGroup.add(makeScrew(0.046, 0.016, 0.032, 0, 0, -0.2));
  headGroup.add(bangsGroup);

  // Swept-back pointed cat ears directly behind headband (white-gray front rim + glossy blue back!)
  const earProfile = new THREE.Shape();
  earProfile.moveTo(-0.056, 0);
  earProfile.quadraticCurveTo(-0.034, 0.088, 0, 0.126);
  earProfile.quadraticCurveTo(0.038, 0.088, 0.058, 0);
  earProfile.quadraticCurveTo(0, -0.014, -0.056, 0);

  const earOuterGeo = new THREE.ExtrudeGeometry(earProfile, {
    depth: 0.032,
    bevelEnabled: true,
    bevelThickness: 0.018,
    bevelSize: 0.012,
    bevelSegments: 5,
    curveSegments: 20,
  });
  earOuterGeo.translate(0, 0, -0.026);
  earOuterGeo.rotateY(Math.PI / 2);

  // Flat white-gray front edge cap on each ear (crop_cat_head.png!)
  const earFrontRim = new THREE.Shape();
  earFrontRim.moveTo(-0.048, 0.006);
  earFrontRim.quadraticCurveTo(-0.028, 0.082, 0, 0.116);
  earFrontRim.quadraticCurveTo(0.028, 0.082, 0.048, 0.006);
  earFrontRim.closePath();
  const earRimGeo = new THREE.ExtrudeGeometry(earFrontRim, {
    depth: 0.012,
    bevelEnabled: true,
    bevelThickness: 0.005,
    bevelSize: 0.004,
    bevelSegments: 3,
    curveSegments: 16,
  });
  earRimGeo.rotateY(Math.PI / 2);

  for (const side of [-1, 1]) {
    const ear = new THREE.Group();
    ear.position.set(-0.026, 0.138, side * 0.122);
    ear.rotation.x = side * 0.34;
    ear.rotation.y = side * -0.18;
    ear.rotation.z = -0.10;

    ear.add(new THREE.Mesh(earOuterGeo, blueShellMat));
    const frontFace = new THREE.Mesh(earRimGeo, pearlGrayMat);
    frontFace.position.set(0.012, 0.002, 0);
    ear.add(frontFace);
    ear.add(makeScrew(0.024, 0.096, 0, 0, 0, -Math.PI / 2));

    headGroup.add(ear);
  }

  headAssembly.add(headGroup);

  // =========================================================================
  // 8. HEADPHONES — White headband w/ cream groove + Y-bracket + pearl-gray radial LED earcups
  // =========================================================================
  const headphonesGroup = new THREE.Group();
  headphonesGroup.name = 'headphones';

  // White arch headband hugging smoothly over the crown
  const bandPts = [];
  const bandSteps = 36;
  for (let i = 0; i <= bandSteps; i++) {
    const t = i / bandSteps;
    const ang = -Math.PI * 0.50 + t * Math.PI * 1.00;
    const z = Math.sin(ang) * 0.228;
    const y = Math.cos(ang) * 0.214 - 0.014;
    const x = 0.022 + 0.024 * Math.cos(ang);
    bandPts.push(new THREE.Vector3(x, y, z));
  }
  const bandCurve = new THREE.CatmullRomCurve3(bandPts);

  const bandGeo = new THREE.TubeGeometry(bandCurve, 64, 0.022, 16, false);
  const bandMesh = new THREE.Mesh(bandGeo, whiteGlossMat);
  bandMesh.scale.set(1.22, 1.0, 1.0);
  headphonesGroup.add(bandMesh);

  // Recessed cream-white inner strip + twin crisp dark seam lines along headband crest (crop_cat_head.png!)
  function offsetBandPts(radialOffset, xOffset) {
    return bandPts.map(p => {
      const v = p.clone();
      const len = Math.hypot(v.y + 0.014, v.z) || 1;
      v.y += ((v.y + 0.014) / len) * radialOffset;
      v.z += (v.z / len) * radialOffset;
      v.x += xOffset;
      return v;
    });
  }
  const innerCreamCurve = new THREE.CatmullRomCurve3(offsetBandPts(0.021, 0.0));
  headphonesGroup.add(new THREE.Mesh(new THREE.TubeGeometry(innerCreamCurve, 60, 0.0085, 10, false), creamStripMat));

  // Two crisp dark seam lines flanking the cream strip
  for (const dx of [-0.0095, 0.0095]) {
    const seamCurve = new THREE.CatmullRomCurve3(offsetBandPts(0.0215, dx));
    headphonesGroup.add(new THREE.Mesh(new THREE.TubeGeometry(seamCurve, 60, 0.0024, 6, false), darkHousingMat));
  }

  // Pearl-gray stepped earcups + curved white top Y-bracket hood + radial 12-wedge blue LED face!
  const cupProfile = [
    new THREE.Vector2(0.066, 0.0),
    new THREE.Vector2(0.095, 0.008),
    new THREE.Vector2(0.098, 0.036),
    new THREE.Vector2(0.088, 0.058),
    new THREE.Vector2(0.068, 0.062),
    new THREE.Vector2(0.062, 0.054),
  ];

  for (const side of [-1, 1]) {
    const cupGroup = new THREE.Group();
    cupGroup.position.set(0.004, -0.044, side * 0.204);
    cupGroup.rotation.y = side * -0.05;
    cupGroup.rotation.x = side * 0.08;

    // Pearl-gray chunky earcup dome
    const cupLathe = new THREE.LatheGeometry(cupProfile, 40);
    cupLathe.rotateX(side > 0 ? Math.PI / 2 : -Math.PI / 2);
    cupGroup.add(new THREE.Mesh(cupLathe, pearlGrayMat));

    // Curved white top Y-bracket hood hugging upper half of earcup (exact crop_cat_head.png!)
    const hoodArc = new THREE.TorusGeometry(0.098, 0.0135, 12, 28, Math.PI * 0.62);
    hoodArc.rotateZ(Math.PI * 0.19);
    const hood = new THREE.Mesh(hoodArc, whiteGlossMat);
    hood.position.set(0.004, 0.006, side * 0.026);
    cupGroup.add(hood);

    // 2 tiny stainless screws on earcup rim (12 o'clock and front 9 o'clock — visible in crop_cat_head.png!)
    cupGroup.add(makeScrew(0.0, 0.086, side * 0.044, Math.PI / 2, 0, 0));
    cupGroup.add(makeScrew(0.084, -0.004, side * 0.044, Math.PI / 2, 0, 0));

    // Radial 12-wedge royal-blue LED speaker grill disc (with emissiveMap!)
    const grillGeo = new THREE.CircleGeometry(0.065, 36);
    if (side < 0) grillGeo.rotateY(Math.PI);
    const grill = new THREE.Mesh(grillGeo, speakerLedMat);
    grill.position.z = side * 0.057;
    cupGroup.add(grill);

    headphonesGroup.add(cupGroup);
  }

  headAssembly.add(headphonesGroup);
  root.add(headAssembly);

  enableShadows(root);

  // Export exact world-space anchor points for rider.js
  root.updateMatrixWorld(true);
  const leftGrip = new THREE.Vector3(0, 0.006, -0.095).applyMatrix4(steeringPivot.matrixWorld);
  const rightGrip = new THREE.Vector3(0, 0.006, 0.095).applyMatrix4(steeringPivot.matrixWorld);

  const anchors = {
    saddleCenter: new THREE.Vector3(-0.175, 0.448, 0),
    leftGrip,
    rightGrip,
    leftFootrest: new THREE.Vector3(-0.050, 0.195, -0.236),
    rightFootrest: new THREE.Vector3(-0.050, 0.195, 0.236),
  };

  return {
    root,
    groups: {
      base: baseGroup,
      body: bodyGroup,
      head: headGroup,
      headphones: headphonesGroup,
      wheels: wheelsGroup,
      footrests: footrestsGroup,
      seat_steer: seatSteerGroup,
      tail: tailGroup,
    },
    anchors,
    controls: {
      steeringPivot,
      ledMaterial: speakerLedMat,
      startBtnLedMat,
      spinningCaps,
    },
  };
}
