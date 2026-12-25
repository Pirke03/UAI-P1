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

    def u_tekst(self):
        # format: prva linija "m n", onda m linija sa . i x
        tekst = str(self.m) + " " + str(self.n) + "\n"
        for red in range(self.m):
            linija = ""
            for kolona in range(self.n):
                if (red, kolona) in self.izbacene:
                    linija += "x"
                else:
                    linija += "."
            tekst += linija + "\n"
        return tekst

    def snimi_u_fajl(self, ime_fajla):
        f = open(ime_fajla, "w")
        f.write(self.u_tekst())
        f.close()


def tabla_iz_teksta(tekst):
    # obrnuto od u_tekst; baca ValueError ako tekst ne valja (treba serveru, kad korisnik
    # ucita pogresan fajl)
    linije = tekst.strip().split("\n")
    dijelovi = linije[0].split()
    if len(dijelovi) != 2:
        raise ValueError("prva linija mora biti 'm n'")
    m = int(dijelovi[0])
    n = int(dijelovi[1])
    if m < 1 or n < 1 or m > 20 or n > 20:
        raise ValueError("dimenzije moraju biti od 1 do 20")
    if len(linije) < m + 1:
        raise ValueError("fajl ima manje od " + str(m) + " redova table")
    t = Tabla(m, n)
    for red in range(m):
        linija = linije[red + 1].strip()
        if len(linija) < n:
            raise ValueError("red " + str(red + 1) + " je prekratak")
        for kolona in range(n):
            if linija[kolona] == "x":
                t.izbaci_tacku((red, kolona))
            elif linija[kolona] != ".":
                raise ValueError("dozvoljeni znakovi su samo . i x")
    return t


def ucitaj_iz_fajla(ime_fajla):
    f = open(ime_fajla, "r")
    tekst = f.read()
    f.close()
    return tabla_iz_teksta(tekst)


OBLICI = ["pravougaonik", "krug", "romb", "krst"]


def napravi_oblik(m, n, oblik):
    # Ploca drugacijeg oblika = pravougaona tabla s izbacenim tackama van oblika.
    # Udaljenosti racunam od centra table, "normalizovano" da oblik popuni tablu.
    t = Tabla(m, n)
    centar_r = (t.m - 1) / 2
    centar_k = (t.n - 1) / 2
    for (r, k) in t.sve_tacke():
        # dr i dk su od -1 do 1 (rub table)
        dr = (r - centar_r) / max(centar_r, 0.5)
        dk = (k - centar_k) / max(centar_k, 0.5)
        unutra = True
        if oblik == "krug":
            unutra = dr * dr + dk * dk <= 1.05
        elif oblik == "romb":
            unutra = abs(dr) + abs(dk) <= 1.05
        elif oblik == "krst":
            unutra = abs(dr) <= 0.35 or abs(dk) <= 0.35
        if not unutra:
            t.izbaci_tacku((r, k))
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
    assert t3.izbacene == {(0, 0), (2, 3)}

    # neispravan tekst mora dati gresku, ne pogresnu tablu
    for los in ["abc", "2 2\n..", "2 2\n..\n.?", "30 30\n"]:
        try:
            tabla_iz_teksta(los)
            assert False, "trebalo je odbiti: " + los
        except ValueError as greska:
            print("odbijeno:", repr(los), "->", greska)

    for oblik in OBLICI:
        napravi_oblik(9, 11, oblik).ispisi()
