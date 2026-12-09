// The network strip: the same list on every site. "url": null = not out yet (shown as "soon").
// Change it here, then copy this file to every site.
const SITES = [
  { id: "meets-english", name: "Meets English", url: "https://kamuigakai.github.io/meets-english-patcher/" },
  { id: "meets-combo",   name: "Meets Combo",   url: null },
  { id: "idl-combo",     name: "iD L Combo",    url: null },
  { id: "nine-planets",  name: "9 Planets",     url: null },
  { id: "eggtomo",       name: "Eggtomo app",   url: null },
  { id: "workshop",      name: "Eggtomo Workshop", url: null },
];
const THIS_SITE = document.body.dataset.site;   // set on <body data-site="..."> in each index.html
(function net() {
  const nav = document.getElementById("net");
  // the Eggtomo sticker sits in the top-left corner, over the strip (each site has its own eggtomo.png colours)
  nav.insertAdjacentHTML("beforebegin", '<img class="corner-logo" src="eggtomo.png" alt="Eggtomo" title="Eggtomo: our Tamagotchi patchers and apps">');
  nav.innerHTML = SITES.map(s => {
    const cur = s.id === THIS_SITE ? ' aria-current="page"' : "";
    if (cur) return `<span class="site"${cur}>${s.name}</span>`;
    return s.url ? `<a class="site" href="${s.url}">${s.name}</a>`
                 : `<span class="site" title="Not out yet">${s.name} <small>soon</small></span>`;
  }).join("");
})();
