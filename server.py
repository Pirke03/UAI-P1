# server.py
# Mali web server izmedju preglednika (HTML/CSS/JS u folderu web/) i Python koda igre.
# Koristim http.server iz standardne biblioteke, pa ne treba nista instalirati.
#
# Pokretanje:  python3 server.py [m n]            (bez argumenata je 8x10, covjek protiv AI)
#              python3 server.py ploce/neka.txt   (posebna ploca iz fajla)
# pa u pregledniku otvoriti http://localhost:8000
# (drugi port: TRIBA_PORT=8765 python3 server.py)
#
# API (sve u JSON-u):
#   GET  /api/stanje  -> stanje igre
#   POST /api/potez   {"tacke": [[r,k],[r,k],[r,k]]} -> {"ok": .., "poruka": .., "stanje": ..}
#   POST /api/ai      -> AI odigra potez (ako je AI na potezu)
#   POST /api/nova    {"m", "n", "izbacene", "igrac1", "igrac2", "vrijeme"} -> nova partija
#                     (igrac1/igrac2 su "covjek" ili "ai"; bez podataka: ista tabla i igraci)
#   POST /api/oblik   {"m", "n", "oblik"} -> izbacene tacke za taj oblik ploce
#   POST /api/snimi   {"m", "n", "izbacene"} -> tekst ploce (za snimanje u fajl)
#   POST /api/ucitaj  {"tekst"} -> m, n, izbacene iz teksta ploce

import json
import os
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from tabla import Tabla, ucitaj_iz_fajla, tabla_iz_teksta, napravi_oblik, OBLICI
from igra import Igra
from ai import AIIgrac
from geometrija import tacke_na_stranicama

PORT = int(os.environ.get("TRIBA_PORT", "8000"))
FOLDER_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
VRSTE_FAJLOVA = {".html": "text/html; charset=utf-8",
                 ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8"}

# server pamti samo jednu partiju (aplikaciju koristi jedan korisnik)
tabla = None
igra = None
vrste_igraca = {1: "covjek", 2: "covjek"}   # ko igra: "covjek" ili "ai"
ai_igraci = {}                              # broj igraca -> AIIgrac (samo za AI igrace)
vrijeme_ai = 1.0                            # sekundi po potezu za AI u aplikaciji
broj_partije = 0                            # za seed AI igraca (svaka partija drugi seed)
zadnji_ai = ""                              # opis zadnjeg AI poteza (dubina, vrijeme)


def nova_partija(nova_tabla, igrac1, igrac2, vrijeme):
    global tabla, igra, vrste_igraca, ai_igraci, vrijeme_ai, broj_partije, zadnji_ai
    tabla = nova_tabla
    igra = Igra(tabla)
    vrste_igraca = {1: igrac1, 2: igrac2}
    vrijeme_ai = vrijeme
    broj_partije += 1
    zadnji_ai = ""
    ai_igraci = {}
    for broj in [1, 2]:
        if vrste_igraca[broj] == "ai":
            ai_igraci[broj] = AIIgrac(vrijeme=vrijeme, seed=broj_partije * 10 + broj)


def tacke_u_listu(skup):
    return [list(t) for t in sorted(skup)]


def stanje_u_rjecnik(igra):
    # tacke su u Pythonu torke (r, k), a JSON zna samo liste, pa ih pretvaram u [r, k]
    trouglovi = []
    potrosene_po_potezu = []   # za pregled partije potez po potez (JS ne zna racunati te tacke)
    for t in igra.trouglovi:
        trouglovi.append([list(t[0]), list(t[1]), list(t[2])])
        potrosene_po_potezu.append(tacke_u_listu(tacke_na_stranicama(t[0], t[1], t[2])))
    kraj = igra.je_kraj()
    return {
        "m": igra.tabla.m,
        "n": igra.tabla.n,
        "izbacene": tacke_u_listu(igra.tabla.izbacene),
        "trouglovi": trouglovi,
        "igraci": igra.igraci,
        "potrosene": tacke_u_listu(igra.potrosene),
        "potrosene_po_potezu": potrosene_po_potezu,
        "na_potezu": igra.na_potezu,
        "vrste": {"1": vrste_igraca[1], "2": vrste_igraca[2]},
        "vrijeme": vrijeme_ai,
        "zadnji_ai": zadnji_ai,
        "kraj": kraj,
        "pobjednik": igra.pobjednik() if kraj else None,
    }


def procitaj_potez(podaci):
    # iz {"tacke": [[r,k],[r,k],[r,k]]} napravi ((r,k),(r,k),(r,k)); ako ne valja vrati None
    tacke = podaci.get("tacke")
    if not isinstance(tacke, list) or len(tacke) != 3:
        return None
    potez = []
    for t in tacke:
        if not isinstance(t, list) or len(t) != 2:
            return None
        if not isinstance(t[0], int) or not isinstance(t[1], int):
            return None
        potez.append((t[0], t[1]))
    return tuple(potez)


def procitaj_tablu(podaci):
    # iz {"m", "n", "izbacene"} napravi Tablu; ako ne valja baca ValueError s porukom
    m = podaci.get("m")
    n = podaci.get("n")
    if not isinstance(m, int) or not isinstance(n, int) or m < 2 or n < 2 or m > 20 or n > 20:
        raise ValueError("dimenzije moraju biti cijeli brojevi od 2 do 20")
    t = Tabla(m, n)
    izbacene = podaci.get("izbacene", [])
    if not isinstance(izbacene, list):
        raise ValueError("izbacene tacke moraju biti lista")
    for tacka in izbacene:
        if not isinstance(tacka, list) or len(tacka) != 2:
            raise ValueError("tacka mora biti [red, kolona]")
        if not isinstance(tacka[0], int) or not isinstance(tacka[1], int):
            raise ValueError("tacka mora biti [red, kolona]")
        if not t.je_na_tabli((tacka[0], tacka[1])):
            raise ValueError("tacka " + str(tacka) + " nije na tabli")
        t.izbaci_tacku((tacka[0], tacka[1]))
    return t


class Obrada(BaseHTTPRequestHandler):
    def posalji_json(self, podaci, status=200):
        tijelo = json.dumps(podaci).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tijelo)))
        self.end_headers()
        self.wfile.write(tijelo)

    def posalji_fajl(self, ime):
        # samo fajlovi direktno u folderu web/ (bez "..", da se ne moze citati ostatak diska)
        if "/" in ime or "\\" in ime or ".." in ime:
            self.send_error(404)
            return
        putanja = os.path.join(FOLDER_WEB, ime)
        nastavak = os.path.splitext(ime)[1]
        if not os.path.isfile(putanja) or nastavak not in VRSTE_FAJLOVA:
            self.send_error(404)
            return
        f = open(putanja, "rb")
        tijelo = f.read()
        f.close()
        self.send_response(200)
        self.send_header("Content-Type", VRSTE_FAJLOVA[nastavak])
        self.send_header("Content-Length", str(len(tijelo)))
        self.end_headers()
        self.wfile.write(tijelo)

    def procitaj_tijelo(self):
        duzina = int(self.headers.get("Content-Length", 0))
        if duzina == 0:
            return {}
        try:
            podaci = json.loads(self.rfile.read(duzina).decode("utf-8"))
        except ValueError:
            return None
        if not isinstance(podaci, dict):
            return None
        return podaci

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.posalji_fajl("index.html")
        elif self.path == "/api/stanje":
            self.posalji_json(stanje_u_rjecnik(igra))
        else:
            self.posalji_fajl(self.path.lstrip("/"))

    def do_POST(self):
        global zadnji_ai
        podaci = self.procitaj_tijelo()
        if podaci is None:
            self.posalji_json({"ok": False, "poruka": "neispravan JSON"}, 400)
            return

        if self.path == "/api/potez":
            if igra.je_kraj():
                self.posalji_json({"ok": False, "poruka": "partija je zavrsena",
                                   "stanje": stanje_u_rjecnik(igra)})
                return
            if vrste_igraca[igra.na_potezu] != "covjek":
                self.posalji_json({"ok": False, "poruka": "na potezu je AI",
                                   "stanje": stanje_u_rjecnik(igra)})
                return
            potez = procitaj_potez(podaci)
            if potez is None:
                self.posalji_json({"ok": False, "poruka": "potez mora biti 3 tacke [red, kolona]"}, 400)
                return
            # provjera poteza je SAMO ovdje u Pythonu; JS samo salje klikove
            ok, razlog = igra.odigraj(potez)
            self.posalji_json({"ok": ok, "poruka": razlog, "stanje": stanje_u_rjecnik(igra)})

        elif self.path == "/api/ai":
            if igra.je_kraj() or vrste_igraca[igra.na_potezu] != "ai":
                self.posalji_json({"ok": False, "poruka": "AI nije na potezu",
                                   "stanje": stanje_u_rjecnik(igra)})
                return
            ai = ai_igraci[igra.na_potezu]
            pocetak = time.time()
            potez = ai.izaberi_potez(igra)
            ok, razlog = igra.odigraj(potez)
            if ai.dubina == 0:
                zadnji_ai = "AI potez za " + str(round(time.time() - pocetak, 2)) + " s (otvaranje, bez pretrage)"
            else:
                zadnji_ai = ("AI potez za " + str(round(time.time() - pocetak, 2)) + " s, dubina " +
                             str(ai.dubina) + ", " + str(ai.cvorovi) + " cvorova")
                if ai.vrijednost >= 99000:
                    zadnji_ai += " (AI zna da pobjedjuje)"
                elif ai.vrijednost <= -99000:
                    zadnji_ai += " (AI zna da gubi uz dobru igru protivnika)"
            self.posalji_json({"ok": ok, "poruka": razlog, "stanje": stanje_u_rjecnik(igra)})

        elif self.path == "/api/nova":
            if len(podaci) == 0:
                # ista tabla i isti igraci
                nova_partija(tabla, vrste_igraca[1], vrste_igraca[2], vrijeme_ai)
            else:
                try:
                    nova_tabla = procitaj_tablu(podaci)
                except ValueError as greska:
                    self.posalji_json({"ok": False, "poruka": str(greska)}, 400)
                    return
                igrac1 = podaci.get("igrac1", "covjek")
                igrac2 = podaci.get("igrac2", "covjek")
                vrijeme = podaci.get("vrijeme", 1.0)
                if igrac1 not in ["covjek", "ai"] or igrac2 not in ["covjek", "ai"]:
                    self.posalji_json({"ok": False, "poruka": "igrac mora biti covjek ili ai"}, 400)
                    return
                if not isinstance(vrijeme, (int, float)) or vrijeme < 0.1 or vrijeme > 30:
                    self.posalji_json({"ok": False, "poruka": "vrijeme mora biti od 0.1 do 30 s"}, 400)
                    return
                nova_partija(nova_tabla, igrac1, igrac2, float(vrijeme))
            self.posalji_json({"ok": True, "poruka": "", "stanje": stanje_u_rjecnik(igra)})

        elif self.path == "/api/oblik":
            oblik = podaci.get("oblik")
            if oblik not in OBLICI:
                self.posalji_json({"ok": False, "poruka": "nepoznat oblik"}, 400)
                return
            try:
                t = procitaj_tablu({"m": podaci.get("m"), "n": podaci.get("n")})
            except ValueError as greska:
                self.posalji_json({"ok": False, "poruka": str(greska)}, 400)
                return
            t = napravi_oblik(t.m, t.n, oblik)
            self.posalji_json({"ok": True, "izbacene": tacke_u_listu(t.izbacene)})

        elif self.path == "/api/snimi":
            try:
                t = procitaj_tablu(podaci)
            except ValueError as greska:
                self.posalji_json({"ok": False, "poruka": str(greska)}, 400)
                return
            self.posalji_json({"ok": True, "tekst": t.u_tekst()})

        elif self.path == "/api/ucitaj":
            tekst = podaci.get("tekst")
            if not isinstance(tekst, str):
                self.posalji_json({"ok": False, "poruka": "nema teksta ploce"}, 400)
                return
            try:
                t = tabla_iz_teksta(tekst)
                if t.m < 2 or t.n < 2:
                    raise ValueError("dimenzije moraju biti bar 2")
            except (ValueError, IndexError) as greska:
                self.posalji_json({"ok": False, "poruka": "fajl ne valja: " + str(greska)})
                return
            self.posalji_json({"ok": True, "m": t.m, "n": t.n, "izbacene": tacke_u_listu(t.izbacene)})

        else:
            self.send_error(404)

    def log_message(self, format, *args):
        # ne ispisuj svaki zahtjev u konzolu
        pass


def napravi_tablu(argumenti):
    if len(argumenti) == 1:
        return ucitaj_iz_fajla(argumenti[0])
    if len(argumenti) == 2:
        return Tabla(int(argumenti[0]), int(argumenti[1]))
    return Tabla(8, 10)


if __name__ == "__main__":
    nova_partija(napravi_tablu(sys.argv[1:]), "covjek", "ai", 1.0)
    # samo localhost: aplikaciji se ne moze pristupiti s drugih racunara
    server = HTTPServer(("127.0.0.1", PORT), Obrada)
    print("Triba radi na http://localhost:" + str(PORT) + "  (Ctrl+C za kraj)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nkraj")
