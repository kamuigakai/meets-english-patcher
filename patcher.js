// Runs the Python patcher (py/tg18_patch.py) inside the browser with Pyodide.
// The ROMs are read from the file pickers into Pyodide's in-memory file system;
// nothing is sent anywhere.
const log = document.getElementById("log");
const out = document.getElementById("out");
const go = document.getElementById("go");
const ulog = document.getElementById("ulog");
const uout = document.getElementById("uout");
const ugo = document.getElementById("ugo");
const clog = document.getElementById("clog");
const cout = document.getElementById("cout");
const cgo = document.getElementById("cgo");
let py = null;

function say(t) { log.textContent = t; }
function pet(st) { if (window.setPetState) window.setPetState(st); }

async function boot() {
  py = await loadPyodide();
  await py.loadPackage("pillow");
  const files = await (await fetch("manifest.json")).json();
  for (const f of files) {
    const data = new Uint8Array(await (await fetch(f)).arrayBuffer());
    const dir = "/patcher/" + f.split("/").slice(0, -1).join("/");
    py.FS.mkdirTree(dir);
    py.FS.writeFile("/patcher/" + f, data);
  }
  py.FS.mkdirTree("/work");
  py.runPython("import sys; sys.path.insert(0, '/patcher/py'); import web_main");
  go.disabled = false;
  go.textContent = "Patch";
  ugo.disabled = false;
  ugo.textContent = "Update, keep my pet";
  cgo.disabled = false;
  cgo.textContent = "Check my save";
  say("Ready! Pick your Japanese ROM, then press Patch.");
  pet("ready");
}

async function readFile(input) {
  const f = input.files[0];
  return f ? { name: f.name, data: new Uint8Array(await f.arrayBuffer()) } : null;
}

go.onclick = async () => {
  out.innerHTML = "";
  const jp = await readFile(document.getElementById("jp"));
  const en = await readFile(document.getElementById("en"));
  if (!jp) { say("Pick your Japanese ROM first."); return; }
  go.disabled = true;
  say("Patching… (takes a few seconds)");
  pet("busy");
  await new Promise(r => setTimeout(r, 30)); // let the message show
  for (const p of ["/work/jp.bin", "/work/en.bin", "/work/out.bin", "/work/out.tpatch"]) {
    try { py.FS.unlink(p); } catch (e) { /* not there */ }
  }
  py.FS.writeFile("/work/jp.bin", jp.data);
  if (en) py.FS.writeFile("/work/en.bin", en.data);
  let res;
  try {
    res = py.runPython(`web_main.run(${en ? "True" : "False"})`).toJs();
  } catch (e) {
    say("Something went wrong:\n" + e);
    pet("error");
    go.disabled = false;
    return;
  }
  const [ok, text, jpVer, enVer] = res;
  if (window.setReportInfo) window.setReportInfo(jpVer, enVer);
  say(text);
  pet(ok ? "done" : "error");
  if (ok) {
    const stem = jp.name.replace(/\.bin$/i, "");
    link(py.FS.readFile("/work/out.bin"), stem + "_english.bin", "Patched ROM (for emulators)");
    link(py.FS.readFile("/work/out.tpatch"), stem + ".tpatch", "Eggtomo patch");
    makeButton("Make the Open Meets ROM", stem + "_open_meets.bin", "The English ROM for the Open Meets app",
      "web_main.open_meets_rom()", "/work/out_om.bin", text);
    makeButton("Make the Open Meets language file", stem + ".omlang", "English for the Open Meets app, to use with your original ROM",
      `web_main.omlang(${en ? "True" : "False"})`, "/work/out.omlang", text);
  }
  go.disabled = false;
};

// Update a patched ROM or save: patch again, then put the pet of the old ROM / game.flash into it (save_update.py)
ugo.onclick = async () => {
  uout.innerHTML = "";
  const jp = await readFile(document.getElementById("ujp"));
  const en = await readFile(document.getElementById("uen"));
  const fl = await readFile(document.getElementById("uflash"));
  if (!jp || !fl) { ulog.textContent = "Pick your original Japanese ROM and your patched ROM (or game.flash) first."; return; }
  ugo.disabled = true;
  ulog.textContent = "Updating… (takes a few seconds)";
  pet("busy");
  await new Promise(r => setTimeout(r, 30));
  for (const p of ["/work/jp.bin", "/work/en.bin", "/work/out.bin", "/work/out.tpatch", "/work/old.flash", "/work/new.flash"]) {
    try { py.FS.unlink(p); } catch (e) { /* not there */ }
  }
  py.FS.writeFile("/work/jp.bin", jp.data);
  if (en) py.FS.writeFile("/work/en.bin", en.data);
  py.FS.writeFile("/work/old.flash", fl.data);
  let res;
  try {
    res = py.runPython(`web_main.update(${en ? "True" : "False"})`).toJs();
  } catch (e) {
    ulog.textContent = "Something went wrong:\n" + e;
    pet("error");
    ugo.disabled = false;
    return;
  }
  const [ok, text, jpVer, enVer] = res;
  if (window.setReportInfo) window.setReportInfo(jpVer, enVer);
  ulog.textContent = text;
  pet(ok ? "done" : "error");
  if (ok) {
    const stem = jp.name.replace(/\.bin$/i, "");
    if (/\.bin$/i.test(fl.name)) {
      // a whole ROM came in: the same file comes out, new translation, same pet
      link(py.FS.readFile("/work/new.flash"), fl.name.replace(/(_updated)?\.bin$/i, "") + "_updated.bin", "Updated ROM, your pet is in it", uout);
    } else {
      link(py.FS.readFile("/work/new.flash"), "game.flash", "New save", uout);
      link(py.FS.readFile("/work/out.bin"), stem + "_english.bin", "Patched ROM that goes with it", uout);
    }
  }
  ugo.disabled = false;
};

// Look for damaged rooms and items in a save, and mend the ticked ones (save_check.py)
cgo.onclick = async () => {
  cout.innerHTML = "";
  const fl = await readFile(document.getElementById("cflash"));
  if (!fl) { clog.textContent = "Pick your save first."; return; }
  cgo.disabled = true;
  clog.textContent = "Checking…";
  await new Promise(r => setTimeout(r, 30));
  try {
    py.FS.writeFile("/work/check.flash", fl.data);
    const res = py.runPython("web_main.check_save()");
    const [msg, rows] = res.toJs();
    res.destroy();
    clog.textContent = msg;
    if (rows.length) showDamage(fl.name, rows);
  } catch (e) {
    clog.textContent = "Something went wrong:\n" + e;
  }
  cgo.disabled = false;
};

function showDamage(name, rows) {
  const boxes = rows.map(([id, text, sure]) => {
    const l = document.createElement("label");
    l.className = "found";
    const c = document.createElement("input");
    c.type = "checkbox";
    c.value = id;
    c.checked = sure;
    l.append(c, " " + text + (sure ? "" : " Not certain: tick it only if you see glitches."));
    cout.appendChild(l);
    return c;
  });
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = "Fix the ticked ones";
  b.title = "Makes a new file; the one you picked stays as it is";
  const done = document.createElement("div");
  b.onclick = () => {
    done.innerHTML = "";
    const ids = boxes.filter(c => c.checked).map(c => c.value);
    if (!ids.length) { clog.textContent = "Tick at least one."; return; }
    try {
      py.globals.set("chosen", py.toPy(ids));
      py.runPython("web_main.mend_save(chosen)");
      const file = /\.bin$/i.test(name) ? name.replace(/(_fixed)?\.bin$/i, "") + "_fixed.bin" : name;
      link(py.FS.readFile("/work/mended.flash"), file, "Fixed save, your pet is in it", done);
      clog.textContent = "Fixed " + ids.length + ". Keep your old file as a backup until you've seen the new one work.";
    } catch (e) {
      clog.textContent = "Something went wrong:\n" + e;
    }
  };
  cout.append(b, done);
}

// Files for the Open Meets app (a ROM it recognises, or a language file). Made on request: they take a while.
function makeButton(label, name, title, code, path, text) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "dl";
  b.innerHTML = "♡ " + label + "<br><small>" + name + "</small>";
  b.title = title;
  b.onclick = async () => {
    b.disabled = go.disabled = ugo.disabled = true;
    say("Making the Open Meets file… (takes a few seconds)");
    pet("busy");
    await new Promise(r => setTimeout(r, 30));
    try {
      const msg = py.runPython(code);
      link(py.FS.readFile(path), name, title);
      b.remove();
      say(text + "\n" + name + ": " + msg);
      pet("done");
    } catch (e) {
      say("Something went wrong:\n" + e);
      pet("error");
      b.disabled = false;
    }
    go.disabled = ugo.disabled = false;
  };
  out.appendChild(b);
}

function link(bytes, name, label, box = out) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([bytes], { type: "application/octet-stream" }));
  a.download = name;
  a.className = "dl";
  a.innerHTML = "♡ " + label + "<br><small>" + name + "</small>";
  a.title = "Save " + name;
  box.appendChild(a);
}

boot().catch(e => { say("The patcher couldn't start:\n" + e); pet("error"); });
