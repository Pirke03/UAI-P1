# eksperiment_5_1.py
# Obavezni eksperiment 5.1: AI igrac protiv slucajnog igraca.
# Na svakoj tabli se odigra N partija: u parnim partijama AI igra prvi, u neparnim drugi.
#
# Pokretanje:
#   python3 eksperiment_5_1.py                    -> 1000 partija na 6x6, 10x10 i 20x20
#   python3 eksperiment_5_1.py 100 6x6 10x10      -> 100 partija, samo zadane table
#
# Ponovljivost: partija broj i na tabli koristi seed i za AI i seed 100000 + i za slucajnog
# igraca, a AI je ogranicen "radom" (brojem pregledanih duzi), ne vremenom. Zato svako
# pokretanje daje iste rezultate, bez obzira na brzinu racunara i broj procesa.
#
# Rezultati: rezultati/eksperiment_5_1.csv (jedna partija po redu)
#            rezultati/porazi_5_1.txt (potezi izgubljenih partija, za analizu)

import os
import sys
import time
from multiprocessing import Pool
from tabla import Tabla
from igraci import SlucajniIgrac, odigraj_partiju
from ai import AIIgrac

RAD_PO_POTEZU = 1000000   # ~2 s po potezu na mom racunaru (vidi DNEVNIK, 2026-12-23)
OTVARANJE = "slucajni"
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rezultati")


def jedna_partija(zadatak):
    # zadatak = (m, n, i); vraca rjecnik s rezultatom (mora biti funkcija na vrhu fajla
    # da je multiprocessing moze poslati drugom procesu)
    m, n, i = zadatak
    ai = AIIgrac(seed=i, rad=RAD_PO_POTEZU, otvaranje=OTVARANJE)
    slucajni = SlucajniIgrac(seed=100000 + i)
    pocetak = time.time()
    if i % 2 == 0:
        ai_je = 1
        igra = odigraj_partiju(Tabla(m, n), ai, slucajni)
    else:
        ai_je = 2
        igra = odigraj_partiju(Tabla(m, n), slucajni, ai)
    return {
        "tabla": str(m) + "x" + str(n),
        "partija": i,
        "ai_je": ai_je,
        "ai_pobijedio": igra.pobjednik() == ai_je,
        "poteza": len(igra.trouglovi),
        "sekundi": round(time.time() - pocetak, 2),
        "trouglovi": igra.trouglovi,
    }


def main():
    broj_partija = 1000
    table = [(6, 6), (10, 10), (20, 20)]
    if len(sys.argv) > 1:
        broj_partija = int(sys.argv[1])
    if len(sys.argv) > 2:
        table = []
        for tekst in sys.argv[2:]:
            dijelovi = tekst.split("x")
            table.append((int(dijelovi[0]), int(dijelovi[1])))

    os.makedirs(FOLDER, exist_ok=True)
    csv = open(os.path.join(FOLDER, "eksperiment_5_1.csv"), "w")
    csv.write("tabla,partija,ai_je,ai_pobijedio,poteza,sekundi\n")
    porazi = open(os.path.join(FOLDER, "porazi_5_1.txt"), "w")

    print("AI:", "rad", RAD_PO_POTEZU, "po potezu, otvaranje", OTVARANJE, "|", broj_partija, "partija po tabli")
    sazetak = []
    for (m, n) in table:
        pocetak = time.time()
        zadaci = [(m, n, i) for i in range(broj_partija)]
        # partije su nezavisne, pa ih igram paralelno na svim jezgrama procesora
        with Pool() as bazen:
            rezultati = bazen.map(jedna_partija, zadaci)
        pobjede = {1: 0, 2: 0}
        partija = {1: 0, 2: 0}
        for r in rezultati:
            csv.write(r["tabla"] + "," + str(r["partija"]) + "," + str(r["ai_je"]) + "," +
                      str(int(r["ai_pobijedio"])) + "," + str(r["poteza"]) + "," + str(r["sekundi"]) + "\n")
            partija[r["ai_je"]] += 1
            if r["ai_pobijedio"]:
                pobjede[r["ai_je"]] += 1
            else:
                porazi.write(r["tabla"] + " partija " + str(r["partija"]) + " AI je igrac " +
                             str(r["ai_je"]) + ": " + str(r["trouglovi"]) + "\n")
        csv.flush()
        porazi.flush()
        trajanje = time.time() - pocetak
        red = (str(m) + "x" + str(n) + ": AI prvi " + str(pobjede[1]) + "/" + str(partija[1]) +
               ", AI drugi " + str(pobjede[2]) + "/" + str(partija[2]) +
               ", ukupno " + str(pobjede[1] + pobjede[2]) + "/" + str(broj_partija) +
               " | " + str(round(trajanje / 60, 1)) + " min")
        print(red, flush=True)
        sazetak.append(red)
    csv.close()
    porazi.close()
    print("\n".join(sazetak))


if __name__ == "__main__":
    main()
