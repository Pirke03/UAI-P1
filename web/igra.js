// igra.js
// Crtanje table i klikovi. JS NE provjerava pravila: samo salje 3 kliknute tacke
// Python serveru (server.py), a on kaze da li je potez dozvoljen i vraca novo stanje.

const SVG_NS = "http://www.w3.org/2000/svg";
const MARGINA = 30;          // prostor oko table u pikselima
const NAJVECA_SIRINA = 900;  // najveca velicina table na ekranu
const NAJVECA_VISINA = 620;

let stanje = null;     // zadnje stanje dobijeno od servera
let izabrane = [];     // tacke koje je igrac kliknuo u ovom potezu, npr. [[0,1],[2,3]]
let saljem = false;    // dok cekamo odgovor servera, novi klikovi se ignorisu

// ---------- komunikacija sa serverom ----------

async function ucitajStanje() {
  const odgovor = await fetch("/api/stanje");
  stanje = await odgovor.json();
  nacrtaj();
}

async function posalji(putanja, podaci) {
  const odgovor = await fetch(putanja, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(podaci),
  });
  return await odgovor.json();
}

async function posaljiPotez() {
  saljem = true;
  const rezultat = await posalji("/api/potez", { tacke: izabrane });
  saljem = false;
  izabrane = [];
  if (rezultat.stanje) {
    stanje = rezultat.stanje;
  }
  if (rezultat.ok) {
    prikaziPoruku("");
  } else {
    prikaziPoruku("Nedozvoljen potez: " + rezultat.poruka);
  }
  nacrtaj();
}

async function novaIgra() {
  const rezultat = await posalji("/api/nova", {});
  stanje = rezultat.stanje;
  izabrane = [];
  prikaziPoruku("");
  nacrtaj();
}

// ---------- klikovi ----------

function jeIzabrana(r, k) {
  for (const t of izabrane) {
    if (t[0] === r && t[1] === k) {
      return true;
    }
  }
  return false;
}

function klikNaTacku(r, k) {
  if (saljem || stanje.kraj) {
    return;
  }
  if (jeIzabrana(r, k)) {
    // ponovni klik na istu tacku = ponisti izbor te tacke
    izabrane = izabrane.filter(t => !(t[0] === r && t[1] === k));
  } else {
    izabrane.push([r, k]);
  }
  prikaziPoruku("");
  nacrtaj();
  if (izabrane.length === 3) {
    posaljiPotez();
  }
}

// ---------- crtanje ----------

function prikaziPoruku(tekst) {
  document.getElementById("poruka").textContent = tekst;
}

function napraviElement(ime, atributi) {
  const el = document.createElementNS(SVG_NS, ime);
  for (const kljuc in atributi) {
    el.setAttribute(kljuc, atributi[kljuc]);
  }
  return el;
}

function skupTacaka(lista) {
  // lista [[r,k], ...] -> Set stringova "r,k", da brzo provjerimo da li je tacka u listi
  const skup = new Set();
  for (const t of lista) {
    skup.add(t[0] + "," + t[1]);
  }
  return skup;
}

function nacrtaj() {
  const m = stanje.m;
  const n = stanje.n;
  // razmak izmedju tacaka: tabla mora stati u NAJVECA_SIRINA x NAJVECA_VISINA
  const korak = Math.min(70,
    (NAJVECA_SIRINA - 2 * MARGINA) / Math.max(n - 1, 1),
    (NAJVECA_VISINA - 2 * MARGINA) / Math.max(m - 1, 1));
  const poluprecnik = Math.max(4, Math.min(9, korak / 5));
  // tacka (red, kolona) -> piksel (x, y): kolona ide desno, red ide dole
  const x = k => MARGINA + k * korak;
  const y = r => MARGINA + r * korak;

  const svg = document.getElementById("tabla");
  svg.innerHTML = "";
  svg.setAttribute("width", 2 * MARGINA + (n - 1) * korak);
  svg.setAttribute("height", 2 * MARGINA + (m - 1) * korak);

  // 1) trouglovi (prvo, da tacke budu iznad njih)
  for (let i = 0; i < stanje.trouglovi.length; i++) {
    const t = stanje.trouglovi[i];
    const tacke = t.map(p => x(p[1]) + "," + y(p[0])).join(" ");
    svg.appendChild(napraviElement("polygon", {
      points: tacke,
      class: "trougao igrac" + stanje.igraci[i],
    }));
  }

  // 2) tacke
  const potrosene = skupTacaka(stanje.potrosene);
  const izbacene = skupTacaka(stanje.izbacene);
  const vrhovi = skupTacaka(stanje.trouglovi.flat());
  for (let r = 0; r < m; r++) {
    for (let k = 0; k < n; k++) {
      const kljuc = r + "," + k;
      if (izbacene.has(kljuc)) {
        // izbacena tacka: mali sivi x, ne moze se kliknuti
        const d = poluprecnik * 0.7;
        svg.appendChild(napraviElement("line", { x1: x(k) - d, y1: y(r) - d, x2: x(k) + d, y2: y(r) + d, class: "izbacena-x" }));
        svg.appendChild(napraviElement("line", { x1: x(k) - d, y1: y(r) + d, x2: x(k) + d, y2: y(r) - d, class: "izbacena-x" }));
        continue;
      }
      let klasa = "tacka";
      if (vrhovi.has(kljuc)) {
        klasa += " vrh";
      } else if (potrosene.has(kljuc)) {
        klasa += " potrosena";
      }
      if (jeIzabrana(r, k)) {
        klasa += " izabrana";
      }
      const krug = napraviElement("circle", { cx: x(k), cy: y(r), r: poluprecnik, class: klasa });
      krug.addEventListener("click", () => klikNaTacku(r, k));
      svg.appendChild(krug);
    }
  }

  // 3) ko je na potezu: tekst i boja bocnih linija
  const okvir = document.getElementById("okvir-table");
  const status = document.getElementById("status");
  okvir.className = "";
  if (stanje.kraj) {
    okvir.classList.add("kraj");
    status.textContent = "Kraj! Igrač " + stanje.na_potezu + " nema poteza, pobijedio je igrač " + stanje.pobjednik + ".";
  } else {
    okvir.classList.add("na-potezu-" + stanje.na_potezu);
    const boja = stanje.na_potezu === 1 ? "plavi" : "narandžasti";
    status.textContent = "Na potezu: igrač " + stanje.na_potezu + " (" + boja + ")";
  }
}

document.getElementById("nova").addEventListener("click", novaIgra);
ucitajStanje();
