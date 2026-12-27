/* Home page arrival: the three brand arches as solid objects, with real websites gliding out through them.
   One unit is one pixel at z = 0. Everything is worked out from one clock, so it can be stopped, resized and tested.
   Build: npx esbuild src3d/arrive.js --bundle --minify --format=iife --outfile=assets/arrive.js */
import { WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, Shape, ExtrudeGeometry, ShapeGeometry, MeshPhysicalMaterial, MeshStandardMaterial, MeshBasicMaterial, DirectionalLight, HemisphereLight, PMREMGenerator, TextureLoader, SRGBColorSpace, PCFSoftShadowMap, Path } from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const root = document.documentElement, hero = document.querySelector(".hero2"), canvas = document.getElementById("arrive");
const END = 2.9, FAR = 1300;
const clamp = x => Math.min(1, Math.max(0, x)), out = x => 1 - Math.pow(1 - clamp(x), 4), mix = (a, b, x) => a + (b - a) * x;
const giveUp = () => root.classList.remove("arrive");

function start() {
  const gl = new WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "low-power" });
  gl.shadowMap.enabled = true; gl.shadowMap.type = PCFSoftShadowMap;
  const scene = new Scene(), cam = new PerspectiveCamera(50, 1, 50, 6000), world = new Group(); scene.add(world);
  const env = new PMREMGenerator(gl); scene.environment = env.fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .5;
  scene.add(new HemisphereLight(0xffffff, 0xefe4ff, 1.25));
  const sun = new DirectionalLight(0xffffff, 1.05); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 5; sun.shadow.bias = -.0006; scene.add(sun, sun.target);
  const plastic = (c, e) => new MeshPhysicalMaterial({ color: c, emissive: e, roughness: .4, clearcoat: .55, clearcoatRoughness: .35 });
  const mats = [plastic(0xc7abff, 0x3a2470), plastic(0x93dcf6, 0x124a63), plastic(0x7a14f0, 0x2a0066)], white = new MeshStandardMaterial({ color: 0xffffff, roughness: .5 });
  const paper = new MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .93, toneMapped: false });
  const loader = new TextureLoader(), pics = {};
  let W = 0, H = 0, t = 0, last = 0, raf = 0, arches = [], cards = [], sx = 0, sy = 0, px = 0, py = 0, gone = false, ready = false; const waits = [];

  const arch = (p, hw, top, r, bottom) => { p.moveTo(-hw, bottom); p.lineTo(-hw, bottom + 100); p.absarc(-hw + r, top - r, r, Math.PI, Math.PI / 2, true); p.absarc(hw - r, top - r, r, Math.PI / 2, 0, true); p.lineTo(hw, bottom); return p; };
  const round = (w, h, r) => { const s = new Shape(), x = w / 2, y = h / 2; s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0); s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2); s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI); s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5); return s; };

  function build() {
    world.traverse(o => o.geometry && o.geometry.dispose()); world.clear(); arches = []; cards = [];
    const phone = W < 1060, half = W / 2, low = -H - 500;
    // half width, top, corner, thickness, depth, z
    // where each arch should end up on screen: half width, top, corner, thickness, depth, z
    const set = (phone
      ? [[half - 3, 12, 74, 5, 26, 40], [half - 10, 21, 67, 4, 26, 0], [half - 16, 29, 61, 4, 26, -40]]
      : [[Math.min(702, half - 16), 14, 200, 20, 74, 60], [Math.min(650, half - 60), 50, 170, 19, 74, -60], [Math.min(598, half - 104), 84, 142, 18, 74, -180]])
      .map(([hw, top, r, w, d, z]) => { const k = (FAR - z - d) / FAR; return [hw * k, (H / 2 - top) * k - H / 2, r * k, w * k, d, z]; });
    set.forEach((a, i) => {
      const [hw, top, r, w, d, z] = a, s = arch(new Shape(), hw, top + H / 2, r, low), k = hw - w;
      // walk back along the inside to close the ring
      s.lineTo(k, low); s.absarc(hw - r, top + H / 2 - r, r - w, 0, Math.PI / 2, false); s.absarc(-hw + r, top + H / 2 - r, r - w, Math.PI / 2, Math.PI, false); s.lineTo(-k, low); s.lineTo(-hw, low);
      const b = phone ? 1.5 : 5, m = new Mesh(new ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: 4, curveSegments: 72 }), mats[i]);
      m.receiveShadow = !phone; m.userData = { z, i }; world.add(m); arches.push(m);
    });
    const [hw, top, r, w] = set[2], fill = new Mesh(new ShapeGeometry(arch(new Shape(), hw - w, top - w + H / 2, r - w, low), 40), paper); fill.position.z = set[2][5] - 2; world.add(fill);
    if (phone) return;
    const room = half - 414; if (room < 150) return;
    const cw = Math.min(280, room * .74), edge = half - cw * .62 - 10;
    // the top two sit just inside the front arch, so its curve only ever covers a corner
    const inside = (set[0][0] - set[0][3]) * FAR / (FAR - set[0][5]) - cw * .92 * .57;
    // name, side, distance from the middle, height, depth, turn, tilt (distances are what you see on screen)
    [["yoga", -1, inside - 14, 258, 0, .42, -.06], ["petgroomer", 1, inside - 4, 230, 0, -.42, .05], ["bakery", -1, Math.min(620, edge - 8), 520, 170, .4, .05], ["tutor", 1, Math.min(612, edge - 12), 492, 170, -.4, -.05]].forEach((c, i) => {
      const w = cw * .92, g = new Group(), h = w * .625, s = round(w, h, 13);
      const body = new Mesh(new ExtrudeGeometry(s, { depth: 9, bevelEnabled: true, bevelSize: 3, bevelThickness: 2, bevelSegments: 2, curveSegments: 12 }), white); body.castShadow = true; body.receiveShadow = true; body.position.z = -11.6;
      const f = new ShapeGeometry(s, 12), u = f.attributes.uv; for (let n = 0; n < u.count; n++) u.setXY(n, u.getX(n) / w + .5, u.getY(n) / h + .5);
      g.add(body, new Mesh(f, pics[c[0]] || (pics[c[0]] = new MeshBasicMaterial({ map: pic(c[0]), toneMapped: false }))));
      const v = (FAR - c[4]) / FAR; g.userData = { i, x: c[1] * c[2] * v, y: (H / 2 - c[3]) * v, z: c[4], ry: c[5], rz: c[6] }; world.add(g); cards.push(g);
    });
  }
  // each picture is unpacked and handed to the graphics card before anything moves, so nothing stalls halfway
  function pic(n) {
    let done; waits.push(new Promise(ok => { done = ok; }));
    const m = loader.load(new URL("portfolio/sites/" + n + ".webp", base).href, () => { const go = () => { gl.initTexture(m); done(); if (ready) wake(); }; m.image.decode ? m.image.decode().then(go, go) : go(); }, undefined, () => done()); m.colorSpace = SRGBColorSpace; m.anisotropy = 8; return m; }

  // lighter while things move, full detail once they settle
  let fine = null;
  function sharp(on) { const k = W < 700 ? Math.min(2, devicePixelRatio) : on ? 1.5 : 1; if (k !== fine) { fine = k; gl.setPixelRatio(k); } gl.shadowMap.autoUpdate = !on; gl.shadowMap.needsUpdate = true; }
  function draw() {
    arches.forEach(m => { const d = m.userData, x = out((t - (2 - d.i) * .13) / 1.5), back = 1 - x; m.position.z = d.z + back * 1080; m.rotation.set(back * .12, 0, back * (d.i % 2 ? -.5 : .5)); });
    cards.forEach(g => {
      const d = g.userData, a = (t - .55 - d.i * .16) / 1.75, x = out(a), side = out(a * 1.5); g.visible = a > 0;
      g.position.set(mix(d.x * .1, d.x, side), mix(-20, d.y, x), mix(-2600, d.z, x)); g.rotation.set(0, mix(d.ry * -2.2, d.ry, x), mix(d.rz * 9, d.rz, x));
    });
    cam.position.set(sx * 90, sy * -46, FAR); cam.lookAt(sx * 12, sy * -6, 0);
    gl.render(scene, cam);
  }
  function tick(now) {
    raf = 0; const real = (now - last) / 1000, dt = Math.min(.05, real); last = now; const was = t; t = Math.min(END, t + dt); if (was < END && t >= END) sharp(true);
    if (real > .07 && ++slow > 8) { t = END; sharp(true); sx = px = sy = py = 0; draw(); lazy = true; return; } // too slow to be smooth: show the finished view and stay still
    const k = 1 - Math.exp(-dt * 5); sx += (px - sx) * k; sy += (py - sy) * k; draw();
    if (!gone && (t < END || Math.abs(px - sx) + Math.abs(py - sy) > .002)) raf = requestAnimationFrame(tick);
  }
  function wake() { if (!ready) return; if (lazy) return draw(); if (!raf && !gone && !held) { last = performance.now(); raf = requestAnimationFrame(tick); } }
  let held = false, slow = 0, lazy = false;
  function size() {
    const w = hero.clientWidth, h = w < 700 ? Math.min(hero.clientHeight, 860) : 1120; if (w === W && h === H) return;
    W = w; H = h; canvas.style.height = H + "px"; sharp(t >= END); gl.setSize(W, H, false);
    cam.aspect = W / H; cam.fov = 2 * Math.atan(H / 2 / FAR) * 180 / Math.PI; cam.updateProjectionMatrix();
    sun.position.set(-520, H / 2 + 520, 1500); const s = sun.shadow.camera; s.left = -1100; s.right = 1100; s.top = 1100; s.bottom = -1100; s.near = 200; s.far = 4200; s.updateProjectionMatrix();
    build(); draw(); wake();
  }
  size(); addEventListener("resize", size);
  if (matchMedia("(hover:hover) and (pointer:fine)").matches) hero.addEventListener("pointermove", e => { px = e.clientX / innerWidth * 2 - 1; py = clamp(e.clientY / innerHeight) * 2 - 1; if (!lazy) wake(); });
  new IntersectionObserver(e => { gone = !e[0].isIntersecting; wake(); }).observe(canvas);
  canvas.addEventListener("webglcontextlost", () => { gone = true; canvas.remove(); giveUp(); });
  const begin = () => {
    if (ready) return;
    // draw everything once, out of sight, so the first real frame of each website is as quick as the rest
    cards.forEach(g => { g.visible = true; g.position.set(0, 0, 0); g.traverse(o => { o.frustumCulled = false; }); }); gl.render(scene, cam); draw();
    canvas.classList.add("on"); ready = true; wake();
  };
  Promise.all(waits).then(begin); setTimeout(begin, 1500);
  window.ngsArrive = { seek(x, a = 0, b = 0) { held = true; cancelAnimationFrame(raf); raf = 0; t = x; sx = px = a; sy = py = b; draw(); }, info: gl.info };
}
const base = new URL(document.currentScript.src);
if (root.classList.contains("arrive") && hero && canvas) try { start(); } catch (e) { canvas.remove(); giveUp(); } else giveUp();
