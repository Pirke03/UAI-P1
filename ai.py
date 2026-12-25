# ai.py
# AI igrac za Tribu za sve table do 20x20.
#
# Glavna ideja: pozicija se pamti kao GRAF SLOBODNIH DUZI. Cvorovi su slobodne tacke, a
# dvije tacke su spojene ako duz izmedju njih ne dira nijedan odigrani trougao.
# Trougao abc je dozvoljen potez tacno onda kad su ab, bc i ca u grafu i a, b, c nisu na
# istoj pravoj. Poslije poteza samo izbacim tacke koje je trougao potrosio i duzi koje ga
# diraju - ne racunam sve ispocetka (vidi DNEVNIK, 2026-12-23).
#
# Pretraga: alfa-beta (u obliku "negamax", vidi dolje) s iterativnim produbljivanjem
# i ogranicenim vremenom po potezu. Kad ima previse poteza, AI ne pretrazuje sve, nego
# samo ogranicen skup kandidata.
#
# Pokretanje: python3 ai.py   -> provjere + AI protiv slucajnog

import random
import time
from geometrija import je_trougao, tacke_na_stranicama, duzi_se_sijeku, stranice, okvir

# vrijednost pobjede: mora biti veca od svake procjene (procjena je broj poteza, najvise ~1500)
POBJEDA = 100000
SIGURNO = POBJEDA - 1000   # vrijednost iznad ovoga znaci dokazanu pobjedu


class IstekloVrijeme(Exception):
    # bacam je iz dubine pretrage kad istekne vrijeme za potez
    pass


# ---------------- graf slobodnih duzi ----------------

def duz_dira_trougao(a, b, trougao, okvir_trougla):
    # brza predprovjera okvirom (kao u igra.py), pa tek onda prave provjere presjeka
    if max(a[0], b[0]) < okvir_trougla[0] or min(a[0], b[0]) > okvir_trougla[1]:
        return False
    if max(a[1], b[1]) < okvir_trougla[2] or min(a[1], b[1]) > okvir_trougla[3]:
        return False
    for s in stranice(trougao):
        if duzi_se_sijeku(a, b, s[0], s[1]):
            return True
    return False


def duz_je_korisna(graf, a, b):
    # duz ab je korisna ako postoji c spojen i s a i s b, a da a, b, c nisu na istoj pravoj
    for c in graf[a]:
        if c in graf[b] and je_trougao(a, b, c):
            return True
    return False


def ocisti_graf(graf, provjeri=None):
    # Tacka bez susjeda ne moze biti vrh nijednog trougla, a duz koja nije stranica
    # nijednog trougla nikad nece ni biti (graf se samo smanjuje). Takve izbacujem,
    # da pretraga radi s manjim grafom.
    # "provjeri" su tacke cije duzi treba pogledati (bez toga gledam sve). Kad izbacim duz ab,
    # duzi iz a i iz b su mozda postale beskorisne, pa a i b opet idu na provjeru.
    if provjeri is None:
        provjeri = set(graf.keys())
    while len(provjeri) > 0:
        a = provjeri.pop()
        if a not in graf:
            continue
        for b in list(graf[a]):
            if not duz_je_korisna(graf, a, b):
                graf[a].discard(b)
                graf[b].discard(a)
                provjeri.add(a)
                provjeri.add(b)
        if len(graf[a]) == 0:
            del graf[a]
    return graf


def napravi_graf(igra):
    # graf iz trenutnog stanja igre: rjecnik tacka -> skup tacaka s kojima je spojena
    tacke = igra.slobodne_tacke()
    graf = {}
    for t in tacke:
        graf[t] = set()
    for i in range(len(tacke)):
        for j in range(i + 1, len(tacke)):
            if igra.duz_je_slobodna(tacke[i], tacke[j]):
                graf[tacke[i]].add(tacke[j])
                graf[tacke[j]].add(tacke[i])
    return ocisti_graf(graf)


def graf_poslije_poteza(graf, potez):
    # novi graf (stari ostaje isti, treba roditelju u pretrazi)
    potrosene = set(tacke_na_stranicama(potez[0], potez[1], potez[2]))
    okvir_trougla = okvir(potez)
    novi = {}
    for a in graf:
        if a not in potrosene:
            novi[a] = set()
    pogodjene = set()   # tacke koje su izgubile bar jednu duz (samo njih poslije cistim)
    for a in graf:
        if a in potrosene:
            # sve duzi iz a nestaju, pa njeni susjedi gube duz i moraju na ciscenje
            # (ovo je falilo u prvoj verziji, vidi DNEVNIK 2026-12-24)
            for b in graf[a]:
                if b not in potrosene:
                    pogodjene.add(b)
            continue
        for b in graf[a]:
            # svaku duz gledam jednom (a < b)
            if b <= a:
                continue
            if b in potrosene or duz_dira_trougao(a, b, potez, okvir_trougla):
                pogodjene.add(a)
                if b not in potrosene:
                    pogodjene.add(b)
            else:
                novi[a].add(b)
                novi[b].add(a)
    return ocisti_graf(novi, pogodjene)


def potezi_iz_grafa(graf, najvise=None):
    # Svi trouglovi u grafu (svaki jednom, tacke poredane). Ako je zadano "najvise",
    # staje kad ih nadje toliko + 1 (da se zna da ih je "previse").
    # (ovo je najcesce pozivana funkcija u pretrazi, pa je provjera "nisu na istoj pravoj"
    # napisana direktno - vektorski proizvod kao u geometrija.orijentacija - bez poziva funkcije)
    lista = []
    for a in sorted(graf):
        susjedi_a = graf[a]
        for b in susjedi_a:
            if b <= a:
                continue
            dr1 = b[0] - a[0]
            dk1 = b[1] - a[1]
            for c in susjedi_a & graf[b]:
                if c <= b:
                    continue
                if dr1 * (c[1] - a[1]) - dk1 * (c[0] - a[0]) != 0:
                    lista.append((a, b, c))
                    if najvise is not None and len(lista) > najvise:
                        return lista
    return lista


def povrsina(potez):
    # dvostruka povrsina trougla (vektorski proizvod), samo za redoslijed poteza
    a, b, c = potez
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def kljuc_grafa(graf):
    # Pozicija je potpuno odredjena grafom (oba igraca biraju iz istih poteza),
    # pa graf moze biti kljuc u tabeli vec izracunatih pozicija.
    duzi = []
    for a in graf:
        for b in graf[a]:
            if a < b:
                duzi.append((a, b))
    return frozenset(duzi)


# ---------------- AI igrac ----------------

class AIIgrac:
    # vrijeme = sekundi po potezu (iterativno produbljivanje staje kad istekne)
    # najvise_poteza = ako u poziciji ima vise poteza od ovoga, ne pretrazujem sve (vidi dolje)
    # rad = umjesto vremena, ogranicenje "rada" po potezu: najvise toliko pregledanih duzi.
    #       Vrijeme zavisi od racunara (i od toga sta jos radi), pa partija s istim seedom ne
    #       mora ispasti ista. Broj pregledanih duzi je uvijek isti, pa su eksperimenti s njim
    #       ponovljivi. Broj cvorova nije dobra mjera, jer cvor s velikim grafom traje mnogo
    #       duze od cvora s malim; najvise vremena ode na pravljenje grafa djeteta, a ono
    #       pregleda sve duzi roditelja.
    def __init__(self, vrijeme=0.25, seed=None, najvise_poteza=1500, otvaranje="slucajni", rad=None,
                 redoslijed="povrsina"):
        self.tabla = None
        self.redoslijed = redoslijed
        self.vrijeme = vrijeme
        self.granica_rada = rad
        if rad is None:
            self.ime = "AI(" + str(vrijeme) + " s)"
        else:
            self.ime = "AI(rad " + str(rad) + ")"
        self.rad = 0
        self.najvise_poteza = najvise_poteza
        self.otvaranje = otvaranje
        self.rng = random.Random(seed)
        # graf pamtim izmedju poteza i dopunjavam ga potezima koji su odigrani u medjuvremenu
        self.graf = None
        self.trouglovi = []
        # tabela rijesenih pozicija: kljuc grafa -> True ako igrac na potezu sigurno pobjedjuje
        self.rijesene = {}
        # statistika zadnjeg poteza
        self.cvorovi = 0
        self.dubina = 0
        self.vrijednost = None

    def osvjezi_graf(self, igra):
        # Ako je moj zapamceni graf napravljen za pocetak ove partije, samo dodam nove poteze.
        # Inace (nova partija, vracen potez, ...) pravim graf ispocetka.
        n = len(self.trouglovi)
        if self.graf is not None and igra.trouglovi[:n] == self.trouglovi and igra.tabla is self.tabla:
            for potez in igra.trouglovi[n:]:
                self.graf = graf_poslije_poteza(self.graf, potez)
        else:
            self.graf = napravi_graf(igra)
            self.tabla = igra.tabla
            self.rijesene = {}
        self.trouglovi = list(igra.trouglovi)

    def izaberi_potez(self, igra):
        pocetak = time.time()
        self.cvorovi = 0
        self.rad = 0
        self.dubina = 0
        self.vrijednost = None
        self.osvjezi_graf(igra)
        potezi = potezi_iz_grafa(self.graf, self.najvise_poteza)
        if len(potezi) == 0:
            return None
        if len(potezi) > self.najvise_poteza:
            # Previse poteza za pretragu (na praznoj 20x20 ih ima ~10 miliona).
            return self.potez_otvaranja(potezi)
        self.rng.shuffle(potezi)
        return self.iterativno(potezi, pocetak + self.vrijeme)

    def potez_otvaranja(self, potezi):
        # "mali": najmanji trougao (najmanje potrosenih tacaka), medju jednakima slucajan
        # "slucajni": slucajan potez iz grafa
        # "veliki": od 50 slucajnih poteza onaj s najvecom povrsinom (sijece najvise duzi,
        #           pa se partija brze priblizi kraju, koji AI moze pretraziti)
        if self.otvaranje == "slucajni":
            return self.slucajni_potez()
        if self.otvaranje == "veliki":
            najbolji = None
            for i in range(50):
                potez = self.slucajni_potez()
                if najbolji is None or povrsina(potez) > povrsina(najbolji):
                    najbolji = potez
            return najbolji
        return self.mali_potez()

    def slucajni_potez(self):
        # slucajna duz pa slucajan treci vrh (nije bas jednako vjerovatno za sve poteze)
        tacke = list(self.graf.keys())
        while True:
            a = self.rng.choice(tacke)
            b = self.rng.choice(sorted(self.graf[a]))
            treci = [c for c in sorted(self.graf[a] & self.graf[b]) if je_trougao(a, b, c)]
            if len(treci) > 0:
                c = self.rng.choice(treci)
                return tuple(sorted([a, b, c]))

    def mali_potez(self):
        # trouglovi s vrhovima na susjednim tackama (npr. (0,0),(0,1),(1,0)) trose samo 3 tacke
        kandidati = []
        for a in self.graf:
            for b in self.graf[a]:
                if b <= a or abs(a[0] - b[0]) > 1 or abs(a[1] - b[1]) > 1:
                    continue
                for c in self.graf[a] & self.graf[b]:
                    if c <= b or abs(a[0] - c[0]) > 1 or abs(a[1] - c[1]) > 1:
                        continue
                    if abs(b[0] - c[0]) > 1 or abs(b[1] - c[1]) > 1:
                        continue
                    if je_trougao(a, b, c):
                        kandidati.append((a, b, c))
        if len(kandidati) == 0:
            return self.slucajni_potez()
        kandidati.sort()
        return self.rng.choice(kandidati)

    def iterativno(self, potezi, kraj):
        # Iterativno produbljivanje: pretrazim do dubine 1, pa 2, pa 3... dok ima vremena.
        # Ako vrijeme istekne usred dubine, vazi rezultat zadnje ZAVRSENE dubine.
        # Najbolji potez s prethodne dubine probam prvi, pa alfa-beta vise odsijece.
        najbolji = potezi[0]
        dubina = 1
        while True:
            try:
                vrijednost, potez = self.korijen(potezi, dubina, kraj)
            except IstekloVrijeme:
                break
            najbolji = potez
            self.dubina = dubina
            self.vrijednost = vrijednost
            potezi.remove(potez)
            potezi.insert(0, potez)
            # sigurna pobjeda ili siguran poraz: dublje ne treba
            if abs(vrijednost) >= SIGURNO:
                break
            if dubina > len(potezi) + 1 or dubina >= 50:
                break
            dubina += 1
        return najbolji

    def dijete(self, graf, broj_duzi, potez, kraj):
        # graf poslije poteza + brojanje rada i provjera da li je isteklo vrijeme/rad
        self.rad += broj_duzi
        if self.granica_rada is not None:
            if self.rad > self.granica_rada:
                raise IstekloVrijeme()
        elif time.time() > kraj:
            raise IstekloVrijeme()
        return graf_poslije_poteza(graf, potez)

    def korijen(self, potezi, dubina, kraj):
        alfa = -10 * POBJEDA
        najbolji = None
        broj_duzi = len(kljuc_grafa(self.graf))
        for potez in potezi:
            dijete = self.dijete(self.graf, broj_duzi, potez, kraj)
            v = -self.negamax(dijete, dubina - 1, -10 * POBJEDA, -alfa, kraj)
            if najbolji is None or v > alfa:
                alfa = v
                najbolji = potez
        return alfa, najbolji

    def negamax(self, graf, dubina, alfa, beta, kraj):
        # Negamax je isti minimax kao u minimax.py, samo zapisan krace: vrijednost je uvijek
        # iz ugla igraca NA POTEZU. Vrijednost za mene = -(vrijednost za protivnika), pa
        # umjesto dvije grane (max i min) imam jednu. Alfa i beta se zamijene i promijene znak.
        self.cvorovi += 1

        kljuc = None
        if len(graf) <= 60:
            # za manje grafove pamtim pozicije za koje se zna ko pobjedjuje
            kljuc = kljuc_grafa(graf)
            if kljuc in self.rijesene:
                if self.rijesene[kljuc]:
                    return POBJEDA
                return -POBJEDA

        potezi = potezi_iz_grafa(graf, self.najvise_poteza)
        if len(potezi) == 0:
            return -POBJEDA - dubina   # nemam poteza, gubim (sto kasnije to bolje)
        if len(potezi) == 1:
            return POBJEDA + dubina    # jedini potez sigurno pobjedjuje (vidi minimax.py)
        if dubina == 0:
            # procjena "mobilnost" iz minimax.py: broj mojih mogucih poteza
            return len(potezi)

        if self.redoslijed == "povrsina":
            # veliki trouglovi prvo: oni sijeku najvise duzi, pa najprije ostave protivnika
            # bez poteza (ili s malo poteza), a dobar potez prvi = vise odsijecanja
            potezi.sort(key=povrsina, reverse=True)

        najbolja = -10 * POBJEDA
        prekinuto = False
        broj_duzi = 0
        for a in graf:
            broj_duzi += len(graf[a])
        broj_duzi = broj_duzi // 2
        for potez in potezi:
            v = -self.negamax(self.dijete(graf, broj_duzi, potez, kraj), dubina - 1, -beta, -alfa, kraj)
            if v > najbolja:
                najbolja = v
            if najbolja > alfa:
                alfa = najbolja
            if alfa >= beta:
                prekinuto = True
                break
        if kljuc is not None:
            # Pamtim samo sigurne rezultate (pobjeda/poraz), oni ne zavise od dubine.
            # Nadjena pobjeda je stvarna pobjeda i kad je alfa-beta prekinuo petlju.
            # Poraz je siguran samo ako su pogledani SVI potezi i svi gube.
            if najbolja >= SIGURNO:
                self.rijesene[kljuc] = True
            elif najbolja <= -SIGURNO and not prekinuto:
                self.rijesene[kljuc] = False
        return najbolja


if __name__ == "__main__":
    from tabla import Tabla
    from igra import Igra
    from igraci import SlucajniIgrac, odigraj_partiju

    # 1) potezi iz grafa moraju biti isti kao potezi koje daje igra.py, i poslije poteza
    for seed in range(5):
        ig = Igra(Tabla(6, 7))
        sl = SlucajniIgrac(seed)
        graf = napravi_graf(ig)
        while not ig.je_kraj():
            assert set(potezi_iz_grafa(graf)) == set(ig.svi_potezi())
            # graf dopunjavan potez po potez mora biti isti kao graf napravljen ispocetka
            assert graf == napravi_graf(ig)
            potez = sl.izaberi_potez(ig)
            ig.odigraj(potez)
            graf = graf_poslije_poteza(graf, potez)
        assert potezi_iz_grafa(graf) == []
    print("graf daje iste poteze kao igra.py i isti je kao graf napravljen ispocetka")

    # 2) ista seed -> ista partija
    # (s ogranicenjem rada; s ogranicenjem vremena partija moze ispasti drugacija)
    a = odigraj_partiju(Tabla(8, 8), AIIgrac(seed=3, rad=200000), SlucajniIgrac(4))
    b = odigraj_partiju(Tabla(8, 8), AIIgrac(seed=3, rad=200000), SlucajniIgrac(4))
    assert a.trouglovi == b.trouglovi
    print("isti seed -> ista partija")

    # 3) AI ne smije promijeniti stanje igre
    ig = Igra(Tabla(5, 5))
    ig.odigraj(((0, 0), (0, 1), (1, 0)))
    prije = (list(ig.trouglovi), set(ig.potrosene), ig.na_potezu)
    AIIgrac(seed=1, rad=100000).izaberi_potez(ig)
    assert (ig.trouglovi, ig.potrosene, ig.na_potezu) == prije
    print("AI ne mijenja stanje igre")

    # 4) kratka provjera protiv slucajnog (pravi eksperiment je eksperiment_5_1.py)
    for (m, n, partija) in [(6, 6, 10), (10, 10, 4)]:
        pobjede = 0
        pocetak = time.time()
        for i in range(partija):
            if i % 2 == 0:
                if odigraj_partiju(Tabla(m, n), AIIgrac(seed=i, rad=300000), SlucajniIgrac(100 + i)).pobjednik() == 1:
                    pobjede += 1
            else:
                if odigraj_partiju(Tabla(m, n), SlucajniIgrac(100 + i), AIIgrac(seed=i, rad=300000)).pobjednik() == 2:
                    pobjede += 1
        print(str(m) + "x" + str(n), "AI protiv slucajnog:", pobjede, "od", partija,
              "| vrijeme", round(time.time() - pocetak, 1), "s")
