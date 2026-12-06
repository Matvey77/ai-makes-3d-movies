import * as THREE from 'three';
import {
  createTshirtTexture,
  createSleeveTexture,
  createBoyFaceTexture,
  createSneakerUpperTexture,
  createCottonBumpTexture,
} from './textures.js';

function createTaperedLimb(curve, tubularSegs, radialSegs, radiusFn, creaseAmp = 0) {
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
    const baseR = radiusFn(t);
    const normal = frames.normals[i];
    const binormal = frames.binormals[i];

    for (let j = 0; j <= radialSegs; j++) {
      const v = (j / radialSegs) * Math.PI * 2;
      const sinV = Math.sin(v);
      const cosV = -Math.cos(v);

      // Subtle natural cloth crease modulation when creaseAmp > 0
      const fold = creaseAmp > 0
        ? 1 + creaseAmp * (Math.sin(t * 22 + v * 2) * 0.55 + Math.cos(t * 13 - v * 3) * 0.45)
        : 1;
      const r = baseR * fold;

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

/**
 * High-detail mint-teal & lime-yellow kid's sneaker with BOA quick-lace tongue dial
 * matching crop_boy.png & crop_body_wheels.png!
 */
function createSneaker(materials, side) {
  const shoe = new THREE.Group();

  // Front mint-turquoise chunky outsole/toe bumper
  const frontSoleShape = new THREE.Shape();
  frontSoleShape.moveTo(-0.015, -0.036);
  frontSoleShape.quadraticCurveTo(0.042, -0.039, 0.082, -0.028);
  frontSoleShape.quadraticCurveTo(0.102, 0.0, 0.082, 0.028);
  frontSoleShape.quadraticCurveTo(0.042, 0.039, -0.015, 0.036);
  frontSoleShape.closePath();

  const frontSoleGeo = new THREE.ExtrudeGeometry(frontSoleShape, {
    depth: 0.018,
    bevelEnabled: true,
    bevelThickness: 0.005,
    bevelSize: 0.004,
    bevelSegments: 3,
    curveSegments: 20,
  });
  frontSoleGeo.rotateX(-Math.PI / 2);
  const frontSole = new THREE.Mesh(frontSoleGeo, materials.sneakerMint);
  frontSole.position.y = 0.004;
  shoe.add(frontSole);

  // Rear bright lime-yellow sculpted heel midsole wedge (distinctive yellow heel in crop_boy.png!)
  const rearSoleShape = new THREE.Shape();
  rearSoleShape.moveTo(-0.078, -0.029);
  rearSoleShape.quadraticCurveTo(-0.045, -0.037, 0.004, -0.036);
  rearSoleShape.lineTo(0.004, 0.036);
  rearSoleShape.quadraticCurveTo(-0.045, 0.037, -0.078, 0.029);
  rearSoleShape.quadraticCurveTo(-0.094, 0.0, -0.078, -0.029);

  const rearSoleGeo = new THREE.ExtrudeGeometry(rearSoleShape, {
    depth: 0.023,
    bevelEnabled: true,
    bevelThickness: 0.005,
    bevelSize: 0.004,
    bevelSegments: 3,
    curveSegments: 18,
  });
  rearSoleGeo.rotateX(-Math.PI / 2);
  const rearSole = new THREE.Mesh(rearSoleGeo, materials.sneakerYellow);
  rearSole.position.y = 0.004;
  shoe.add(rearSole);

  // Sculpted breathable teal/olive/yellow sneaker upper
  const upperGeo = new THREE.SphereGeometry(1, 28, 20);
  const upPos = upperGeo.attributes.position;
  for (let i = 0; i < upPos.count; i++) {
    let x = upPos.getX(i);
    let y = upPos.getY(i);
    let z = upPos.getZ(i);
    if (y < 0) y *= 0.22;
    const toeSlope = x > 0 ? 1.0 - 0.34 * x : 1.0;
    x *= 0.088;
    y *= 0.046 * toeSlope;
    z *= 0.037 * (1.0 - 0.12 * Math.max(0, x / 0.088));
    upPos.setXYZ(i, x, y, z);
  }
  upperGeo.computeVertexNormals();
  const upper = new THREE.Mesh(upperGeo, materials.sneakerUpper);
  upper.position.set(0.004, 0.024, 0);
  shoe.add(upper);

  // Dark charcoal padded ankle collar
  const collar = new THREE.Mesh(
    new THREE.CylinderGeometry(0.030, 0.036, 0.036, 20),
    materials.sneakerDark
  );
  collar.position.set(-0.038, 0.052, 0);
  collar.rotation.z = -0.14;
  shoe.add(collar);

  // Padded mint-teal tongue + signature round black/teal BOA quick-lace dial button (crop_boy.png!)
  const tongue = new THREE.Mesh(
    new THREE.BoxGeometry(0.034, 0.032, 0.034),
    materials.sneakerMint
  );
  tongue.position.set(-0.006, 0.058, 0);
  tongue.rotation.z = -0.58;
  shoe.add(tongue);

  const dialOuter = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.014, 0.009, 20), materials.sneakerDark);
  dialOuter.position.set(-0.003, 0.068, 0);
  dialOuter.rotation.z = -0.58;
  shoe.add(dialOuter);

  const dialRing = new THREE.Mesh(new THREE.TorusGeometry(0.0085, 0.0022, 8, 18), materials.sneakerMint);
  dialRing.position.set(0.001, 0.071, 0);
  dialRing.rotation.x = Math.PI / 2;
  dialRing.rotation.y = 0.58;
  shoe.add(dialRing);

  // Wide mint-gray elastic criss-cross lace straps
  for (let i = 0; i < 3; i++) {
    const strap = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.0038, 0.026, 4, 8),
      materials.sneakerLace
    );
    strap.rotation.x = Math.PI / 2;
    strap.position.set(0.014 + i * 0.013, 0.054 - i * 0.006, 0);
    shoe.add(strap);
  }

  shoe.rotation.y = side * -0.16;
  return shoe;
}

export function buildRider(anchors) {
  const riderGroup = new THREE.Group();
  riderGroup.name = 'rider';

  // --- Materials ---
  const skinMat = new THREE.MeshStandardMaterial({
    color: 0xdfa782,
    roughness: 0.60,
    metalness: 0.02,
  });

  const faceMat = new THREE.MeshStandardMaterial({
    map: createBoyFaceTexture(),
    roughness: 0.56,
    metalness: 0.02,
  });

  const hairMat = new THREE.MeshStandardMaterial({
    color: 0x1d1917,
    roughness: 0.54,
    metalness: 0.05,
  });

  const tshirtMat = new THREE.MeshStandardMaterial({
    map: createTshirtTexture(),
    roughness: 0.88,
    metalness: 0.0,
  });

  const whiteClothMat = new THREE.MeshStandardMaterial({
    color: 0xf2f3f4,
    roughness: 0.88,
    metalness: 0.0,
  });

  const leftSleeveMat = new THREE.MeshStandardMaterial({
    map: createSleeveTexture(),
    roughness: 0.88,
    metalness: 0.0,
  });

  const cottonBump = createCottonBumpTexture();
  const joggerMat = new THREE.MeshStandardMaterial({
    color: 0x959ea8,
    roughness: 0.90,
    metalness: 0.0,
    bumpMap: cottonBump,
    bumpScale: 0.0032,
  });

  const joggerCuffMat = new THREE.MeshStandardMaterial({
    color: 0x808995,
    roughness: 0.92,
    metalness: 0.0,
  });

  const redTagMat = new THREE.MeshStandardMaterial({
    color: 0xb84148,
    roughness: 0.85,
  });

  const watchBandMat = new THREE.MeshStandardMaterial({
    color: 0x86c3e6,
    roughness: 0.44,
    metalness: 0.04,
  });

  const watchFaceMat = new THREE.MeshPhysicalMaterial({
    color: 0x192530,
    roughness: 0.14,
    clearcoat: 0.9,
  });

  const sneakerMats = {
    sneakerUpper: new THREE.MeshStandardMaterial({ map: createSneakerUpperTexture(), roughness: 0.72 }),
    sneakerMint: new THREE.MeshStandardMaterial({ color: 0x4cc2ac, roughness: 0.58 }),
    sneakerYellow: new THREE.MeshStandardMaterial({ color: 0xd9e245, roughness: 0.52 }),
    sneakerDark: new THREE.MeshStandardMaterial({ color: 0x252c36, roughness: 0.78 }),
    sneakerLace: new THREE.MeshStandardMaterial({ color: 0xbfd4d0, roughness: 0.82 }),
  };

  // --- Natural forward-leaning child pose anchored to saddle, footrests & yoke ---
  const pelvisPos = anchors.saddleCenter.clone().add(new THREE.Vector3(-0.015, 0.042, 0));
  const shoulderCenter = pelvisPos.clone().add(new THREE.Vector3(0.088, 0.285, 0));
  const neckBase = shoulderCenter.clone().add(new THREE.Vector3(0.014, 0.024, 0));

  // =========================================================================
  // 1. PELVIS, RELAXED CREASED JOGGERS + RED HIP TAG + BOA SNEAKERS
  // =========================================================================
  const pelvis = new THREE.Mesh(new THREE.SphereGeometry(0.102, 24, 18), joggerMat);
  pelvis.scale.set(1.06, 0.72, 1.18);
  pelvis.position.copy(pelvisPos);
  riderGroup.add(pelvis);

  // Tiny red woven brand tag on outer-left hip seam (clearly visible in crop_boy.png!)
  const hipTag = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.013, 0.008), redTagMat);
  hipTag.position.set(pelvisPos.x - 0.045, pelvisPos.y + 0.008, -0.116);
  hipTag.rotation.set(0.1, 0.22, 0.42);
  riderGroup.add(hipTag);

  for (const side of [-1, 1]) {
    const hip = pelvisPos.clone().add(new THREE.Vector3(0.015, 0.004, side * 0.072));
    const footAnchor = side < 0 ? anchors.leftFootrest : anchors.rightFootrest;
    const ankle = footAnchor.clone().add(new THREE.Vector3(-0.026, 0.064, side * -0.004));
    const knee = new THREE.Vector3(
      (hip.x + ankle.x) * 0.5 + 0.122,
      pelvisPos.y - 0.018,
      side * 0.210
    );

    const legCurve = new THREE.CatmullRomCurve3([
      hip,
      hip.clone().lerp(knee, 0.5).add(new THREE.Vector3(0.012, 0.014, side * 0.016)),
      knee,
      knee.clone().lerp(ankle, 0.5).add(new THREE.Vector3(0.014, -0.002, side * 0.014)),
      ankle,
    ]);

    // Loose creased cotton jogger trousers with subtle fabric folds
    const legGeo = createTaperedLimb(
      legCurve,
      40,
      20,
      t => {
        if (t < 0.44) return 0.066 - 0.004 * (t / 0.44);
        if (t < 0.85) return 0.062 - 0.012 * ((t - 0.44) / 0.41);
        return 0.048 - 0.013 * ((t - 0.85) / 0.15);
      },
      0.045
    );
    riderGroup.add(new THREE.Mesh(legGeo, joggerMat));

    // Ribbed elastic gathered jogger ankle cuff
    const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.0115, 10, 22), joggerCuffMat);
    cuff.rotation.x = Math.PI / 2;
    cuff.position.copy(ankle).add(new THREE.Vector3(0, 0.004, 0));
    riderGroup.add(cuff);

    // Sneaker standing squarely on the aluminum diamond-plate footrest
    const sneaker = createSneaker(sneakerMats, side);
    sneaker.position.set(footAnchor.x + 0.012, footAnchor.y + 0.002, footAnchor.z);
    riderGroup.add(sneaker);
  }

  // =========================================================================
  // 2. UPPER BODY — Oversized draped white Nike graphic T-shirt
  // =========================================================================
  const upperBodyPivot = new THREE.Group();
  upperBodyPivot.name = 'rider_upper_body';
  upperBodyPivot.position.copy(pelvisPos);
  riderGroup.add(upperBodyPivot);

  const toLocal = v => v.clone().sub(pelvisPos);

  // Spine-curved relaxed kid's T-shirt torso (drapes naturally over hips without stiff rear flare!)
  const torsoH = 0.285;
  // thetaStart = -PI/2 aligns u=0.5 directly on +X (front chest print!)
  const torsoGeo = new THREE.CylinderGeometry(0.088, 0.098, torsoH, 36, 20, false, -Math.PI / 2, Math.PI * 2);
  const tPos = torsoGeo.attributes.position;
  for (let i = 0; i < tPos.count; i++) {
    let x = tPos.getX(i);
    let y = tPos.getY(i);
    let z = tPos.getZ(i);
    const yn = (y / (torsoH * 0.5)) * 0.5 + 0.5; // 0 bottom hem .. 1 shoulders
    // Natural curved spine forward lean (+X rises smoothly from pelvis to shoulders)
    const spineShiftX = 0.082 * Math.pow(yn, 1.15);
    // Gentle chest fullness & soft tucked waist hem (no spiky back wedge!)
    const waistProfile = 0.95 + 0.08 * Math.sin(yn * Math.PI);
    const backTuck = x < 0 ? 0.92 + 0.08 * yn : 1.0;
    x = x * 0.84 * waistProfile * backTuck + spineShiftX;
    z = z * (1.06 + 0.14 * yn);
    // Subtle natural cotton drape ripple near hem
    const hemWave = (1 - yn) * 0.0035 * Math.sin(Math.atan2(z, x - spineShiftX) * 5.0);
    x += hemWave;
    z += hemWave;
    tPos.setXYZ(i, x, y, z);
  }
  torsoGeo.computeVertexNormals();

  const torsoMesh = new THREE.Mesh(torsoGeo, tshirtMat);
  torsoMesh.position.set(0.0, 0.148, 0);
  upperBodyPivot.add(torsoMesh);

  // Smoothly blended shoulder yoke & snugly seated crew neckline rib
  const yoke = new THREE.Mesh(new THREE.SphereGeometry(0.098, 26, 18), whiteClothMat);
  yoke.scale.set(0.84, 0.44, 1.24);
  yoke.position.copy(toLocal(shoulderCenter)).add(new THREE.Vector3(-0.004, -0.006, 0));
  yoke.rotation.z = -0.22;
  upperBodyPivot.add(yoke);

  const collarRing = new THREE.Mesh(new THREE.TorusGeometry(0.039, 0.007, 10, 24), whiteClothMat);
  collarRing.rotation.x = Math.PI / 2;
  collarRing.rotation.y = 0.20;
  collarRing.position.copy(toLocal(neckBase)).add(new THREE.Vector3(-0.006, -0.008, 0));
  upperBodyPivot.add(collarRing);

  // =========================================================================
  // 3. LOOSE SHORT SLEEVES (WITH NIKE SWOOSH), SLENDER ARMS, SKY-BLUE WATCH & HANDS
  // =========================================================================
  for (const side of [-1, 1]) {
    const sh = toLocal(shoulderCenter).add(new THREE.Vector3(-0.006, -0.012, side * 0.104));
    const grip = toLocal(side < 0 ? anchors.leftGrip : anchors.rightGrip);
    // Natural driving elbow posture: left elbow relaxed down-back, right elbow slightly higher showing blue watch!
    const elbow = side < 0
      ? sh.clone().lerp(grip, 0.45).add(new THREE.Vector3(-0.042, -0.078, -0.046))
      : sh.clone().lerp(grip, 0.50).add(new THREE.Vector3(-0.015, -0.042, 0.046));

    // Loose short cotton sleeve blended cleanly from shoulder yoke
    const sleeveEnd = sh.clone().lerp(elbow, 0.72);
    const sleeveDir = sleeveEnd.clone().sub(sh);
    const sleeveLen = sleeveDir.length();
    const sleeveGeo = new THREE.CylinderGeometry(0.040, 0.050, sleeveLen, 24, 1, false, 0, Math.PI * 2);
    const sleeveMesh = new THREE.Mesh(sleeveGeo, side < 0 ? leftSleeveMat : whiteClothMat);
    sleeveMesh.position.copy(sh).addScaledVector(sleeveDir, 0.5);
    sleeveMesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), sleeveDir.clone().normalize());
    upperBodyPivot.add(sleeveMesh);

    const shCap = new THREE.Mesh(new THREE.SphereGeometry(0.042, 18, 14), whiteClothMat);
    shCap.scale.set(1.0, 0.92, 1.0);
    shCap.position.copy(sh);
    upperBodyPivot.add(shCap);

    // Slender child's arm reaching from sleeve -> elbow -> wrist at steering grip
    const wrist = grip.clone().add(new THREE.Vector3(-0.018, 0.002, side * 0.004));
    const armCurve = new THREE.CatmullRomCurve3([
      sh.clone().lerp(elbow, 0.5),
      elbow,
      wrist,
    ]);
    const armGeo = createTaperedLimb(armCurve, 26, 14, t => 0.025 * (1 - 0.24 * t));
    upperBodyPivot.add(new THREE.Mesh(armGeo, skinMat));

    // Chunky ribbed sky-blue kid's smartwatch on RIGHT wrist (+Z, clearly visible above steering hub!)
    if (side > 0) {
      const watchPos = armCurve.getPointAt(0.80);
      const watchTan = armCurve.getTangentAt(0.80);
      const watchGroup = new THREE.Group();
      watchGroup.position.copy(watchPos);
      watchGroup.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), watchTan);

      for (const dy of [-0.009, 0, 0.009]) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.0255, 0.0055, 8, 22), watchBandMat);
        ring.rotation.x = Math.PI / 2;
        ring.position.y = dy;
        watchGroup.add(ring);
      }

      const body = new THREE.Mesh(new THREE.BoxGeometry(0.030, 0.032, 0.015), watchBandMat);
      body.position.set(0.012, 0, -0.024);
      watchGroup.add(body);

      const face = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.024, 0.003), watchFaceMat);
      face.position.set(0.012, 0, -0.032);
      watchGroup.add(face);

      upperBodyPivot.add(watchGroup);
    }

    // Natural sculpted child's hand gripping the steering yoke loop
    const handGroup = new THREE.Group();
    handGroup.position.copy(grip);

    const palm = new THREE.Mesh(new THREE.SphereGeometry(0.022, 14, 12), skinMat);
    palm.scale.set(1.18, 0.85, 1.05);
    handGroup.add(palm);

    for (let f = 0; f < 4; f++) {
      const finger = new THREE.Mesh(new THREE.CapsuleGeometry(0.0046, 0.015, 4, 8), skinMat);
      finger.position.set(0.013, 0.006 - f * 0.0048, side * (-0.011 + f * 0.0075));
      finger.rotation.z = 0.85;
      handGroup.add(finger);
    }
    const thumb = new THREE.Mesh(new THREE.CapsuleGeometry(0.0054, 0.014, 4, 8), skinMat);
    thumb.position.set(-0.004, 0.016, side * -0.013);
    thumb.rotation.x = side * 0.65;
    handGroup.add(thumb);

    upperBodyPivot.add(handGroup);
  }

  // =========================================================================
  // 4. NECK, EXPRESSIVE CHILD'S HEAD & CHOPPY LAYERED FRINGED HAIRCUT
  // =========================================================================
  const neckMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.035, 0.066, 18), skinMat);
  neckMesh.position.copy(toLocal(neckBase)).add(new THREE.Vector3(0.006, 0.032, 0));
  neckMesh.rotation.z = -0.14;
  upperBodyPivot.add(neckMesh);

  const headPivot = new THREE.Group();
  headPivot.name = 'rider_head';
  headPivot.position.copy(toLocal(neckBase)).add(new THREE.Vector3(0.014, 0.125, 0));
  // Looking happily forward-left matching crop_boy.png!
  headPivot.rotation.set(0.04, 0.34, -0.05);
  upperBodyPivot.add(headPivot);

  // Sculpted child's head with soft cheeks, gentle chin taper & subtle nose bridge
  const skullGeo = new THREE.SphereGeometry(1, 44, 36);
  const sPos = skullGeo.attributes.position;
  for (let i = 0; i < sPos.count; i++) {
    let x = sPos.getX(i);
    let y = sPos.getY(i);
    let z = sPos.getZ(i);
    const jawTaper = y < 0 ? 1.0 + 0.16 * y : 1.0;
    const chinDrop = y < -0.55 && x > 0.2 ? 1.04 : 1.0;
    x *= 0.086 * jawTaper * chinDrop;
    y *= 0.097;
    z *= 0.079 * jawTaper;
    sPos.setXYZ(i, x, y, z);
  }
  skullGeo.computeVertexNormals();
  headPivot.add(new THREE.Mesh(skullGeo, faceMat));

  // Subtle natural child's nose
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.011, 14, 12), skinMat);
  nose.scale.set(0.95, 0.82, 0.85);
  nose.position.set(0.085, -0.012, 0);
  headPivot.add(nose);

  // Cute ears with subtle outer tilt (matching crop_boy.png)
  for (const side of [-1, 1]) {
    const ear = new THREE.Mesh(new THREE.SphereGeometry(0.0185, 14, 12), skinMat);
    ear.scale.set(0.58, 1.06, 0.44);
    ear.position.set(-0.008, -0.008, side * 0.078);
    ear.rotation.y = side * -0.28;
    headPivot.add(ear);
  }

  // Natural dark brown-black straight choppy fringed haircut (matching crop_boy.png!)
  const hairGroup = new THREE.Group();
  hairGroup.name = 'rider_hair';

  const hairDomeGeo = new THREE.SphereGeometry(1, 40, 28, 0, Math.PI * 2, 0, Math.PI * 0.49);
  const hdPos = hairDomeGeo.attributes.position;
  for (let i = 0; i < hdPos.count; i++) {
    let x = hdPos.getX(i);
    let y = hdPos.getY(i);
    let z = hdPos.getZ(i);
    const backFull = x < 0 ? 1.06 : 1.00;
    x *= 0.092 * backFull;
    y *= 0.102;
    z *= 0.085;
    hdPos.setXYZ(i, x, y, z);
  }
  hairDomeGeo.computeVertexNormals();
  // Smooth skull-hugging crown & subtle flush bangs (zero visor ledge in profile!)
  const hairDome = new THREE.Mesh(hairDomeGeo, hairMat);
  hairDome.position.set(-0.005, 0.015, 0);
  hairDome.rotation.z = 0.24;
  hairGroup.add(hairDome);

  // Close-cropped tapered back & rear-side hair blending smoothly behind ears
  const nape = new THREE.Mesh(new THREE.SphereGeometry(0.076, 24, 16), hairMat);
  nape.scale.set(0.98, 0.98, 1.05);
  nape.position.set(-0.025, 0.002, 0);
  hairGroup.add(nape);

  // Ultra-flush soft bangs rim blending seamlessly into painted choppy fringe on forehead
  const bangCount = 9;
  for (let i = 0; i < bangCount; i++) {
    const frac = (i / (bangCount - 1)) * 2 - 1;
    const ang = frac * 0.68;
    const lock = new THREE.Mesh(new THREE.SphereGeometry(0.015, 12, 10), hairMat);
    lock.scale.set(0.22, 1.15, 1.25);
    lock.position.set(
      Math.cos(ang) * 0.071,
      0.058 - Math.abs(frac) * 0.006,
      Math.sin(ang) * 0.066
    );
    lock.rotation.y = -ang;
    lock.rotation.z = -0.45;
    hairGroup.add(lock);
  }

  // Smooth temple-to-sideburn hair framing in front of ears
  for (const side of [-1, 1]) {
    const sb = new THREE.Mesh(new THREE.CapsuleGeometry(0.010, 0.032, 6, 10), hairMat);
    sb.position.set(0.012, 0.018, side * 0.073);
    sb.rotation.z = -0.18;
    hairGroup.add(sb);
  }

  headPivot.add(hairGroup);

  riderGroup.traverse(obj => {
    if (obj.isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });

  return {
    root: riderGroup,
    controls: {
      upperBodyPivot,
      headPivot,
      baseUpperPos: upperBodyPivot.position.clone(),
      baseHeadRot: headPivot.rotation.clone(),
    },
  };
}
