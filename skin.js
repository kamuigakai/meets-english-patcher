// Meets skin: night glitter background, marker doodles, banner stickers, pink glitter checker in the Patch box.
// To use your own drawings: replace the files in decals/ (same names), or edit the lists below.
const DECAL_DIR = "decals/";
// stickers on the banner: [file, left %, top px, size px, rotation]
const BANNER_DECALS = [
  ["rainbow.svg", 77, 10, 118, -8], ["cloud.svg", 87, 70, 80, 4], ["star-yellow.svg", 73, 92, 46, -14],
  ["star-black.svg", 94, 8, 42, 18], ["sparkle.svg", 74, 18, 26, 0], ["star-pink.svg", 95, 104, 34, 12],
];
// background doodles beside the page (wide screens only): marker outline + off-register colour fill.
// To use drawn art instead: put file names here (e.g. "decals/my-heart.png") and they replace the doodles.
const BG_FILES = [];
const DOODLE_FILLS = ["#ff8fcf", "#ffe45c", "#7fd6ff", "#b9a4f0", "#7ff0c4", "#ff9e7a"];

// marker doodle: scratchy outline in two passes, colour fill nudged off the line (like a misprinted sticker)
document.body.insertAdjacentHTML("afterbegin", `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
  <filter id="scratch1" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.08 0.9" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5" xChannelSelector="R" yChannelSelector="G"/></filter>
  <filter id="scratch2" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.9 0.1" numOctaves="2" seed="11" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="4" xChannelSelector="G" yChannelSelector="R"/></filter>
  <filter id="marker" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="1.6" numOctaves="1" seed="2" result="grain"/><feColorMatrix in="grain" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -0.9 1.5" result="holes"/><feComposite in="SourceGraphic" in2="holes" operator="in"/></filter>
</defs></svg>`);
const HEART = "M50 84 C22 64 9 48 13 32 C17 17 37 13 50 29 C63 13 83 17 87 32 C91 48 78 64 50 84 Z";
const STAR = (() => { let d = ""; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 17 : 40;
  d += (i ? "L" : "M") + (50 + r * Math.cos(a)).toFixed(1) + " " + (52 + r * Math.sin(a)).toFixed(1); } return d + "Z"; })();
function doodle(shape, size, fill, i) {
  const d = shape === "heart" ? HEART : STAR, ox = (8 + i % 5) * (i % 2 ? -1 : 1), oy = 6 + (i * 3) % 5;
  return `<svg width="${size}" height="${size}" viewBox="-10 -10 120 120">
    <path d="${d}" fill="${fill}" transform="translate(${ox} ${oy})" filter="url(#marker)"/>
    <path d="${d}" fill="none" stroke="var(--marker)" stroke-width="5.5" stroke-linejoin="round" filter="url(#scratch1)"/>
    <path d="${d}" fill="none" stroke="var(--marker)" stroke-width="2.4" stroke-linejoin="round" filter="url(#scratch2)" opacity=".8" transform="translate(1.5 -1)"/></svg>`;
}

(function decals() {
  const banner = document.querySelector(".banner");
  BANNER_DECALS.forEach(([f, x, y, s, r], i) => {
    const im = new Image(); im.src = DECAL_DIR + f; im.alt = ""; im.className = i === 0 ? "decal keep" : "decal";
    Object.assign(im.style, { left: x + "%", top: y + "px", width: s + "px", animationDelay: (i * 70) + "ms" });
    im.style.setProperty("--r", r + "deg");
    banner.appendChild(im);
  });
  const box = document.getElementById("decals");
  function place() {
    box.innerHTML = "";
    const page = document.querySelector(".page").getBoundingClientRect(), w = innerWidth, gutter = (w - page.width) / 2;
    if (gutter < 110) return;                      // no room beside the page
    const rows = Math.max(3, Math.floor(innerHeight / 170));
    for (let i = 0; i < rows * 2; i++) {
      const left = i % 2 === 0, s = 78 + (i * 37) % 40;
      const x = left ? (gutter - s) * (.2 + ((i * 53) % 60) / 100) : w - gutter + (gutter - s) * (.2 + ((i * 29) % 60) / 100);
      const el = document.createElement("div"); el.className = "decal doodle";
      el.innerHTML = BG_FILES.length ? `<img src="${BG_FILES[i % BG_FILES.length]}" alt="" style="width:100%">` : doodle(i % 3 === 1 ? "star" : "heart", s, DOODLE_FILLS[i % DOODLE_FILLS.length], i);
      Object.assign(el.style, { left: x + "px", top: (Math.floor(i / 2) + .55) * (innerHeight / rows) - s / 2 + "px", width: s + "px",
                                animationDuration: 3 + (i * 7) % 4 + "s", animationDelay: -((i * 13) % 6) + "s" });
      el.style.setProperty("--r0", ((i * 47) % 30) - 20 + "deg"); el.style.setProperty("--r1", ((i * 47) % 30) - 8 + "deg");
      box.appendChild(el);
    }
  }
  place(); addEventListener("resize", place);
})();

// night glitter: fine multicolour flecks on violet, a few glints that twinkle
(function glitter() {
  const cv = document.getElementById("bg"), ctx = cv.getContext("2d"), motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  const rnd = (a, b) => a + Math.random() * (b - a);
  const FLECK = ["#B9A4F0", "#D6C8FF", "#FF8FCF", "#FFD3E8", "#FFE45C", "#9FD8FF", "#ffffff", "#8E72E0"];
  let tile, glints = [], dpr = 1;
  function makeTile() {
    const S = 360, c = document.createElement("canvas"); c.width = c.height = Math.round(S * dpr);
    const g = c.getContext("2d"); g.scale(dpr, dpr);
    g.fillStyle = "#2c1d60"; g.fillRect(0, 0, S, S);
    for (let n = 0; n < 2600; n++) {
      g.globalAlpha = rnd(.25, .9); g.fillStyle = FLECK[(Math.random() * FLECK.length) | 0];
      g.beginPath(); g.ellipse(rnd(0, S), rnd(0, S), rnd(.6, 1.8), rnd(.4, 1), rnd(0, 3.2), 0, 6.3); g.fill();
    }
    return c;
  }
  function build() {
    const d = Math.min(2, devicePixelRatio || 1), w = innerWidth, h = innerHeight;
    if (!tile || d !== dpr) { dpr = d; tile = makeTile(); }
    cv.width = w * dpr; cv.height = h * dpr;
    glints = Array.from({ length: Math.ceil(w * h / 30000) }, () => ({ x: rnd(0, w), y: rnd(0, h), s: rnd(6, 15), p: rnd(0, 6.3), v: rnd(.4, 1) }));
    draw(0);
  }
  function draw(t) {
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1;
    ctx.fillStyle = ctx.createPattern(tile, "repeat"); ctx.fillRect(0, 0, cv.width, cv.height);
    const shade = ctx.createRadialGradient(cv.width / 2, 0, 0, cv.width / 2, 0, cv.height * 1.2);   // lighter at the top, like the shell
    shade.addColorStop(0, "rgba(120,90,220,.35)"); shade.addColorStop(1, "rgba(20,10,50,.45)");
    ctx.fillStyle = shade; ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (const q of glints) {
      const a = motion ? Math.max(0, Math.sin(t / 1000 * q.v + q.p)) ** 6 : .6;
      if (a < .02) continue;
      ctx.globalAlpha = a; ctx.fillStyle = "#fff"; ctx.beginPath();
      for (let i = 0; i < 8; i++) { const k = i % 2 ? q.s * .14 : q.s, b = i * Math.PI / 4; ctx.lineTo(q.x + k * Math.cos(b), q.y + k * Math.sin(b)); }
      ctx.closePath(); ctx.fill();
    }
  }
  function frame(t) { draw(t); setTimeout(() => requestAnimationFrame(frame), 80); }
  build(); addEventListener("resize", build); if (motion) requestAnimationFrame(frame);
})();

// Patch box: the old pink glitter checkerboard (every second square full of flecks; a few flecks catch the light in turn)
(function heroChecker() {
  const body = document.querySelector(".hero > .body"), cv = document.createElement("canvas"), ctx = cv.getContext("2d");
  if (!body) return;                                  // pages without the Patch box
  const motion = !matchMedia("(prefers-reduced-motion: reduce)").matches, rnd = (a, b) => a + Math.random() * (b - a);
  const S = 24, N = 12, T = 6, FLECK = ["#f9a3cd", "#f7b0d5", "#fbc0dd", "#fccfe5", "#fddcec", "#fff3f9", "#f09cc8", "#f8bfe2", "#fba9cb"];
  cv.className = "checker"; cv.setAttribute("aria-hidden", "true"); body.prepend(cv);
  let tiles, dpr = 1;
  function makeTiles() {
    const size = Math.round(S * N * dpr), all = Array.from({ length: T }, () => document.createElement("canvas"));
    all.forEach(c => { c.width = c.height = size; });
    const gs = all.map(c => { const g = c.getContext("2d"); g.scale(dpr, dpr); return g; });
    const fleck = (g, f) => { g.globalAlpha = f.a; g.fillStyle = f.c; g.beginPath(); g.ellipse(f.x, f.y, f.rx, f.ry, f.r, 0, 6.3); g.fill(); };
    const square = (g, x, y, f) => { g.save(); g.beginPath(); g.rect(x * S, y * S, S, S); g.clip(); f(); g.restore(); };
    const lit = all.map(() => []);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const on = (x + y) % 2 === 0, g = gs[0];
      square(g, x, y, () => {
        g.globalAlpha = 1; g.fillStyle = on ? "#f8bddb" : "#fff2f8"; g.fillRect(x * S, y * S, S, S);
        for (let n = on ? 120 : 4; n > 0; n--) {
          const f = { x: x * S + rnd(0, S), y: y * S + rnd(0, S), rx: rnd(1.1, 2), ry: rnd(.6, 1), r: rnd(0, 3.15),
            a: on ? rnd(.7, 1) : .5, c: on ? FLECK[(Math.random() * FLECK.length) | 0] : "#fff" };
          fleck(g, f);
          if (on && Math.random() < .16) lit[(Math.random() * T) | 0].push([x, y, f]);
        }
      });
    }
    for (let k = 1; k < T; k++) { gs[k].globalAlpha = 1; gs[k].drawImage(all[0], 0, 0, S * N, S * N); }
    lit.forEach((list, k) => list.forEach(([x, y, f]) => {
      for (const [d, a] of [[0, .95], [1, .45], [T - 1, .45]]) square(gs[(k + d) % T], x, y, () => fleck(gs[(k + d) % T], { ...f, c: "#fff", a }));
    }));
    return all;
  }
  function build() {
    const d = Math.min(2, devicePixelRatio || 1);
    if (!tiles || d !== dpr) { dpr = d; tiles = makeTiles(); }
    cv.width = body.offsetWidth * dpr; cv.height = body.offsetHeight * dpr; draw(0);
  }
  function draw(t) {
    ctx.fillStyle = ctx.createPattern(tiles[motion ? Math.floor(t / 260) % T : 0], "repeat"); ctx.fillRect(0, 0, cv.width, cv.height);
  }
  function frame(t) { draw(t); setTimeout(() => requestAnimationFrame(frame), 130); }
  build(); new ResizeObserver(build).observe(body); if (motion) requestAnimationFrame(frame);
})();
