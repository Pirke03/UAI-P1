# igraci.py
# Igraci za Tribu. Svaki igrac ima metodu izaberi_potez(igra) koja vraca potez (trojku tacaka).
# Za sada postoji samo slucajni igrac; AI igrac dolazi kasnije.
# Pokretanje: python3 igraci.py   -> partije slucajni protiv slucajnog

import random
import time
from igra import Igra
from geometrija import je_trougao


class SlucajniIgrac:
    # Bira slucajan dozvoljen potez, svi dozvoljeni potezi su jednako vjerovatni.
    # Prima seed, da se svaka partija moze ponoviti.
    def __init__(self, seed=None):
        self.ime = "slucajni"
        self.rng = random.Random(seed)   # svoj generator, ne dira globalni random

    def izaberi_potez(self, igra):
        # Generisanje SVIH poteza je presporo na velikoj tabli (na praznoj 20x20 ima
        # oko 10 miliona trojki tacaka). Zato prvo probam slucajne trojke slobodnih tacaka
        # dok ne naletim na dozvoljenu. Svaka trojka je jednako vjerovatna, pa je i svaki
        # dozvoljen potez jednako vjerovatan. Ako 3000 pokusaja ne uspije (malo poteza je
        # ostalo), generisem sve poteze i biram jedan od njih.
        tacke = igra.slobodne_tacke()
        if len(tacke) < 3:
            return None
        for pokusaj in range(3000):
            trojka = self.rng.sample(tacke, 3)
            trojka.sort()
            potez = (trojka[0], trojka[1], trojka[2])
            if not je_trougao(potez[0], potez[1], potez[2]):
                continue
            ok, razlog = igra.provjeri(potez)
            if ok:
                return potez
        svi = igra.svi_potezi()
        if len(svi) == 0:
            return None
        return self.rng.choice(svi)


def odigraj_partiju(tabla, igrac1, igrac2, ispis=False):
    # Odigra cijelu partiju i vrati zavrsenu igru (pobjednik je igra.pobjednik()).
    igra = Igra(tabla)
    while not igra.je_kraj():
        if igra.na_potezu == 1:
            igrac = igrac1
        else:
            igrac = igrac2
        potez = igrac.izaberi_potez(igra)
        ok, razlog = igra.odigraj(potez)
        if not ok:
            # ovo se ne bi smjelo desiti - igrac je predlozio nedozvoljen potez
            raise Exception("igrac " + igrac.ime + " je predlozio los potez " + str(potez) + ": " + razlog)
        if ispis:
            print("igrac", igra.igraci[-1], "->", potez)
    return igra


if __name__ == "__main__":
    from tabla import Tabla

    # ista dva seeda -> ista partija (ponovljivost)
    p1 = odigraj_partiju(Tabla(6, 6), SlucajniIgrac(1), SlucajniIgrac(2))
    p2 = odigraj_partiju(Tabla(6, 6), SlucajniIgrac(1), SlucajniIgrac(2))
    assert p1.trouglovi == p2.trouglovi
    print("ista partija za iste seedove:", len(p1.trouglovi), "poteza, pobjednik", p1.pobjednik())

    # slucajni protiv slucajnog na nekoliko tabli
    for (m, n, partija) in [(4, 4, 200), (6, 6, 200), (10, 10, 50), (20, 20, 10)]:
        pobjede = {1: 0, 2: 0}
        ukupno_poteza = 0
        pocetak = time.time()
        for i in range(partija):
            # seedovi zavise od broja partije, pa se svaki rezultat moze ponoviti
            igra = odigraj_partiju(Tabla(m, n), SlucajniIgrac(1000 + i), SlucajniIgrac(2000 + i))
            pobjede[igra.pobjednik()] += 1
            ukupno_poteza += len(igra.trouglovi)
        trajanje = time.time() - pocetak
        print(str(m) + "x" + str(n) + ":", partija, "partija, prvi pobijedio", pobjede[1],
              "drugi", pobjede[2], "| prosjecno poteza", round(ukupno_poteza / partija, 1),
              "| vrijeme", round(trajanje, 1), "s")
