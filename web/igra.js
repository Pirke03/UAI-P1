// igra.js
// Crtanje table, klikovi i meni. JS NE provjerava pravila: samo salje 3 kliknute tacke
// Python serveru (server.py), a on kaze da li je potez dozvoljen i vraca novo stanje.
// I AI racuna Python: JS samo kaze serveru "AI je na potezu, odigraj" (/api/ai).

const SVG_NS = "http://www.w3.org/2000/svg";
const MARGINA = 30;          // prostor oko table u pikselima
const NAJVECA_SIRINA = 820;  // najveca velicina table na ekranu
const NAJVECA_VISINA = 620;
const PAUZA_AI = 400;        // ms izmedju AI poteza, da se AI protiv AI moze pratiti

let stanje = null;       // zadnje stanje dobijeno od servera
let izabrane = [];       // tacke koje je igrac kliknuo u ovom potezu, npr. [[0,1],[2,3]]
let saljem = false;      // dok cekamo odgovor servera, novi klikovi se ignorisu
let uredjujem = false;   // true = klik na tacku je izbacuje/vraca (pravljenje posebne ploce)
let izbaceneMeni = [];   // izbacene tacke ploce za sljedecu igru (iz oblika, fajla ili klikova)
let pregledPotez = null; // null = prikazujem trenutno stanje, broj = prikazujem prvih k poteza
let pauzirano = false;   // pauza za AI protiv AI

// ---------- komunikacija sa serverom ----------

async function ucitajStanje() {
  const odgovor = await fetch("/api/stanje");
  stanje = await odgovor.json();
  // meni popunim postavkama trenutne igre
  document.getElementById("m").value = stanje.m;
  document.getElementById("n").value = stanje.n;
  document.getElementById("igrac1").value = stanje.vrste["1"];
  document.getElementById("igrac2").value = stanje.vrste["2"];
  document.getElementById("vrijeme").value = stanje.vrijeme;
  izbaceneMeni = stanje.izbacene;
  nacrtaj();
  mozdaAI();
}

async function posalji(putanja, podaci) {
  const odgovor = await fetch(putanja, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(podaci),
  });
  return await odgovor.json();
}

function novoStanje(rezultat) {
  if (rezultat.stanje) {
    stanje = rezultat.stanje;
  }
  if (rezultat.ok) {
    prikaziPoruku("");
  } else {
    prikaziPoruku("Nedozvoljen potez: " + rezultat.poruka);
  }
  nacrtaj();
  mozdaAI();
}

async function posaljiPotez() {
  saljem = true;
  const rezultat = await posalji("/api/potez", { tacke: izabrane });
  saljem = false;
  izabrane = [];
  novoStanje(rezultat);
}

function aiJeNaPotezu() {
  return stanje && !stanje.kraj && stanje.vrste[String(stanje.na_potezu)] === "ai";
}

function mozdaAI() {
  // ako je AI na potezu, zamolim server da odigra (poslije kratke pauze)
  if (!aiJeNaPotezu() || uredjujem || pauzirano || saljem) {
    return;
  }
  saljem = true;
  document.getElementById("status").textContent = "AI (igrač " + stanje.na_potezu + ") razmišlja...";
  setTimeout(async () => {
    const rezultat = await posalji("/api/ai", {});
    saljem = false;
    novoStanje(rezultat);
  }, PAUZA_AI);
}

async function pocniIgru() {
  const podaci = {
    m: Number(document.getElementById("m").value),
    n: Number(document.getElementById("n").value),
    izbacene: izbaceneMeni,
    igrac1: document.getElementById("igrac1").value,
    igrac2: document.getElementById("igrac2").value,
    vrijeme: Number(document.getElementById("vrijeme").value),
  };
  if (saljem) {
    prikaziPoruku("Sačekaj da AI završi potez.");
    return;
  }
  const rezultat = await posalji("/api/nova", podaci);
  if (!rezultat.ok) {
    prikaziPoruku(rezultat.poruka);
    return;
  }
  uredjujem = false;
  pauzirano = false;
  pregledPotez = null;
  izabrane = [];
  novoStanje(rezultat);
}

// ---------- meni: posebne ploce ----------

function dimenzijeMenija() {
  return [Number(document.getElementById("m").value), Number(document.getElementById("n").value)];
}

function dimenzijeValjaju() {
  const [m, n] = dimenzijeMenija();
  return Number.isInteger(m) && Number.isInteger(n) && m >= 2 && n >= 2 && m <= 20 && n <= 20;
}

async function primijeniOblik() {
  if (!dimenzijeValjaju()) {
    prikaziPoruku("Dimenzije moraju biti od 2 do 20.");
    return;
  }
  const [m, n] = dimenzijeMenija();
  const rezultat = await posalji("/api/oblik", { m: m, n: n, oblik: document.getElementById("oblik").value });
  if (!rezultat.ok) {
    prikaziPoruku(rezultat.poruka);
    return;
  }
  izbaceneMeni = rezultat.izbacene;
  uredjujem = true;
  prikaziPoruku("");
  nacrtaj();
}

function promjenaDimenzija() {
  // stara ploca ne odgovara novim dimenzijama, pa ispocetka primijenim izabrani oblik
  if (dimenzijeValjaju()) {
    primijeniOblik();
  }
}

function ukljuciUredjivanje() {
  if (!dimenzijeValjaju()) {
    prikaziPoruku("Dimenzije moraju biti od 2 do 20.");
    return;
  }
  uredjujem = !uredjujem;
  pregledPotez = null;
  nacrtaj();
  mozdaAI();
}

async function snimiPlocu() {
  if (!dimenzijeValjaju()) {
    prikaziPoruku("Dimenzije moraju biti od 2 do 20.");
    return;
  }
  // ako ne uredjujem, snimam plocu trenutne igre
  let m, n, izbacene;
  if (uredjujem) {
    [m, n] = dimenzijeMenija();
    izbacene = izbaceneMeni;
  } else {
    m = stanje.m;
    n = stanje.n;
    izbacene = stanje.izbacene;
  }
  const rezultat = await posalji("/api/snimi", { m: m, n: n, izbacene: izbacene });
  if (!rezultat.ok) {
    prikaziPoruku(rezultat.poruka);
    return;
  }
  // fajl napravim u pregledniku i "kliknem" link za preuzimanje
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([rezultat.tekst], { type: "text/plain" }));
  link.download = "ploca_" + m + "x" + n + ".txt";
  link.click();
  URL.revokeObjectURL(link.href);
}

async function ucitajPlocu(dogadjaj) {
  const fajl = dogadjaj.target.files[0];
  if (!fajl) {
    return;
  }
  const tekst = await fajl.text();
  dogadjaj.target.value = "";   // da se isti fajl moze ucitati opet
  const rezultat = await posalji("/api/ucitaj", { tekst: tekst });
  if (!rezultat.ok) {
    prikaziPoruku(rezultat.poruka);
    return;
  }
  document.getElementById("m").value = rezultat.m;
  document.getElementById("n").value = rezultat.n;
  izbaceneMeni = rezultat.izbacene;
  uredjujem = true;
  prikaziPoruku("Ploča učitana. Klikni \"Počni igru\".");
  nacrtaj();
}

// ---------- pregled partije ----------

function pomjeriPregled(koliko) {
  const ukupno = stanje.trouglovi.length;
  let k = pregledPotez === null ? ukupno : pregledPotez;
  if (koliko === "pocetak") {
    k = 0;
  } else if (koliko === "kraj") {
    k = ukupno;
  } else {
    k = Math.max(0, Math.min(ukupno, k + koliko));
  }
  // na zadnjem potezu se vracam na "uzivo", da igra moze nastaviti
  pregledPotez = k === ukupno ? null : k;
  izabrane = [];
  uredjujem = false;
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
  if (uredjujem) {
    // izbaci tacku ili je vrati
    const kljuc = r + "," + k;
    if (skupTacaka(izbaceneMeni).has(kljuc)) {
      izbaceneMeni = izbaceneMeni.filter(t => !(t[0] === r && t[1] === k));
    } else {
      izbaceneMeni.push([r, k]);
    }
    nacrtaj();
    return;
  }
  if (saljem || stanje.kraj || pregledPotez !== null || aiJeNaPotezu()) {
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
  // sta crtam: plocu koju uredjujem, ili igru (cijelu ili do poteza pregledPotez)
  let m, n, izbaceneLista, trouglovi, igraci, potroseneLista;
  if (uredjujem) {
    [m, n] = dimenzijeMenija();
    izbaceneLista = izbaceneMeni;
    trouglovi = [];
    igraci = [];
    potroseneLista = [];
  } else {
    m = stanje.m;
    n = stanje.n;
    izbaceneLista = stanje.izbacene;
    const k = pregledPotez === null ? stanje.trouglovi.length : pregledPotez;
    trouglovi = stanje.trouglovi.slice(0, k);
    igraci = stanje.igraci.slice(0, k);
    potroseneLista = stanje.potrosene_po_potezu.slice(0, k).flat();
  }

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

  // 1) trouglovi (prvo, da tacke budu iznad njih); zadnji potez je deblji
  for (let i = 0; i < trouglovi.length; i++) {
    const t = trouglovi[i];
    const tacke = t.map(p => x(p[1]) + "," + y(p[0])).join(" ");
    let klasa = "trougao igrac" + igraci[i];
    if (i === trouglovi.length - 1) {
      klasa += " zadnji";
    }
    svg.appendChild(napraviElement("polygon", { points: tacke, class: klasa }));
  }

  // 2) tacke
  const potrosene = skupTacaka(potroseneLista);
  const izbacene = skupTacaka(izbaceneLista);
  const vrhovi = skupTacaka(trouglovi.flat());
  for (let r = 0; r < m; r++) {
    for (let k = 0; k < n; k++) {
      const kljuc = r + "," + k;
      if (izbacene.has(kljuc)) {
        // izbacena tacka: mali sivi x (u uredjivanju se moze kliknuti da se vrati)
        const d = poluprecnik * 0.7;
        svg.appendChild(napraviElement("line", { x1: x(k) - d, y1: y(r) - d, x2: x(k) + d, y2: y(r) + d, class: "izbacena-x" }));
        svg.appendChild(napraviElement("line", { x1: x(k) - d, y1: y(r) + d, x2: x(k) + d, y2: y(r) - d, class: "izbacena-x" }));
        if (uredjujem) {
          const meta = napraviElement("circle", { cx: x(k), cy: y(r), r: poluprecnik, class: "meta" });
          meta.addEventListener("click", () => klikNaTacku(r, k));
          svg.appendChild(meta);
        }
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
  const uputa = document.getElementById("uputa");
  okvir.className = "";
  const ukupno = stanje.trouglovi.length;
  if (uredjujem) {
    okvir.classList.add("kraj");
    status.textContent = "Uređivanje ploče " + m + "×" + n;
    uputa.textContent = "Klik na tačku je izbacuje (ili vraća). Kad je ploča gotova, klikni \"Počni igru\".";
  } else if (pregledPotez !== null) {
    okvir.classList.add("kraj");
    status.textContent = "Pregled partije: potez " + pregledPotez + " od " + ukupno;
    uputa.textContent = "Strelicama se kreći kroz partiju. Na zadnjem potezu se igra nastavlja.";
  } else if (stanje.kraj) {
    okvir.classList.add("kraj");
    status.textContent = "Kraj! Igrač " + stanje.na_potezu + " nema poteza, pobijedio je igrač " + stanje.pobjednik + ".";
    uputa.textContent = "Strelicama ispod table možeš pregledati partiju potez po potez.";
  } else {
    okvir.classList.add("na-potezu-" + stanje.na_potezu);
    const boja = stanje.na_potezu === 1 ? "plavi" : "narandžasti";
    const ko = stanje.vrste[String(stanje.na_potezu)] === "ai" ? "AI" : "čovjek";
    status.textContent = "Na potezu: igrač " + stanje.na_potezu + " (" + boja + ", " + ko + ")";
    uputa.textContent = "Klikni tri tačke da nacrtaš trougao. Ponovni klik na označenu tačku poništava izbor.";
  }

  document.getElementById("broj-poteza").textContent =
    "potez " + (pregledPotez === null ? ukupno : pregledPotez) + " / " + ukupno;
  document.getElementById("info").textContent = stanje.zadnji_ai;
  document.getElementById("uredi").textContent = uredjujem ? "Završi uređivanje" : "Uredi ploču (klik izbacuje tačku)";
  const pauza = document.getElementById("pauza");
  pauza.hidden = !(stanje.vrste["1"] === "ai" && stanje.vrste["2"] === "ai") || stanje.kraj;
  pauza.textContent = pauzirano ? "Nastavi" : "Pauza";
}

// ---------- dugmad ----------

document.getElementById("pocni").addEventListener("click", pocniIgru);
document.getElementById("uredi").addEventListener("click", ukljuciUredjivanje);
document.getElementById("oblik").addEventListener("change", primijeniOblik);
document.getElementById("m").addEventListener("change", promjenaDimenzija);
document.getElementById("n").addEventListener("change", promjenaDimenzija);
document.getElementById("snimi").addEventListener("click", snimiPlocu);
document.getElementById("ucitaj").addEventListener("click", () => document.getElementById("fajl").click());
document.getElementById("fajl").addEventListener("change", ucitajPlocu);
document.getElementById("pauza").addEventListener("click", () => {
  pauzirano = !pauzirano;
  nacrtaj();
  mozdaAI();
});
document.getElementById("na-pocetak").addEventListener("click", () => pomjeriPregled("pocetak"));
document.getElementById("nazad").addEventListener("click", () => pomjeriPregled(-1));
document.getElementById("naprijed").addEventListener("click", () => pomjeriPregled(1));
document.getElementById("na-kraj").addEventListener("click", () => pomjeriPregled("kraj"));
ucitajStanje();
