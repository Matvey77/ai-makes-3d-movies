import * as THREE from 'three';

function makeCanvas(w, h) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  return { canvas, ctx: canvas.getContext('2d') };
}

function finalizeTexture(canvas, { srgb = true, repeat = null, anisotropy = 8 } = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = anisotropy;
  if (repeat) {
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(repeat[0], repeat[1]);
  }
  tex.needsUpdate = true;
  return tex;
}

/**
 * Seamless equirectangular paint texture for the cat's head sphere:
 * - Vivid glossy cerulean blue upper shell matching the reference photo
 * - Pure-white lower muzzle/chin mask that sweeps UP behind the earcups
 *   around the lower-back of the head (clearly visible in crop_cat_head.png!).
 * Note: Default SphereGeometry has u=0.5 at +X (front nose), u=0.75 at -Z (left),
 * u=0.25 at +Z (right), u=0/1 at -X (back of head).
 */
export function createCatHeadTexture() {
  const { canvas, ctx } = makeCanvas(2048, 1024);

  // Rich deep glossy cerulean/royal blue matching the reference photo under ACES
  const grad = ctx.createLinearGradient(0, 0, 0, 1024);
  grad.addColorStop(0.0, '#0572db');
  grad.addColorStop(0.45, '#025cc4');
  grad.addColorStop(0.85, '#014ba8');
  grad.addColorStop(1.0, '#013c8c');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 2048, 1024);

  // White lower muzzle mask + upward sweep behind earcups toward back of head
  // Canvas x: 0 & 2048 = back (-X), 512 = right (+Z), 1024 = front (+X), 1536 = left (-Z)
  // Canvas y: 0 = top pole, 512 = equator, 1024 = bottom pole
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(0, 1024);
  // Behind head (-X, x=0): white band rises up to y=475 like a collar behind earcups
  ctx.lineTo(0, 480);
  // Sweep down smoothly behind right earcup (x=360..512) toward under right eye (x=660)
  ctx.bezierCurveTo(180, 485, 360, 560, 512, 650);
  // Flat clean cheek line under right eye, rising cleanly across front nose bridge (x=1024)
  ctx.bezierCurveTo(660, 660, 820, 625, 1024, 585);
  // Symmetric left cheek line under left eye (x=1380) to left earcup (x=1536)
  ctx.bezierCurveTo(1228, 625, 1388, 660, 1536, 650);
  // Sweep UP behind left earcup (x=1536..2048) to back collar (visible in crop_cat_head.png!)
  ctx.bezierCurveTo(1688, 560, 1868, 485, 2048, 480);
  ctx.lineTo(2048, 1024);
  ctx.closePath();

  const whiteGrad = ctx.createLinearGradient(0, 500, 0, 1024);
  whiteGrad.addColorStop(0.0, '#f5f7fa');
  whiteGrad.addColorStop(0.65, '#eceff3');
  whiteGrad.addColorStop(1.0, '#dce2e8');
  ctx.fillStyle = whiteGrad;
  ctx.fill();

  // Subtle painted-edge contour
  ctx.lineWidth = 6;
  ctx.strokeStyle = 'rgba(8, 86, 158, 0.22)';
  ctx.stroke();
  ctx.restore();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Exact glossy cat eye lens texture matching crop_cat_head.png:
 * - Warm deep espresso-black large iris filling inside a pale pearl-gray molded rim
 * - One prominent crisp white-silver circular catchlight on upper-front side
 * - Subtle dark-brown iris rim shading & glossy reflection hint
 */
export function createCatEyeTexture(side = -1) {
  const { canvas, ctx } = makeCanvas(512, 512);

  // Soft pearl-gray outer molded eye rim edge
  ctx.fillStyle = '#dde1e6';
  ctx.fillRect(0, 0, 512, 512);

  // Crisp thin dark outer ring separating rim from black lens
  ctx.fillStyle = '#252629';
  ctx.beginPath();
  ctx.arc(256, 256, 232, 0, Math.PI * 2);
  ctx.fill();

  // Deep glossy brownish-black oval iris/pupil
  const irisGrad = ctx.createRadialGradient(256, 268, 24, 256, 256, 224);
  irisGrad.addColorStop(0.0, '#181515');
  irisGrad.addColorStop(0.65, '#221e1e');
  irisGrad.addColorStop(0.92, '#302a29');
  irisGrad.addColorStop(1.0, '#1a1717');
  ctx.fillStyle = irisGrad;
  ctx.beginPath();
  ctx.arc(256, 256, 222, 0, Math.PI * 2);
  ctx.fill();

  // Signature single large soft-white circular catchlight on upper-front quadrant (exact photo match!)
  // For left eye (side = -1): upper-front (toward nose) is LEFT side of texture (x ~ 166)
  // For right eye (side = +1): upper-front (toward nose) is RIGHT side of texture (x ~ 346)
  const hx = side < 0 ? 168 : 344;
  ctx.fillStyle = '#eaedf0';
  ctx.beginPath();
  ctx.ellipse(hx, 186, 46, 56, side < 0 ? -0.14 : 0.14, 0, Math.PI * 2);
  ctx.fill();

  // Subtle top mall-light sheen arc
  const sheen = ctx.createRadialGradient(256, 90, 10, 256, 90, 120);
  sheen.addColorStop(0, 'rgba(255,255,255,0.22)');
  sheen.addColorStop(1, 'rgba(255,255,255,0.0)');
  ctx.fillStyle = sheen;
  ctx.beginPath();
  ctx.arc(256, 256, 218, 0, Math.PI * 2);
  ctx.fill();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Exact radial 12-wedge blue LED speaker grill texture for headphone earcups
 * AND twin side mini-speaker pods (matching crop_cat_head.png & crop_boy.png!).
 * Returns { map, emissiveMap } so ONLY the 12 royal-blue trapezoidal LED bars glow.
 */
export function createSpeakerGrillTextures() {
  const { canvas: cCol, ctx: ctxC } = makeCanvas(512, 512);
  const { canvas: cEm, ctx: ctxE } = makeCanvas(512, 512);

  // Dark charcoal circular speaker backing
  ctxC.fillStyle = '#1b1f26';
  ctxC.fillRect(0, 0, 512, 512);
  ctxE.fillStyle = '#000000';
  ctxE.fillRect(0, 0, 512, 512);

  // Subtle bevel rim around dark grill
  ctxC.strokeStyle = '#333b48';
  ctxC.lineWidth = 14;
  ctxC.beginPath();
  ctxC.arc(256, 256, 242, 0, Math.PI * 2);
  ctxC.stroke();

  // 12 radial trapezoidal royal-blue LED wedge segments (exact photo match!)
  const segments = 12;
  const rInner = 112;
  const rOuter = 208;
  const halfAngle = (Math.PI / segments) * 0.62;

  for (let i = 0; i < segments; i++) {
    const a = (i / segments) * Math.PI * 2;
    for (const [ctx, fill] of [[ctxC, '#156fe8'], [ctxE, '#0e7aff']]) {
      ctx.save();
      ctx.translate(256, 256);
      ctx.rotate(a);
      ctx.fillStyle = fill;
      ctx.beginPath();
      ctx.arc(0, 0, rOuter, -halfAngle, halfAngle);
      ctx.arc(0, 0, rInner, halfAngle, -halfAngle, true);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }
  }

  // Central light-gray perforated speaker hub disc
  ctxC.fillStyle = '#d3d9e0';
  ctxC.beginPath();
  ctxC.arc(256, 256, 86, 0, Math.PI * 2);
  ctxC.fill();

  ctxC.strokeStyle = '#252b34';
  ctxC.lineWidth = 8;
  ctxC.stroke();

  // 4 tiny dark speaker micro-holes in a neat square/diamond pattern (crop_cat_head.png!)
  ctxC.fillStyle = '#2c323b';
  for (const [dx, dy] of [[-24, -18], [24, -18], [-24, 18], [24, 18], [0, -34], [0, 34]]) {
    ctxC.beginPath();
    ctxC.arc(256 + dx, 256 + dy, 8.5, 0, Math.PI * 2);
    ctxC.fill();
  }

  return {
    map: finalizeTexture(cCol, { srgb: true }),
    emissiveMap: finalizeTexture(cEm, { srgb: true }),
  };
}

/**
 * Raised white-and-blue emblem medallion under the cat's chin (crop_cat_head.png).
 */
export function createChestMedallionTexture() {
  const { canvas, ctx } = makeCanvas(256, 320);
  ctx.fillStyle = '#eef2f6';
  ctx.fillRect(0, 0, 256, 320);

  // Outer blue decorative ring
  ctx.strokeStyle = '#286fa8';
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.ellipse(128, 160, 102, 134, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Stylized blue crest motif matching the embossed graphic on the ride-on's chest
  ctx.strokeStyle = '#1f649c';
  ctx.lineWidth = 8;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.arc(128, 160, 74, 0.2, Math.PI * 1.85);
  ctx.stroke();

  ctx.fillStyle = '#246da8';
  ctx.font = 'bold 92px "Segoe UI", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('S', 128, 162);

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Lower oval nose sticker decal matching crop_cat_head.png & crop_body_wheels.png:
 * pale metallic-silver oval with dark border, cute purple/pink cartoon mascot,
 * stylized Chinese lettering ("小爱") and dark footer text along bottom arc.
 */
export function createNoseBadgeTexture() {
  const { canvas, ctx } = makeCanvas(512, 340);

  // Metallic silver-white oval backdrop
  ctx.fillStyle = '#cfd6de';
  ctx.fillRect(0, 0, 512, 340);

  const bg = ctx.createLinearGradient(0, 16, 0, 324);
  bg.addColorStop(0.0, '#dce2ea');
  bg.addColorStop(0.55, '#c2cbd6');
  bg.addColorStop(1.0, '#aeb8c4');
  ctx.fillStyle = bg;
  ctx.beginPath();
  ctx.ellipse(256, 170, 236, 152, 0, 0, Math.PI * 2);
  ctx.fill();

  // Crisp dark border line
  ctx.strokeStyle = '#2a323d';
  ctx.lineWidth = 12;
  ctx.stroke();

  // Cute pink-magenta & violet mascot icon on right half
  ctx.fillStyle = '#b4568e';
  ctx.beginPath();
  ctx.ellipse(316, 158, 56, 62, -0.1, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = '#2c2233';
  ctx.lineWidth = 6;
  ctx.stroke();

  // Cute dark eyes on mascot
  ctx.fillStyle = '#1d1922';
  ctx.beginPath();
  ctx.arc(300, 146, 8, 0, Math.PI * 2);
  ctx.arc(332, 146, 8, 0, Math.PI * 2);
  ctx.fill();

  // Stylized Chinese title lettering ("小爱") + colorful accent bar
  ctx.fillStyle = '#334054';
  ctx.font = 'bold 84px "Microsoft YaHei", "Segoe UI", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('小爱', 182, 152);

  // Subtle green/cyan wave ribbon beneath text
  ctx.strokeStyle = '#39a78e';
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.moveTo(96, 224);
  ctx.quadraticCurveTo(256, 250, 412, 220);
  ctx.stroke();

  // Fine dark footer text along bottom curve
  ctx.fillStyle = '#262d38';
  ctx.font = 'bold 26px "Microsoft YaHei", sans-serif';
  ctx.fillText('智能游乐设备有限公司', 256, 276);

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * EXACT 6-blade geometric camera-shutter aperture wheel cap (matching crop_body_wheels.png!).
 * Matte charcoal-black polygonal shutter blades separated by razor-sharp straight white lines
 * tangent to a central circular/hexagonal white hub ring.
 */
export function createWheelCapTextures() {
  const { canvas: cCol, ctx: ctxC } = makeCanvas(512, 512);
  const { canvas: cBump, ctx: ctxB } = makeCanvas(512, 512);

  // Crisp off-white background (forms all the razor-sharp aperture lines!)
  ctxC.fillStyle = '#edf0f4';
  ctxC.fillRect(0, 0, 512, 512);
  ctxB.fillStyle = '#e5e5e5';
  ctxB.fillRect(0, 0, 512, 512);

  // Outer dark bevel rim
  ctxC.fillStyle = '#22252a';
  ctxC.beginPath();
  ctxC.arc(256, 256, 240, 0, Math.PI * 2);
  ctxC.fill();

  // Thin bright white ring inside outer dark rim
  ctxC.strokeStyle = '#e8ecf0';
  ctxC.lineWidth = 10;
  ctxC.beginPath();
  ctxC.arc(256, 256, 220, 0, Math.PI * 2);
  ctxC.stroke();

  // Dark interior disc clipped to r=214, then sliced by 6 tangent white aperture lines!
  ctxC.save();
  ctxC.beginPath();
  ctxC.arc(256, 256, 214, 0, Math.PI * 2);
  ctxC.clip();

  ctxC.fillStyle = '#24272c';
  ctxC.fillRect(0, 0, 512, 512);

  // 6 straight white shutter slit lines tangent to inner radius r=54
  ctxC.strokeStyle = '#edf0f4';
  ctxC.lineWidth = 13;
  ctxB.strokeStyle = '#383838';
  ctxB.lineWidth = 13;

  const rHub = 54;
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2 + 0.18;
    // Line tangent to circle rHub at angle a, extending outward along tangent direction
    const tx = 256 + Math.cos(a) * rHub;
    const ty = 256 + Math.sin(a) * rHub;
    const dx = -Math.sin(a);
    const dy = Math.cos(a);
    const x1 = tx - dx * 36;
    const y1 = ty - dy * 36;
    const x2 = tx + dx * 240;
    const y2 = ty + dy * 240;
    for (const ctx of [ctxC, ctxB]) {
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    }
  }

  // Central dark aperture hole with crisp white outline
  ctxC.fillStyle = '#262a30';
  ctxC.beginPath();
  ctxC.arc(256, 256, 48, 0, Math.PI * 2);
  ctxC.fill();
  ctxC.strokeStyle = '#edf0f4';
  ctxC.lineWidth = 11;
  ctxC.stroke();

  // Small metallic hub dot in very center
  ctxC.fillStyle = '#6c737d';
  ctxC.beginPath();
  ctxC.arc(256, 256, 16, 0, Math.PI * 2);
  ctxC.fill();
  ctxC.restore();

  return {
    map: finalizeTexture(cCol, { srgb: true }),
    bumpMap: finalizeTexture(cBump, { srgb: false }),
  };
}

/**
 * Shiny diamond-plate aluminum tread for footrests (matching crop_boy.png).
 */
export function createDiamondPlateTextures() {
  const { canvas: cBump, ctx: ctxB } = makeCanvas(256, 256);
  const { canvas: cRough, ctx: ctxR } = makeCanvas(256, 256);

  ctxB.fillStyle = '#3c3c3c';
  ctxB.fillRect(0, 0, 256, 256);
  ctxR.fillStyle = '#404040';
  ctxR.fillRect(0, 0, 256, 256);

  // Subtle mirror-brushed metallic streaks
  for (let y = 0; y < 256; y += 2) {
    const v = 36 + ((y * 19) % 14);
    ctxR.fillStyle = `rgb(${v},${v},${v})`;
    ctxR.fillRect(0, y, 256, 1);
  }

  // Bold alternating 45° diamond tread lozenges
  const step = 36;
  for (let gy = 0; gy < 8; gy++) {
    for (let gx = 0; gx < 8; gx++) {
      const cx = gx * step + step * 0.5;
      const cy = gy * step + step * 0.5;
      const angle = ((gx + gy) % 2 === 0 ? 1 : -1) * (Math.PI / 4);
      for (const [ctx, col] of [[ctxB, '#f4f4f4'], [ctxR, '#1c1c1c']]) {
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(angle);
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.ellipse(0, 0, 12, 3.6, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }
  }

  return {
    bumpMap: finalizeTexture(cBump, { srgb: false, repeat: [2.8, 1.8] }),
    roughnessMap: finalizeTexture(cRough, { srgb: false, repeat: [2.8, 1.8] }),
  };
}

/**
 * Subtle pebbled black vinyl grain for the saddle.
 */
export function createLeatherBumpTexture() {
  const { canvas, ctx } = makeCanvas(256, 256);
  ctx.fillStyle = '#7e7e7e';
  ctx.fillRect(0, 0, 256, 256);

  let seed = 4219;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  for (let i = 0; i < 2200; i++) {
    const x = rand() * 256;
    const y = rand() * 256;
    const r = 1.0 + rand() * 1.8;
    const shade = Math.floor(114 + rand() * 56);
    ctx.fillStyle = `rgb(${shade},${shade},${shade})`;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  return finalizeTexture(canvas, { srgb: false, repeat: [4, 4] });
}

/**
 * Boy's white cotton graphic T-shirt (matching crop_boy.png: orange basketball
 * near upper chest + cute dark/white cartoon bear/character below it + red hem accent).
 */
export function createTshirtTexture() {
  const { canvas, ctx } = makeCanvas(1024, 1024);

  ctx.fillStyle = '#f2f3f4';
  ctx.fillRect(0, 0, 1024, 1024);

  // Subtle cotton fabric shading creases
  for (let i = 0; i < 6; i++) {
    const gx = 140 + i * 150;
    const g = ctx.createLinearGradient(gx - 35, 0, gx + 35, 0);
    g.addColorStop(0, 'rgba(140,145,155,0)');
    g.addColorStop(0.5, 'rgba(140,145,155,0.06)');
    g.addColorStop(1, 'rgba(140,145,155,0)');
    ctx.fillStyle = g;
    ctx.fillRect(gx - 35, 0, 70, 1024);
  }

  // Front chest center u = 0.5 => x = 512
  const cx = 512;
  const cy = 470;

  // Orange basketball upper graphic (shifted slightly toward left chest like crop_boy.png)
  const bx = cx + 18;
  const by = cy - 48;
  const ballGrad = ctx.createRadialGradient(bx - 16, by - 16, 10, bx, by, 72);
  ballGrad.addColorStop(0, '#f78d3c');
  ballGrad.addColorStop(1, '#cf5818');
  ctx.fillStyle = ballGrad;
  ctx.beginPath();
  ctx.arc(bx, by, 68, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = '#251e1c';
  ctx.lineWidth = 6;
  ctx.stroke();

  // Basketball ribs
  ctx.beginPath();
  ctx.moveTo(bx - 66, by - 4);
  ctx.quadraticCurveTo(bx, by + 18, bx + 66, by - 4);
  ctx.moveTo(bx - 4, by - 66);
  ctx.quadraticCurveTo(bx + 18, by, bx - 4, by + 66);
  ctx.stroke();

  // Dark cartoon character / basketball jersey graphic right below the ball
  ctx.fillStyle = '#1e222b';
  ctx.beginPath();
  ctx.roundRect(cx - 86, cy + 16, 176, 174, 34);
  ctx.fill();

  // White mascot head / hoodie details on dark graphic
  ctx.fillStyle = '#f2f4f7';
  ctx.beginPath();
  ctx.arc(cx + 8, cy + 84, 48, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = '#1e222b';
  ctx.beginPath();
  ctx.arc(cx - 10, cy + 80, 9, 0, Math.PI * 2);
  ctx.arc(cx + 26, cy + 80, 9, 0, Math.PI * 2);
  ctx.fill();

  // Small red accent stripe near lower graphic hem (visible in crop_boy.png)
  ctx.fillStyle = '#cf3f38';
  ctx.fillRect(cx - 48, cy + 196, 96, 18);

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Boy's left sleeve texture with crisp small black curved Nike-style swoosh (crop_boy.png!).
 */
export function createSleeveTexture() {
  const { canvas, ctx } = makeCanvas(512, 512);
  ctx.fillStyle = '#f2f3f4';
  ctx.fillRect(0, 0, 512, 512);

  // Placed on outer-left side of sleeve near bottom cuff (exact spot in crop_boy.png)
  ctx.save();
  ctx.translate(256, 392);
  ctx.rotate(-0.18);
  ctx.fillStyle = '#1b1d22';
  ctx.beginPath();
  ctx.moveTo(-42, -6);
  ctx.quadraticCurveTo(-18, 22, 58, -14);
  ctx.quadraticCurveTo(-8, 12, -26, -12);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Boy's realistic stylized portrait face texture matching crop_boy.png:
 * warm soft Asian child skin tones, expressive dark almond eyes glancing front-left,
 * soft natural brows, gentle nose bridge/under-eye shading, happy slightly open mouth.
 */
export function createBoyFaceTexture() {
  const { canvas, ctx } = makeCanvas(1024, 1024);

  // Warm natural skin gradient with soft forehead/chin tone variation
  const skin = ctx.createLinearGradient(0, 120, 0, 920);
  skin.addColorStop(0.0, '#e3b28e');
  skin.addColorStop(0.45, '#dfa883');
  skin.addColorStop(0.85, '#d49a74');
  skin.addColorStop(1.0, '#c78c68');
  ctx.fillStyle = skin;
  ctx.fillRect(0, 0, 1024, 1024);

  // Soft realistic facial shading: eye sockets, cheeks, temple warmth
  for (const [cx, cy, r, col] of [
    [400, 585, 68, 'rgba(218, 118, 102, 0.17)'],
    [624, 585, 68, 'rgba(218, 118, 102, 0.17)'],
    [432, 488, 52, 'rgba(135, 86, 62, 0.13)'],
    [592, 488, 52, 'rgba(135, 86, 62, 0.13)'],
    [512, 580, 42, 'rgba(255, 226, 200, 0.16)'],
  ]) {
    const g = ctx.createRadialGradient(cx, cy, 6, cx, cy, r);
    g.addColorStop(0, col);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
  }

  // Soft realistic choppy straight bangs hairline painted onto forehead (exact crop_boy.png!)
  ctx.fillStyle = '#1b1715';
  ctx.beginPath();
  ctx.moveTo(200, 0);
  ctx.lineTo(824, 0);
  ctx.lineTo(824, 375);
  for (let x = 820; x >= 204; x -= 22) {
    const jitter = ((x * 17) % 21) - 10;
    const arch = Math.pow((x - 512) / 340, 2) * 20;
    ctx.lineTo(x, 396 - arch + jitter);
    ctx.lineTo(x - 11, 366 - arch);
  }
  ctx.closePath();
  ctx.fill();

  // Soft natural brows (slightly arched, dark brown-black, feathered strokes)
  ctx.strokeStyle = 'rgba(42, 32, 26, 0.78)';
  ctx.lineWidth = 10;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(392, 444);
  ctx.quadraticCurveTo(432, 428, 472, 440);
  ctx.moveTo(552, 440);
  ctx.quadraticCurveTo(592, 428, 632, 444);
  ctx.stroke();

  // Natural expressive almond eyes gazing slightly toward boy's left (-Z => higher u => +x)
  for (const ex of [434, 590]) {
    // Soft almond sclera
    ctx.fillStyle = '#f5f2ef';
    ctx.beginPath();
    ctx.moveTo(ex - 34, 502);
    ctx.quadraticCurveTo(ex, 476, ex + 34, 500);
    ctx.quadraticCurveTo(ex, 520, ex - 34, 502);
    ctx.closePath();
    ctx.fill();

    // Rich dark brown iris shifted subtly toward boy's left (+x)
    const ix = ex + 6;
    const iris = ctx.createRadialGradient(ix, 500, 3, ix, 498, 21);
    iris.addColorStop(0, '#16110e');
    iris.addColorStop(0.7, '#2a1e18');
    iris.addColorStop(1, '#1a120e');
    ctx.fillStyle = iris;
    ctx.beginPath();
    ctx.arc(ix, 499, 19.5, 0, Math.PI * 2);
    ctx.fill();

    // Crisp bright catchlight
    ctx.fillStyle = 'rgba(255,255,255,0.92)';
    ctx.beginPath();
    ctx.arc(ix - 5, 492, 5.5, 0, Math.PI * 2);
    ctx.fill();

    // Upper lash line & subtle eyelid crease
    ctx.strokeStyle = '#251a15';
    ctx.lineWidth = 6.5;
    ctx.beginPath();
    ctx.moveTo(ex - 35, 501);
    ctx.quadraticCurveTo(ex, 474, ex + 35, 499);
    ctx.stroke();

    ctx.strokeStyle = 'rgba(130, 82, 58, 0.45)';
    ctx.lineWidth = 3.5;
    ctx.beginPath();
    ctx.moveTo(ex - 26, 480);
    ctx.quadraticCurveTo(ex, 466, ex + 26, 479);
    ctx.stroke();
  }

  // Subtle nostrils shadow below sculpted nose tip
  ctx.fillStyle = 'rgba(118, 72, 52, 0.35)';
  ctx.beginPath();
  ctx.ellipse(498, 584, 8, 4.5, 0.2, 0, Math.PI * 2);
  ctx.ellipse(526, 584, 8, 4.5, -0.2, 0, Math.PI * 2);
  ctx.fill();

  // Excited open happy mouth (exact expression in crop_boy.png)
  ctx.fillStyle = '#733235';
  ctx.beginPath();
  ctx.moveTo(466, 636);
  ctx.quadraticCurveTo(512, 626, 558, 636);
  ctx.quadraticCurveTo(550, 672, 512, 674);
  ctx.quadraticCurveTo(474, 672, 466, 636);
  ctx.closePath();
  ctx.fill();

  // Subtle upper teeth glint & natural soft coral-pink lips
  ctx.fillStyle = '#f2eeea';
  ctx.beginPath();
  ctx.roundRect(486, 634, 52, 12, 5);
  ctx.fill();

  ctx.strokeStyle = 'rgba(176, 98, 92, 0.72)';
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.moveTo(466, 636);
  ctx.quadraticCurveTo(512, 622, 558, 636);
  ctx.stroke();

  ctx.strokeStyle = 'rgba(182, 104, 96, 0.62)';
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.arc(512, 650, 34, 0.35, Math.PI - 0.35);
  ctx.stroke();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Detailed mint-teal & lime-yellow sneaker upper texture (crop_boy.png).
 */
export function createSneakerUpperTexture() {
  const { canvas, ctx } = makeCanvas(512, 256);

  // Breathable sage-teal mesh base
  ctx.fillStyle = '#4f9c8e';
  ctx.fillRect(0, 0, 512, 256);

  // Fine mesh weave texture
  ctx.fillStyle = 'rgba(32, 68, 64, 0.22)';
  for (let y = 0; y < 256; y += 6) {
    for (let x = 0; x < 512; x += 6) {
      ctx.fillRect(x + ((y / 6) % 2) * 3, y, 2, 2);
    }
  }

  // Mint-turquoise mudguard band along lower half
  ctx.fillStyle = '#4ec2ad';
  ctx.fillRect(0, 165, 512, 91);

  // Wavy lime-yellow & dark-charcoal athletic side overlay stripes (exact crop_boy.png motif!)
  ctx.strokeStyle = '#d8e247';
  ctx.lineWidth = 18;
  ctx.beginPath();
  ctx.moveTo(40, 185);
  ctx.bezierCurveTo(150, 120, 240, 200, 360, 118);
  ctx.bezierCurveTo(415, 86, 460, 130, 495, 165);
  ctx.stroke();

  ctx.strokeStyle = '#2e3844';
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.moveTo(60, 198);
  ctx.bezierCurveTo(165, 145, 255, 212, 375, 135);
  ctx.stroke();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Glossy shopping-mall porcelain tile floor textures (color + alpha/roughness + bump)
 * sized for a 10m x 10m expansive mall corridor with 80x80cm cream tiles and two
 * signature warm beige/sand runner stripes matching the reference photo.
 */
export function createMallFloorTextures() {
  const size = 2048;
  const { canvas: cCol, ctx: ctxC } = makeCanvas(size, size);
  const { canvas: cRough, ctx: ctxR } = makeCanvas(size, size);
  const { canvas: cBump, ctx: ctxB } = makeCanvas(size, size);

  const grid = 20; // 20 x 20 tiles over 16m x 16m => 0.80m per tile
  const cell = size / grid;

  ctxR.fillStyle = '#1b1b1b'; // glossy polished porcelain tiles
  ctxR.fillRect(0, 0, size, size);
  ctxB.fillStyle = '#e0e0e0';
  ctxB.fillRect(0, 0, size, size);

  for (let ty = 0; ty < grid; ty++) {
    for (let tx = 0; tx < grid; tx++) {
      // Warm beige corridor stripes running cleanly behind the cat car (matching photo!)
      const isBeigeStripe = ty === 8 || ty === 5 || ty === 13;
      const toneShift = ((tx * 11 + ty * 17) % 7) - 3;

      let r = isBeigeStripe ? 210 : 237;
      let g = isBeigeStripe ? 192 : 229;
      let b = isBeigeStripe ? 162 : 213;

      r = Math.min(255, Math.max(0, r + toneShift));
      g = Math.min(255, Math.max(0, g + toneShift));
      b = Math.min(255, Math.max(0, b + toneShift));

      const x0 = tx * cell;
      const y0 = ty * cell;
      ctxC.fillStyle = `rgb(${r},${g},${b})`;
      ctxC.fillRect(x0, y0, cell, cell);

      // Subtle polished porcelain marble veining
      const mGrad = ctxC.createLinearGradient(x0, y0, x0 + cell, y0 + cell);
      mGrad.addColorStop(0.0, 'rgba(255,255,255,0.06)');
      mGrad.addColorStop(0.5, 'rgba(170,158,140,0.04)');
      mGrad.addColorStop(1.0, 'rgba(255,255,255,0.05)');
      ctxC.fillStyle = mGrad;
      ctxC.fillRect(x0, y0, cell, cell);
    }
  }

  // Crisp narrow gray tile grout lines
  ctxC.strokeStyle = 'rgba(148, 142, 132, 0.48)';
  ctxC.lineWidth = 4;
  ctxR.strokeStyle = '#d4d4d4';
  ctxR.lineWidth = 6;
  ctxB.strokeStyle = '#303030';
  ctxB.lineWidth = 6;

  for (let i = 0; i <= grid; i++) {
    const pos = i * cell;
    for (const ctx of [ctxC, ctxR, ctxB]) {
      ctx.beginPath();
      ctx.moveTo(pos, 0);
      ctx.lineTo(pos, size);
      ctx.moveTo(0, pos);
      ctx.lineTo(size, pos);
      ctx.stroke();
    }
  }

  return {
    map: finalizeTexture(cCol, { srgb: true, anisotropy: 16 }),
    roughnessMap: finalizeTexture(cRough, { srgb: false, anisotropy: 16 }),
    bumpMap: finalizeTexture(cBump, { srgb: false, anisotropy: 16 }),
  };
}

/**
 * Soft grounded ambient-occlusion shadow directly beneath the rubber bumper.
 */
export function createContactShadowTexture() {
  const { canvas, ctx } = makeCanvas(512, 512);
  ctx.clearRect(0, 0, 512, 512);

  const grad = ctx.createRadialGradient(256, 256, 75, 256, 256, 244);
  grad.addColorStop(0.0, 'rgba(12, 15, 20, 0.62)');
  grad.addColorStop(0.52, 'rgba(12, 15, 20, 0.36)');
  grad.addColorStop(0.82, 'rgba(12, 15, 20, 0.09)');
  grad.addColorStop(1.0, 'rgba(12, 15, 20, 0.0)');

  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 512);

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Soft glowing "COACH" overhead boutique fascia sign texture (produces the exact
 * inverted "CO∀CH" floor reflection visible in front of the cat in the photo!).
 */
export function createCoachSignTexture() {
  const { canvas, ctx } = makeCanvas(1024, 256);
  ctx.clearRect(0, 0, 1024, 256);

  ctx.fillStyle = '#ffffff';
  ctx.font = '600 156px Georgia, "Times New Roman", serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('C O A C H', 512, 134);

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * White promotional kiosk front panel graphic (red header + red-line T-shirt illustration,
 * matching the kiosk behind the boy in crop_mall_bg.png).
 */
export function createKioskFrontTexture() {
  const { canvas, ctx } = makeCanvas(512, 320);

  ctx.fillStyle = '#f4f2ee';
  ctx.fillRect(0, 0, 512, 320);

  // Soft depth-of-field bokeh blur mimicking distant mall background in smartphone photo
  ctx.save();
  ctx.filter = 'blur(4px)';

  // Red top promo accent strip
  ctx.fillStyle = '#cf3e4c';
  ctx.fillRect(0, 0, 512, 28);

  // Stylized red-outline shirt / heart display graphic
  ctx.strokeStyle = 'rgba(205, 86, 96, 0.65)';
  ctx.lineWidth = 9;
  ctx.beginPath();
  ctx.roundRect(54, 90, 118, 150, 12);
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(250, 74);
  ctx.lineTo(310, 62);
  ctx.lineTo(356, 74);
  ctx.lineTo(418, 132);
  ctx.lineTo(382, 170);
  ctx.lineTo(366, 154);
  ctx.lineTo(366, 268);
  ctx.lineTo(240, 268);
  ctx.lineTo(240, 154);
  ctx.lineTo(222, 170);
  ctx.lineTo(188, 132);
  ctx.closePath();
  ctx.stroke();

  ctx.fillStyle = 'rgba(235, 198, 72, 0.58)';
  ctx.beginPath();
  ctx.arc(318, 178, 28, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Mall directory/promo standing board texture (soft bokeh blur for natural depth).
 */
export function createPromoBoardTexture() {
  const { canvas, ctx } = makeCanvas(256, 384);

  ctx.fillStyle = '#f2f0ec';
  ctx.fillRect(0, 0, 256, 384);

  ctx.save();
  ctx.filter = 'blur(3.5px)';
  ctx.fillStyle = '#cc5862';
  ctx.fillRect(16, 16, 224, 54);

  for (let i = 0; i < 6; i++) {
    const y = 94 + i * 42;
    ctx.fillStyle = i % 2 === 0 ? 'rgba(204, 118, 122, 0.36)' : 'rgba(175, 178, 182, 0.34)';
    ctx.fillRect(24, y, 208, 26);
  }
  ctx.restore();

  return finalizeTexture(canvas, { srgb: true });
}

/**
 * Soft cotton-sweatpants fabric crease bump texture for the boy's joggers.
 */
export function createCottonBumpTexture() {
  const { canvas, ctx } = makeCanvas(256, 256);
  ctx.fillStyle = '#808080';
  ctx.fillRect(0, 0, 256, 256);

  for (let i = 0; i < 18; i++) {
    const y = (i / 18) * 256;
    const g = ctx.createLinearGradient(0, y - 10, 0, y + 10);
    g.addColorStop(0, 'rgba(128,128,128,0)');
    g.addColorStop(0.5, i % 2 === 0 ? 'rgba(175,175,175,0.45)' : 'rgba(85,85,85,0.45)');
    g.addColorStop(1, 'rgba(128,128,128,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, y - 10, 256, 20);
  }

  return finalizeTexture(canvas, { srgb: false, repeat: [2, 3] });
}
