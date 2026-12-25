# minimax.py
# AI igrac za Tribu: minimax s alfa-beta odsijecanjem do zadate dubine + procjena pozicije.
# (alfa-beta se moze iskljuciti, da se uporedi broj cvorova)
# Pokretanje: python3 minimax.py   -> provjere + minimax protiv slucajnog igraca

import random
from geometrija import tacke_na_stranicama

# vrijednost pobjede; mora biti veca od svake procjene da pobjeda uvijek bude bolja od "dobre pozicije"
POBJEDA = 1000


def procjena_mobilnost(igra, ja, potezi):
    # Sto manje poteza ostane protivniku, to bolje za mene (manje izbora = blize kraju za njega).
    # Vrijednost je iz ugla igraca "ja".
    broj = len(potezi)
    if igra.na_potezu == ja:
        return broj
    return -broj


def procjena_paritet(igra, ja, potezi):
    # Gruba procjena koliko je poteza jos ostalo do kraja: svaki trougao potrosi bar 3
    # slobodne tacke, pa vise od (slobodne // 3) poteza ne moze biti. Ako je taj broj neparan,
    # igrac na potezu bi odigrao zadnji potez i pobijedio. Ovo je samo gruba gornja granica,
    # jer stranice trouglova trose i tacke izmedju vrhova.
    ostalo = len(igra.slobodne_tacke()) // 3
    if ostalo % 2 == 1:
        vrijednost = 1      # dobro za igraca na potezu
    else:
        vrijednost = -1
    if igra.na_potezu != ja:
        vrijednost = -vrijednost
    return vrijednost


PROCJENE = {"mobilnost": procjena_mobilnost, "paritet": procjena_paritet}


def broj_potrosenih(potez):
    # koliko tacaka mreze potez potrosi (vrhovi + tacke na stranicama); treba za redoslijed poteza
    return len(tacke_na_stranicama(potez[0], potez[1], potez[2]))


class MinimaxIgrac:
    # alfa_beta=False je obicni minimax (ostavljen zbog poredjenja broja cvorova)
    # redoslijed: "slucajni" (samo promijesani potezi), "veliki" (prvo potezi koji trose
    # najvise tacaka) ili "mali" (prvo potezi koji trose najmanje tacaka)
    def __init__(self, dubina=2, procjena="mobilnost", seed=None, alfa_beta=True, redoslijed="veliki"):
        self.ime = "minimax(" + str(dubina) + ", " + procjena + ")"
        self.dubina = dubina
        self.procjena = PROCJENE[procjena]
        self.alfa_beta = alfa_beta
        self.redoslijed = redoslijed
        # seed: kad je vise poteza jednako dobro, biram slucajno medju njima,
        # da AI ne igra uvijek isto, a da partija ipak bude ponovljiva
        self.rng = random.Random(seed)
        self.cvorovi = 0   # broj posjecenih cvorova u zadnjem pozivu
        self.zadnja_vrijednost = None   # vrijednost izabranog poteza (za testove)

    def poredaj(self, potezi):
        # Alfa-beta odsijece vise ako se dobar potez proba prvi.
        # Prvo promijesam (slucajnost medju jednakim potezima), pa sortiram;
        # sort u Pythonu je stabilan, pa jednaki potezi ostaju u slucajnom redu.
        self.rng.shuffle(potezi)
        if self.redoslijed == "veliki":
            potezi.sort(key=broj_potrosenih, reverse=True)
        elif self.redoslijed == "mali":
            potezi.sort(key=broj_potrosenih)

    def izaberi_potez(self, igra):
        ja = igra.na_potezu
        self.cvorovi = 0
        potezi = igra.svi_potezi()
        if len(potezi) == 0:
            return None
        self.poredaj(potezi)
        najbolji = None
        alfa = -10 * POBJEDA
        beta = 10 * POBJEDA
        for potez in potezi:
            igra.odigraj(potez)
            vrijednost = self.minimax(igra, self.dubina - 1, ja, alfa, beta)
            igra.vrati_potez()
            # strogo vece: od jednako dobrih ostaje prvi (a red je slucajan)
            if najbolji is None or vrijednost > alfa:
                alfa = vrijednost
                najbolji = potez
        self.zadnja_vrijednost = alfa
        return najbolji

    def minimax(self, igra, dubina, ja, alfa, beta):
        # Vraca vrijednost pozicije iz ugla igraca "ja".
        # "dubina" je koliko jos poteza smijem gledati unaprijed.
        # alfa = najbolje sto ja sigurno mogu dobiti (na putu do ovog cvora),
        # beta = najbolje sto protivnik sigurno moze dobiti (najmanja vrijednost za mene).
        # Kad alfa >= beta, ostatak poteza u ovom cvoru ne moze promijeniti rezultat.
        self.cvorovi += 1
        # Probao sam da dijete ne generise poteze ispocetka, nego da filtrira roditeljevu listu
        # (ostaju potezi koji ne diraju novi trougao), ali je to bilo sporije: generator
        # provjerava parove tacaka (uz pamcenje), a filtriranje svaki potez posebno (vidi DNEVNIK).
        potezi = igra.svi_potezi()

        if len(potezi) == 0:
            # igrac na potezu nema poteza i gubi. "+ dubina": brza pobjeda je bolja od spore,
            # a spor poraz je bolji od brzog (mozda protivnik pogrijesi)
            if igra.na_potezu == ja:
                return -POBJEDA - dubina
            return POBJEDA + dubina

        if len(potezi) == 1:
            # Ako postoji samo jedan potez, igrac na potezu sigurno pobjedjuje: poslije poteza
            # moguci potezi su podskup dosadasnjih bez odigranog, dakle nema ih.
            if igra.na_potezu == ja:
                return POBJEDA + dubina - 1
            return -POBJEDA - dubina + 1

        if dubina == 0:
            return self.procjena(igra, ja, potezi)

        if self.redoslijed != "slucajni":
            self.poredaj(potezi)

        if igra.na_potezu == ja:
            # moj potez: biram najvecu vrijednost
            najbolja = -10 * POBJEDA
            for potez in potezi:
                igra.odigraj(potez)
                v = self.minimax(igra, dubina - 1, ja, alfa, beta)
                igra.vrati_potez()
                if v > najbolja:
                    najbolja = v
                if self.alfa_beta:
                    if najbolja > alfa:
                        alfa = najbolja
                    if alfa >= beta:
                        break   # protivnik do ovoga nikad nece pustiti
            return najbolja
        else:
            # protivnikov potez: pretpostavljam da bira najgore po mene (najmanju vrijednost)
            najgora = 10 * POBJEDA
            for potez in potezi:
                igra.odigraj(potez)
                v = self.minimax(igra, dubina - 1, ja, alfa, beta)
                igra.vrati_potez()
                if v < najgora:
                    najgora = v
                if self.alfa_beta:
                    if najgora < beta:
                        beta = najgora
                    if alfa >= beta:
                        break   # ja do ovoga nikad necu pustiti
            return najgora


if __name__ == "__main__":
    import time
    from tabla import Tabla
    from igra import Igra
    from igraci import SlucajniIgrac, odigraj_partiju

    # 1) jedini potez koji odmah pobjedjuje mora biti izabran:
    # na 2x2 svaki prvi potez pobjedjuje (poslije njega nema poteza)
    ig = Igra(Tabla(2, 2))
    potez = MinimaxIgrac(1, seed=0).izaberi_potez(ig)
    ig.odigraj(potez)
    assert ig.je_kraj() and ig.pobjednik() == 1
    print("2x2: minimax odmah pobjedjuje")

    # 2) minimax ne smije promijeniti stanje igre (sve sto odigra mora i vratiti)
    ig = Igra(Tabla(4, 4))
    ig.odigraj(((0, 0), (0, 1), (1, 0)))
    prije = (list(ig.trouglovi), set(ig.potrosene), ig.na_potezu)
    MinimaxIgrac(2, seed=0).izaberi_potez(ig)
    assert (ig.trouglovi, ig.potrosene, ig.na_potezu) == prije
    print("minimax ne mijenja stanje igre")

    # 3) ista seed -> isti potez
    a = MinimaxIgrac(1, seed=5).izaberi_potez(Igra(Tabla(4, 4)))
    b = MinimaxIgrac(1, seed=5).izaberi_potez(Igra(Tabla(4, 4)))
    assert a == b
    print("isti seed -> isti potez")

    # 4) alfa-beta mora dati istu vrijednost kao obicni minimax, uz manje cvorova
    ig = Igra(Tabla(4, 4))
    ig.odigraj(((0, 0), (1, 2), (3, 1)))
    obicni = MinimaxIgrac(3, seed=1, alfa_beta=False, redoslijed="slucajni")
    obicni.izaberi_potez(ig)
    for redoslijed in ["slucajni", "veliki", "mali"]:
        ab = MinimaxIgrac(3, seed=1, alfa_beta=True, redoslijed=redoslijed)
        ab.izaberi_potez(ig)
        assert ab.zadnja_vrijednost == obicni.zadnja_vrijednost
        print("4x4 dubina 3, redoslijed", redoslijed + ": cvorovi bez odsijecanja", obicni.cvorovi,
              "| s alfa-beta", ab.cvorovi)

    # 5) minimax protiv slucajnog i dvije procjene jedna protiv druge
    # (pola partija prvi igra jedan, pola drugi; vraca broj pobjeda prvog navedenog)
    def mec(m, n, napravi_a, napravi_b, partija):
        pobjede_a = 0
        for i in range(partija):
            a = napravi_a(i)
            b = napravi_b(i)
            if i % 2 == 0:
                if odigraj_partiju(Tabla(m, n), a, b).pobjednik() == 1:
                    pobjede_a += 1
            else:
                if odigraj_partiju(Tabla(m, n), b, a).pobjednik() == 2:
                    pobjede_a += 1
        return pobjede_a

    for (m, n, dubina, partija) in [(3, 4, 2, 20), (4, 4, 1, 20), (5, 5, 1, 20)]:
        for ime in ["mobilnost", "paritet"]:
            pocetak = time.time()
            p = mec(m, n, lambda i: MinimaxIgrac(dubina, ime, seed=i),
                    lambda i: SlucajniIgrac(seed=100 + i), partija)
            print(str(m) + "x" + str(n), "dubina", dubina, ime, "protiv slucajnog:",
                  p, "od", partija, "| vrijeme", round(time.time() - pocetak, 1), "s")

    p = mec(4, 4, lambda i: MinimaxIgrac(1, "mobilnost", seed=i),
            lambda i: MinimaxIgrac(1, "paritet", seed=500 + i), 40)
    print("4x4 dubina 1, mobilnost protiv pariteta:", p, "od 40")
    print("sve provjere prosle")
