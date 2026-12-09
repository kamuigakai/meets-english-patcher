// Shared page logic (same on every site): the pet on the screen, the report link, file names in the slots.
// ---- the pet: the mascot's pixel sprite (a heart pops up when patched); PIX.egg is the old placeholder ----
const PIX = {
  egg:   ["......####......", ".....#....#.....", "....#......#....", "....#...p..#....", "...#...ppp..#...",
          "...#....p...#...", "..#..........#..", "..#.p.....pp.#..", "..#ppp...pppp#..", "..#.p.....pp.#..",
          "..#..........#..", "...#...pp...#...", "...#..pppp..#...", "....##....##....", "......####......", "................"],
  // a plain heart ("_" = see-through gap between the two bumps)
  heart: ["................", "................", "..####____####..", ".#hhhh#__#hhhh#.", "#hhhhhh##hhhhhh#",
          "#hppphhhhhhhhhh#", "#hpphhhhhhhhhhh#", "#hhhhhhhhhhhhhh#", ".#hhhhhhhhhhhh#.", "..#hhhhhhhhhh#..",
          "...#hhhhhhhh#...", "....#hhhhhh#....", ".....#hhhh#.....", "......#hh#......", ".......##.......", "................"],
};
const COL = { "#": "#000062", p: "#ff96c8", h: "#f03c96" };
// The mascot's pixel sprite (mascot-pixel.png, 67 x 66, the user's own pixel art) stands on the screen; when a patch is done a
// little pixel heart pops up beside her. Drawn 1 sprite px = 1 CSS px (phones) or 2 (wide screens): crisp, never blurred.
const SPRITE_W = 67, SPRITE_H = 66;
function draw(name) {
  const pet = document.getElementById("pet"), heart = name === "heart";
  if (!pet) return;                                   // pages without the patcher screen
  pet.setAttribute("viewBox", `0 0 ${SPRITE_W} ${SPRITE_H}`);
  let s = `<image href="mascot-pixel.png" width="${SPRITE_W}" height="${SPRITE_H}"/>`;
  if (heart) PIX.heart.forEach((row, y) => [...row].forEach((c, x) => {
    const fill = COL[c] || null;
    if (fill) s += `<rect x="${SPRITE_W - 17 + x}" y="${y - 1}" width="1" height="1" fill="${fill}"/>`;
  }));
  pet.innerHTML = s;
}
draw("egg");
window.setPetState = s => { document.body.dataset.state = s; draw(s === "done" ? "heart" : "egg"); };

const rnd = (a, b) => a + Math.random() * (b - a);

// ---- bug reports: GitHub issue form, prefilled with what we know ----
// Each site sets <meta name="repo" content="https://github.com/<user>/<repo>"> (empty = not published yet).
const REPO = document.querySelector('meta[name="repo"]')?.content || "";
const PATCHER_VERSION = document.querySelector('meta[name="patcher-version"]')?.content || "";
const report = { version: "", english: "" };
function reportLink() {
  const a = document.getElementById("report");
  if (!a) return;
  if (!REPO) { a.removeAttribute("href"); a.title = "The report form opens here once the site is published"; return; }
  const q = new URLSearchParams({ template: "glitch.yml" });
  if (report.version) q.set("version", report.version);
  if (report.english) q.set("english", report.english);
  if (PATCHER_VERSION) q.set("patch", PATCHER_VERSION);
  a.href = REPO + "/issues/new?" + q;
}
window.setReportInfo = (jp, en) => { report.version = jp; report.english = en; reportLink(); };
reportLink();

// ---- show the chosen file names in the slots ----
for (const inp of document.querySelectorAll(".slot input[type=file]")) {
  const id = inp.id;
  inp.addEventListener("change", e => {
    const f = e.target.files[0];
    document.getElementById(id + "-name").textContent = f ? f.name : "tap to choose…";
    document.getElementById("slot-" + id).classList.toggle("ok", !!f);
  });
}
