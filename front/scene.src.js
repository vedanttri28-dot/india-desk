// The ribbons in three dimensions. One draw call: every ribbon is an instance of the same strip, bent on the graphics card.
// Built into static/scene.js:  npx esbuild front/scene.src.js --bundle --minify --format=esm --outfile=static/scene.js   (needs: npm i three@0.180)
import {WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, InstancedBufferGeometry, InstancedBufferAttribute, PlaneGeometry, MeshStandardMaterial, MeshBasicMaterial, PMREMGenerator, Color, DoubleSide, ACESFilmicToneMapping, Vector3, DirectionalLight, Fog} from "three";

const FOV = 30, MAX = 160, PLAY = 12000;                            // after this long without a hand on it, the picture rests and costs nothing

function studio(renderer) {                                        // what the ribbons reflect: a bright room with soft strip lights
  const s = new Scene(), g = new PlaneGeometry(1, 1), lamp = (x, y, z, w, h, c, k) => { const m = new Mesh(g, new MeshBasicMaterial({color: new Color(c).multiplyScalar(k), side: DoubleSide})); m.position.set(x, y, z); m.scale.set(w, h, 1); m.lookAt(0, 0, 0); s.add(m); };
  s.background = new Color("#cfd3da");
  lamp(0, 9, 4, 16, 2.2, "#ffffff", 4); lamp(-10, 1, 5, 1.6, 12, "#ffffff", 6); lamp(10, 3, 3, 2.4, 9, "#dfe9ff", 5); lamp(2, -8, 6, 14, 1.2, "#ffffff", 2); lamp(0, 2, 12, 5, 1, "#ffffff", 5);
  const p = new PMREMGenerator(renderer), t = p.fromScene(s, .02).texture; p.dispose(); return t;
}

export async function make(canvas, giveup) {
  const renderer = new WebGLRenderer({canvas, antialias: true, alpha: true, powerPreference: "high-performance", failIfMajorPerformanceCaveat: true});
  renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = 1;
  const scene = new Scene(), cam = new PerspectiveCamera(FOV, 1, 10, 9000), group = new Group(); scene.add(group); scene.environment = studio(renderer);
  const sun = new DirectionalLight("#ffffff", 1.6); sun.position.set(-.4, 1, .8); scene.add(sun);
  const geo = new InstancedBufferGeometry(), strip = new PlaneGeometry(1, 1, 96, 4); geo.index = strip.index; geo.attributes.position = strip.attributes.position; geo.attributes.normal = strip.attributes.normal; geo.attributes.uv = strip.attributes.uv;
  const A = {}; for (const [k, n] of [["iFrom", 4], ["iTo", 4], ["iKind", 4], ["iLit", 1]]) { A[k] = new InstancedBufferAttribute(new Float32Array(MAX * n), n); geo.setAttribute(k, A[k]); }
  const U = {uX: {value: [0, 1]}, uD: {value: 1000}, uMix: {value: 1}, uTime: {value: 0}, uGrow: {value: 0}};
  const mat = new MeshStandardMaterial({metalness: .25, roughness: .42, side: DoubleSide});
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = `attribute vec4 iFrom; attribute vec4 iTo; attribute vec4 iKind; attribute float iLit;
      uniform vec2 uX; uniform float uD; uniform float uMix; uniform float uTime; varying float vT; varying float vS; varying vec4 vKind; varying float vLit;
      vec3 mid(float t, vec4 q) { float m = t * t * (3. - 2. * t), b = sin(3.14159 * t);
        float z = b * q.w + b * sin(uTime * .37 + iKind.y * 9. + t * 7.) * 14.;
        return vec3(mix(uX.x, uX.y, t), (mix(q.x, q.y, m) + b * sin(uTime * .5 + iKind.y * 6.3 + t * 5.) * 4.) * (1. - z / uD), z); }\n` + s.vertexShader   // nearer is larger, but not higher: a ribbon stays off the words
      .replace("#include <beginnormal_vertex>", `float t = uv.x, side = uv.y * 2. - 1.; vec4 q = mix(iFrom, iTo, uMix);
        float turn = sin(3.14159 * t) * iKind.z + sin(6.28318 * t) * .25; vec3 along = normalize(mid(min(t + .01, 1.), q) - mid(max(t - .01, 0.), q)), across = normalize(vec3(0., cos(turn), sin(turn)));
        vec3 objectNormal = normalize(normalize(cross(along, across)) + across * side * .42);`)
      .replace("#include <begin_vertex>", `vec3 transformed = mid(t, q) + across * side * q.z * .5; vT = t; vS = side; vKind = iKind; vLit = iLit;`);
    s.fragmentShader = `uniform float uTime; uniform float uGrow; varying float vT; varying float vS; varying vec4 vKind; varying float vLit;\n` + s.fragmentShader
      .replace("#include <color_fragment>", `float way = vKind.x > 0. ? 1. - vT : vT; if (way > uGrow) discard;       // a purchase grows from the house, a sale from the stock
        diffuseColor.rgb = vKind.x > 0. ? vec3(.045, .30, .15) : vec3(.52, .075, .06); diffuseColor.rgb = mix(vec3(.80, .78, .72), diffuseColor.rgb, vLit);`)
      .replace("#include <roughnessmap_fragment>", `float roughnessFactor = roughness + .018 * sin(vS * 23. + vKind.y * 40.) + .012 * sin(vS * 61. + vKind.y * 9.);`)                                              // brushed along its length
      .replace("#include <emissivemap_fragment>", `float run = fract(way * 1.1 - uTime * (.07 + .04 * vKind.y) + vKind.y * 7.), glint = smoothstep(.72, .93, run) * (1. - smoothstep(.93, 1., run)); glint *= glint * (1. - vS * vS * .7);
        totalEmissiveRadiance += (vKind.x > 0. ? vec3(.30, .72, .50) : vec3(.92, .42, .38)) * glint * .16 * vLit;`);
  };
  const mesh = new Mesh(geo, mat); mesh.frustumCulled = false; group.add(mesh);

  let W = 1, H = 1, raf = 0, t0 = 0, born = 0, onframe = () => {}, lean = [0, 0], now_ = [0, 0], rate = 1.75, slow = 16, last = 0, late = 0, stirred = 0, moving = true, awake = true, lit = [], gone = false, seen = false;
  const v = new Vector3(), ease = t => 1 - (1 - t) ** 4;
  function size(w, h) {
    W = w; H = h; renderer.setPixelRatio(Math.min(devicePixelRatio || 1, rate)); renderer.setSize(W, H, false);
    const d = H / 2 / Math.tan(FOV * Math.PI / 360); U.uD.value = d; cam.aspect = W / H; cam.position.set(0, 0, d); cam.near = d * .1; cam.far = d * 3; cam.updateProjectionMatrix(); scene.fog = new Fog("#f6f3ec", d * .96, d * 1.32);
  }
  function frame(t) {
    raf = 0; if (gone) return;
    const gap = t - last, dt = Math.min(100, gap); last = t;
    if (gap > 250 && gap < 20000 && seen && ++late > 3) { gone = true; return giveup?.(); }                  // a machine without a real graphics card: each frame would hold up the whole browser, so the flat picture takes over
    seen = true;
    if (moving && t - born > 2500 && dt < 100) { slow = slow * .96 + dt * .04; if (slow > 38 && rate > 1) { rate = 1; slow = 16; size(W, H); } else if (slow > 55) moving = false; }   // a weak card: fewer dots first, then a still picture
    if (moving) U.uTime.value = t / 1000;
    U.uMix.value = ease(Math.min(1, (t - t0) / 1100)); U.uGrow.value = moving ? ease(Math.min(1, (t - born) / 2200)) * 1.01 : 1.01;
    let busy = moving && t - stirred < PLAY || U.uMix.value < 1 || U.uGrow.value < 1;
    for (const i of [0, 1]) { const step = (lean[i] - now_[i]) * Math.min(1, dt * .005); now_[i] += step; busy ||= Math.abs(step) > 1e-4; }
    const L = A.iLit.array; for (let i = 0; i < geo.instanceCount; i++) { const step = ((lit[i] ?? 1) - L[i]) * Math.min(1, dt * .012); L[i] += step; busy ||= Math.abs(step) > .003; } A.iLit.needsUpdate = true;
    group.rotation.set(now_[1], now_[0], 0); group.updateMatrixWorld(); renderer.render(scene, cam); onframe();
    if (busy) wake(); else seen = false;
  }
  geo.instanceCount = 1; await renderer.compileAsync(scene, cam);      // the card builds its programs beside the page, not in front of it
  function wake() { if (!raf && awake && !gone) raf = requestAnimationFrame(frame); }
  return {
    size, wake,
    set(links, x0, x1, still) {                                    // links: {a, b, w, v, from: {a, b, w}, r}; y counts down from the top of the canvas
      if (still) moving = false;
      U.uX.value = [x0 - W / 2, x1 - W / 2]; const n = geo.instanceCount = Math.min(MAX, links.length), big = Math.max(...links.map(l => l.w), 1), deep = Math.min(W, 1500) * .25;
      for (let i = 0; i < n; i++) {
        const l = links[i], o = l.from, z = l.z = (l.w / big > .3 ? .35 + l.r * .65 : l.r * 1.7 - 1.05) * deep;
        A.iTo.setXYZW(i, H / 2 - l.a, H / 2 - l.b, l.w, z); o ? A.iFrom.setXYZW(i, H / 2 - o.a, H / 2 - o.b, o.w, o.z ?? z) : A.iFrom.setXYZW(i, H / 2 - l.a, H / 2 - l.b, 0, z * .2);
        A.iKind.setXYZW(i, Math.sign(l.v), l.r, (l.r > .5 ? 1 : -1) * (.75 + l.r * .7), 0); A.iLit.array[i] = 1;
      }
      for (const k in A) A[k].needsUpdate = true;
      lit = []; t0 = stirred = performance.now(); born ||= t0; wake();
    },
    light(L) { lit = L; wake(); },
    lean(x, y) { lean = [x, y]; stirred = performance.now(); wake(); },
    at(x, y) { v.set(x - W / 2, H / 2 - y, 0).applyMatrix4(group.matrixWorld).project(cam); return [(v.x + 1) * W / 2, (1 - v.y) * H / 2]; },
    each(f) { onframe = f; },
    awake(on) { awake = on; seen = false; wake(); },
    stop() { gone = true; cancelAnimationFrame(raf); scene.environment.dispose(); geo.dispose(); mat.dispose(); renderer.dispose(); },
  };
}
