# konzola.py
# Igra Triba u konzoli, covjek protiv covjeka.
# Pokretanje:  python3 konzola.py [m n]   (bez argumenata je 6x6)
#              python3 konzola.py ploce/test_ploca.txt   (posebna ploca iz fajla)
# Potez se unosi kao 6 brojeva: red1 kol1 red2 kol2 red3 kol3, npr. "0 0 0 4 4 0".

import sys
from tabla import Tabla, ucitaj_iz_fajla
from igra import Igra


def procitaj_potez(tekst):
    # od "0 0 0 4 4 0" napravi ((0,0),(0,4),(4,0)); ako unos ne valja vrati None
    dijelovi = tekst.replace(",", " ").split()
    if len(dijelovi) != 6:
        return None
    brojevi = []
    for d in dijelovi:
        if not d.lstrip("-").isdigit():
            return None
        brojevi.append(int(d))
    return ((brojevi[0], brojevi[1]), (brojevi[2], brojevi[3]), (brojevi[4], brojevi[5]))


def napravi_tablu(argumenti):
    if len(argumenti) == 1:
        return ucitaj_iz_fajla(argumenti[0])
    if len(argumenti) == 2:
        return Tabla(int(argumenti[0]), int(argumenti[1]))
    return Tabla(6, 6)


def main():
    igra = Igra(napravi_tablu(sys.argv[1:]))
    print("Triba - covjek protiv covjeka. Igrac 1 crta A, igrac 2 crta B.")
    print("Potez: red1 kol1 red2 kol2 red3 kol3 (npr. 0 0 0 4 4 0), 'k' za kraj.")
    while not igra.je_kraj():
        print()
        igra.ispisi()
        try:
            unos = input("Igrac " + str(igra.na_potezu) + ", tvoj potez: ").strip()
        except EOFError:
            # Ctrl+D ili kraj ulaza
            unos = "k"
        if unos == "k":
            print("Prekinuto.")
            return
        potez = procitaj_potez(unos)
        if potez is None:
            print("Ne razumijem unos, treba 6 cijelih brojeva.")
            continue
        ok, razlog = igra.odigraj(potez)
        if not ok:
            print("Nedozvoljen potez:", razlog)
    print()
    igra.ispisi()
    print("Igrac", igra.na_potezu, "nema poteza. Pobjednik je igrac", igra.pobjednik())


if __name__ == "__main__":
    main()
