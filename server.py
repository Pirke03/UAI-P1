# server.py
# Mali web server izmedju preglednika (HTML/CSS/JS u folderu web/) i Python koda igre.
# Koristim http.server iz standardne biblioteke, pa ne treba nista instalirati.
#
# Pokretanje:  python3 server.py [m n]            (bez argumenata je 8x10)
#              python3 server.py ploce/neka.txt   (posebna ploca iz fajla)
# pa u pregledniku otvoriti http://localhost:8000
# (drugi port: TRIBA_PORT=8765 python3 server.py)
#
# API (sve u JSON-u):
#   GET  /api/stanje  -> stanje igre
#   POST /api/potez   {"tacke": [[r,k],[r,k],[r,k]]} -> {"ok": .., "poruka": .., "stanje": ..}
#   POST /api/nova    -> nova partija na istoj tabli

import json
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from tabla import Tabla, ucitaj_iz_fajla
from igra import Igra

PORT = int(os.environ.get("TRIBA_PORT", "8000"))
FOLDER_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
VRSTE_FAJLOVA = {".html": "text/html; charset=utf-8",
                 ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8"}

# server pamti samo jednu partiju (aplikaciju koristi jedan korisnik)
tabla = None
igra = None


def stanje_u_rjecnik(igra):
    # tacke su u Pythonu torke (r, k), a JSON zna samo liste, pa ih pretvaram u [r, k]
    trouglovi = []
    for t in igra.trouglovi:
        trouglovi.append([list(t[0]), list(t[1]), list(t[2])])
    kraj = igra.je_kraj()
    return {
        "m": igra.tabla.m,
        "n": igra.tabla.n,
        "izbacene": [list(t) for t in sorted(igra.tabla.izbacene)],
        "trouglovi": trouglovi,
        "igraci": igra.igraci,
        "potrosene": [list(t) for t in sorted(igra.potrosene)],
        "na_potezu": igra.na_potezu,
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
        global igra
        podaci = self.procitaj_tijelo()
        if podaci is None:
            self.posalji_json({"ok": False, "poruka": "neispravan JSON"}, 400)
            return

        if self.path == "/api/potez":
            if igra.je_kraj():
                self.posalji_json({"ok": False, "poruka": "partija je zavrsena",
                                   "stanje": stanje_u_rjecnik(igra)})
                return
            potez = procitaj_potez(podaci)
            if potez is None:
                self.posalji_json({"ok": False, "poruka": "potez mora biti 3 tacke [red, kolona]"}, 400)
                return
            # provjera poteza je SAMO ovdje u Pythonu; JS samo salje klikove
            ok, razlog = igra.odigraj(potez)
            self.posalji_json({"ok": ok, "poruka": razlog, "stanje": stanje_u_rjecnik(igra)})
        elif self.path == "/api/nova":
            igra = Igra(tabla)
            self.posalji_json({"ok": True, "poruka": "", "stanje": stanje_u_rjecnik(igra)})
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
    tabla = napravi_tablu(sys.argv[1:])
    igra = Igra(tabla)
    # samo localhost: aplikaciji se ne moze pristupiti s drugih racunara
    server = HTTPServer(("127.0.0.1", PORT), Obrada)
    print("Triba radi na http://localhost:" + str(PORT) + "  (Ctrl+C za kraj)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nkraj")
