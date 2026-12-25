# igra.py
# Stanje jedne partije Tribe: tabla, odigrani trouglovi, ko je na potezu, potrosene tacke, kraj.
# Igraci su 1 (prvi) i 2 (drugi).

from geometrija import je_trougao, tacke_na_stranicama, duzi_se_sijeku, stranice
from geometrija import okvir, okviri_se_preklapaju
from pravila import provjeri_potez


class Igra:
    def __init__(self, tabla):
        self.tabla = tabla
        self.trouglovi = []   # odigrani trouglovi, redom
        self.igraci = []      # igraci[i] = ko je odigrao trouglovi[i] (1 ili 2)
        self.okviri = []      # okviri[i] = okvir trougla trouglovi[i] (za brzu predprovjeru)
        self.na_potezu = 1
        # tacke koje se vise ne mogu koristiti kao vrh (vrhovi i tacke na stranicama)
        # cuvam ih u skupu i dopunjavam poslije svakog poteza, umjesto da ih racunam ispocetka
        self.potrosene = set()
        # da li jos ima poteza - pamtim rezultat da ga ne racunam vise puta za istu poziciju
        self.zapamcen_kraj = None

    def slobodne_tacke(self):
        # tacke koje jos mogu biti vrh: nisu izbacene i nisu potrosene
        lista = []
        for t in self.tabla.slobodne_tacke():
            if t not in self.potrosene:
                lista.append(t)
        return lista

    def provjeri(self, potez):
        return provjeri_potez(self.tabla, self.trouglovi, potez, self.potrosene)

    def odigraj(self, potez):
        # Odigra potez igraca na potezu. Vraca (True, "") ili (False, razlog).
        # Nedozvoljen potez se ne odigra i stanje ostaje isto.
        potez = (tuple(potez[0]), tuple(potez[1]), tuple(potez[2]))
        ok, razlog = self.provjeri(potez)
        if not ok:
            return (False, razlog)
        self.trouglovi.append(potez)
        self.igraci.append(self.na_potezu)
        self.okviri.append(okvir(potez))
        for t in tacke_na_stranicama(potez[0], potez[1], potez[2]):
            self.potrosene.add(t)
        self.na_potezu = 3 - self.na_potezu   # 1 -> 2, 2 -> 1
        self.zapamcen_kraj = None
        return (True, "")

    def vrati_potez(self):
        # Ponisti zadnji odigrani potez (treba za minimax: probam potez pa ga vratim,
        # umjesto da za svaki cvor kopiram cijelu igru).
        # Tacke tog trougla smijem samo izbaciti iz skupa potrosenih: dva trougla se ne
        # smiju dodirivati, pa nijedna tacka ne pripada obodu dva trougla.
        potez = self.trouglovi.pop()
        self.igraci.pop()
        self.okviri.pop()
        for t in tacke_na_stranicama(potez[0], potez[1], potez[2]):
            self.potrosene.discard(t)
        self.na_potezu = 3 - self.na_potezu
        self.zapamcen_kraj = None
        return potez

    def duz_je_slobodna(self, a, b):
        # da li duz ab ne dira nijednu stranicu odigranih trouglova
        okvir_duzi = okvir((a, b))
        for i in range(len(self.trouglovi)):
            t = self.trouglovi[i]
            # brza predprovjera: ako se okviri ne preklapaju, nema presjeka
            if not okviri_se_preklapaju(okvir_duzi, self.okviri[i]):
                continue
            for s in stranice(t):
                if duzi_se_sijeku(a, b, s[0], s[1]):
                    return False
        return True

    def moguci_potezi(self):
        # Generator svih dozvoljenih poteza (svaki trougao jednom, tacke poredane).
        # Ideja: trougao abc je dozvoljen ako su a, b, c slobodne, nisu na istoj pravoj
        # i nijedna od tri stranice ne dira stare trouglove. Ista duz (npr. ab) se pojavljuje
        # u mnogo trouglova, pa rezultat za svaki par tacaka pamtim u rjecniku.
        tacke = self.slobodne_tacke()
        broj = len(tacke)
        parovi = {}

        def par_dobar(i, j):
            if (i, j) not in parovi:
                parovi[(i, j)] = self.duz_je_slobodna(tacke[i], tacke[j])
            return parovi[(i, j)]

        for i in range(broj):
            for j in range(i + 1, broj):
                if not par_dobar(i, j):
                    continue
                for k in range(j + 1, broj):
                    if not je_trougao(tacke[i], tacke[j], tacke[k]):
                        continue
                    if par_dobar(i, k) and par_dobar(j, k):
                        yield (tacke[i], tacke[j], tacke[k])

    def svi_potezi(self):
        return list(self.moguci_potezi())

    def ima_poteza(self):
        # dovoljno je naci jedan potez, ne treba generisati sve
        if self.zapamcen_kraj is None:
            ima = False
            for potez in self.moguci_potezi():
                ima = True
                break
            self.zapamcen_kraj = not ima
        return not self.zapamcen_kraj

    def je_kraj(self):
        return not self.ima_poteza()

    def pobjednik(self):
        # Igrac koji je na potezu, a nema poteza, gubi. Dok igra traje vraca None.
        if not self.je_kraj():
            return None
        return 3 - self.na_potezu

    def ispisi(self):
        # ispis u konzoli:
        #   .  slobodna tacka       x  izbacena
        #   A  vrh trougla igraca 1 B  vrh trougla igraca 2
        #   o  tacka na stranici (vise se ne moze koristiti)
        vrhovi = {}
        for i in range(len(self.trouglovi)):
            for t in self.trouglovi[i]:
                if self.igraci[i] == 1:
                    vrhovi[t] = "A"
                else:
                    vrhovi[t] = "B"
        zaglavlje = "   "
        for kolona in range(self.tabla.n):
            zaglavlje += str(kolona % 10) + " "
        print(zaglavlje)
        for red in range(self.tabla.m):
            linija = str(red).rjust(2) + " "
            for kolona in range(self.tabla.n):
                t = (red, kolona)
                if t in vrhovi:
                    linija += vrhovi[t] + " "
                elif t in self.potrosene:
                    linija += "o "
                elif t in self.tabla.izbacene:
                    linija += "x "
                else:
                    linija += ". "
            print(linija)


# testiranje (pokrece se samo kad se pokrene ovaj fajl direktno)
if __name__ == "__main__":
    from itertools import combinations
    from tabla import Tabla
    from pravila import je_dozvoljen_potez

    # 2x2: 4 tacke, svake 3 cine trougao -> 4 poteza; poslije bilo kojeg nema vise poteza
    ig = Igra(Tabla(2, 2))
    assert len(ig.svi_potezi()) == 4
    assert not ig.je_kraj()
    ok, razlog = ig.odigraj(((0, 0), (0, 1), (1, 0)))
    assert ok
    assert ig.na_potezu == 2
    assert ig.je_kraj()
    assert ig.pobjednik() == 1
    print("2x2: prvi igrac pobjedjuje odmah")

    # 3x3: C(9,3) = 84 trojke, od toga 8 na istoj pravoj (3 reda, 3 kolone, 2 dijagonale) -> 76
    ig = Igra(Tabla(3, 3))
    assert len(ig.svi_potezi()) == 76
    print("3x3: 76 mogucih prvih poteza")

    # nedozvoljen potez se ne odigra i ne mijenja igraca na potezu
    ig = Igra(Tabla(6, 6))
    ig.odigraj(((0, 0), (0, 4), (4, 0)))
    ok, razlog = ig.odigraj(((0, 0), (5, 5), (5, 3)))
    assert not ok
    assert ig.na_potezu == 2
    assert len(ig.trouglovi) == 1
    print("odbijen potez:", razlog)

    # generator mora dati iste poteze kao provjera svih trojki preko pravila.py (sporo, ali sigurno)
    ig.odigraj(((5, 5), (5, 3), (3, 5)))
    brzi = set(ig.svi_potezi())
    spori = set()
    for trojka in combinations(ig.tabla.sve_tacke(), 3):
        if je_dozvoljen_potez(ig.tabla, ig.trouglovi, trojka):
            spori.add(trojka)
    assert brzi == spori
    print("generator = provjera svih trojki,", len(brzi), "poteza")

    # odigraj pa vrati -> stanje mora biti isto kao prije
    prije = (list(ig.trouglovi), set(ig.potrosene), ig.na_potezu)
    ig.odigraj(((1, 1), (1, 2), (2, 1)))
    ig.vrati_potez()
    assert (ig.trouglovi, ig.potrosene, ig.na_potezu) == prije
    assert set(ig.svi_potezi()) == brzi
    print("vrati_potez vraca isto stanje")

    ig.ispisi()
    print("sve provjere prosle")
