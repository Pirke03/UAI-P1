# tabla.py
# Ovdje je klasa Tabla koja cuva mrezu tacaka za igru Triba.
# Tacka je par (red, kolona), red ide od 0 do m-1, kolona od 0 do n-1.


class Tabla:
    def __init__(self, m, n):
        # m = broj redova, n = broj kolona
        if m < 1 or n < 1:
            print("Greska: dimenzije moraju biti bar 1")
            m = 1
            n = 1
        if m > 20 or n > 20:
            print("Upozorenje: tabla je veca od 20x20, smanjujem na 20")
            m = min(m, 20)
            n = min(n, 20)
        self.m = m
        self.n = n
        # tacke koje su izbacene (posebne ploce) - ne mogu biti vrh trougla
        self.izbacene = set()

    def je_na_tabli(self, tacka):
        # provjerava da li je tacka unutar granica table
        red = tacka[0]
        kolona = tacka[1]
        if red < 0 or red >= self.m:
            return False
        if kolona < 0 or kolona >= self.n:
            return False
        return True

    def izbaci_tacku(self, tacka):
        if self.je_na_tabli(tacka):
            self.izbacene.add(tacka)
        else:
            print("Tacka", tacka, "nije na tabli!")

    def vrati_tacku(self, tacka):
        # ako se predomislimo pa hocemo vratiti izbacenu tacku
        if tacka in self.izbacene:
            self.izbacene.remove(tacka)

    def sve_tacke(self):
        # vraca listu svih tacaka table (i izbacenih)
        lista = []
        for red in range(self.m):
            for kolona in range(self.n):
                lista.append((red, kolona))
        return lista

    def slobodne_tacke(self):
        # tacke koje nisu izbacene
        lista = []
        for t in self.sve_tacke():
            if t not in self.izbacene:
                lista.append(t)
        return lista

    def ispisi(self):
        # ispis u konzoli: . je obicna tacka, x je izbacena
        print("Tabla", self.m, "x", self.n)
        # brojevi kolona na vrhu
        zaglavlje = "   "
        for kolona in range(self.n):
            zaglavlje += str(kolona % 10) + " "
        print(zaglavlje)
        for red in range(self.m):
            linija = str(red).rjust(2) + " "
            for kolona in range(self.n):
                if (red, kolona) in self.izbacene:
                    linija += "x "
                else:
                    linija += ". "
            print(linija)

    def snimi_u_fajl(self, ime_fajla):
        # format: prva linija "m n", onda m linija sa . i x
        f = open(ime_fajla, "w")
        f.write(str(self.m) + " " + str(self.n) + "\n")
        for red in range(self.m):
            linija = ""
            for kolona in range(self.n):
                if (red, kolona) in self.izbacene:
                    linija += "x"
                else:
                    linija += "."
            f.write(linija + "\n")
        f.close()


def ucitaj_iz_fajla(ime_fajla):
    f = open(ime_fajla, "r")
    linije = f.read().split("\n")
    f.close()
    dijelovi = linije[0].split()
    m = int(dijelovi[0])
    n = int(dijelovi[1])
    t = Tabla(m, n)
    for red in range(m):
        linija = linije[red + 1]
        for kolona in range(n):
            if linija[kolona] == "x":
                t.izbaci_tacku((red, kolona))
    return t


# testiranje (pokrece se samo kad se pokrene ovaj fajl direktno)
if __name__ == "__main__":
    t = Tabla(6, 6)
    t.ispisi()
    print("broj tacaka:", len(t.sve_tacke()))

    t2 = Tabla(5, 8)
    t2.izbaci_tacku((2, 3))
    t2.izbaci_tacku((0, 0))
    t2.izbaci_tacku((10, 10))  # ovo treba ispisati gresku
    t2.ispisi()
    print("slobodnih tacaka:", len(t2.slobodne_tacke()))

    t2.snimi_u_fajl("ploce/test_ploca.txt")
    t3 = ucitaj_iz_fajla("ploce/test_ploca.txt")
    print("ucitana iz fajla:")
    t3.ispisi()
