# geometrija.py
# Pomocne geometrijske funkcije za igru Triba.
# Tacka je par (red, kolona), kao u tabla.py. Sve koordinate su cijeli brojevi,
# pa sve racunam bez decimalnih brojeva (nema gresaka zaokruzivanja).

from math import gcd


def orijentacija(a, b, c):
    # Vektorski proizvod vektora (b - a) i (c - a).
    # > 0  -> c je s jedne strane prave ab (skretanje u jednu stranu)
    # < 0  -> c je s druge strane
    # = 0  -> a, b i c leze na istoj pravoj
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def su_kolinearne(a, b, c):
    # tri tacke su kolinearne ako je orijentacija 0
    return orijentacija(a, b, c) == 0


def je_trougao(a, b, c):
    # tri tacke cine trougao ako su razlicite i nisu na istoj pravoj
    # (ako su dvije iste, orijentacija je takodje 0, pa je to vec pokriveno)
    return not su_kolinearne(a, b, c)


def tacka_na_duzi(t, a, b):
    # Da li tacka t lezi na duzi ab (ukljucujuci krajeve)?
    # Mora biti na pravoj ab i unutar pravougaonika koji odredjuju a i b.
    if orijentacija(a, b, t) != 0:
        return False
    if t[0] < min(a[0], b[0]) or t[0] > max(a[0], b[0]):
        return False
    if t[1] < min(a[1], b[1]) or t[1] > max(a[1], b[1]):
        return False
    return True


def tacke_mreze_na_duzi(a, b):
    # Vraca listu svih tacaka mreze na duzi ab, ukljucujuci a i b.
    # Ideja: pomjeraj od a do b je (dr, dk). Ako je g = nzd(|dr|, |dk|),
    # onda je najmanji cjelobrojni korak (dr/g, dk/g), i na duzi ima tacno g+1 tacaka.
    # Primjer: od (0,0) do (4,6): g = 2, korak (2,3), tacke (0,0), (2,3), (4,6).
    dr = b[0] - a[0]
    dk = b[1] - a[1]
    g = gcd(abs(dr), abs(dk))
    if g == 0:
        # a i b su ista tacka
        return [a]
    korak_r = dr // g
    korak_k = dk // g
    lista = []
    for i in range(g + 1):
        lista.append((a[0] + i * korak_r, a[1] + i * korak_k))
    return lista


def unutrasnje_tacke_duzi(a, b):
    # tacke mreze na duzi ab bez krajeva a i b
    # (to su tacke preko kojih stranica "prelazi" i koje se poslije ne mogu koristiti)
    return tacke_mreze_na_duzi(a, b)[1:-1]


def tacke_na_stranicama(a, b, c):
    # sve tacke mreze na obodu trougla abc (vrhovi + tacke na stranicama), bez ponavljanja
    skup = set()
    for t in tacke_mreze_na_duzi(a, b):
        skup.add(t)
    for t in tacke_mreze_na_duzi(b, c):
        skup.add(t)
    for t in tacke_mreze_na_duzi(c, a):
        skup.add(t)
    return skup


def suprotni_znakovi(x, y):
    # da li je jedan broj strogo pozitivan, a drugi strogo negativan
    return (x > 0 and y < 0) or (x < 0 and y > 0)


def duzi_se_sijeku(a, b, c, d):
    # Da li duzi ab i cd imaju bar jednu zajednicku tacku?
    # Racuna se i dodir (kraj jedne lezi na drugoj) i preklapanje na istoj pravoj,
    # jer po pravilima ni to nije dozvoljeno.
    o1 = orijentacija(a, b, c)
    o2 = orijentacija(a, b, d)
    o3 = orijentacija(c, d, a)
    o4 = orijentacija(c, d, b)

    # 1) pravi presjek: c i d su s razlicitih strana prave ab, a a i b s razlicitih strana prave cd
    if suprotni_znakovi(o1, o2) and suprotni_znakovi(o3, o4):
        return True

    # 2) posebni slucajevi: neki kraj lezi na drugoj duzi
    #    (ovo pokriva i dodir u vrhu i preklapanje dvije duzi na istoj pravoj)
    if o1 == 0 and tacka_na_duzi(c, a, b):
        return True
    if o2 == 0 and tacka_na_duzi(d, a, b):
        return True
    if o3 == 0 and tacka_na_duzi(a, c, d):
        return True
    if o4 == 0 and tacka_na_duzi(b, c, d):
        return True
    return False


def stranice(trougao):
    # trougao je trojka tacaka (a, b, c), vraca listu od 3 stranice (parovi tacaka)
    a = trougao[0]
    b = trougao[1]
    c = trougao[2]
    return [(a, b), (b, c), (c, a)]


def okvir(tacke):
    # najmanji pravougaonik (sa stranicama paralelnim osama) koji sadrzi sve tacke:
    # (min red, max red, min kolona, max kolona)
    redovi = [t[0] for t in tacke]
    kolone = [t[1] for t in tacke]
    return (min(redovi), max(redovi), min(kolone), max(kolone))


def okviri_se_preklapaju(o1, o2):
    # Ako se okviri ne preklapaju (ni ne dodiruju), ni likovi u njima nemaju zajednicku tacku.
    # Ovo je brza predprovjera prije skupljeg racunanja presjeka.
    if o1[1] < o2[0] or o2[1] < o1[0]:
        return False
    if o1[3] < o2[2] or o2[3] < o1[2]:
        return False
    return True


def trouglovi_se_dodiruju(t1, t2):
    # Dva trougla se dodiruju (ili sijeku) ako neka stranica jednog ima zajednicku
    # tacku s nekom stranicom drugog. Trougao potpuno unutar drugog (bez dodira)
    # NIJE dodir - to pravila dozvoljavaju.
    if not okviri_se_preklapaju(okvir(t1), okvir(t2)):
        return False
    for s1 in stranice(t1):
        for s2 in stranice(t2):
            if duzi_se_sijeku(s1[0], s1[1], s2[0], s2[1]):
                return True
    return False


# testiranje (pokrece se samo kad se pokrene ovaj fajl direktno)
if __name__ == "__main__":
    # kolinearnost
    assert su_kolinearne((0, 0), (1, 1), (2, 2))
    assert su_kolinearne((0, 0), (0, 3), (0, 7))
    assert not su_kolinearne((0, 0), (1, 0), (0, 1))
    assert not je_trougao((0, 0), (0, 0), (1, 1))  # dvije iste tacke
    assert je_trougao((0, 0), (2, 1), (1, 3))
    print("kolinearnost: OK")

    # tacka na duzi
    assert tacka_na_duzi((1, 1), (0, 0), (2, 2))
    assert tacka_na_duzi((0, 0), (0, 0), (2, 2))  # kraj se racuna
    assert not tacka_na_duzi((3, 3), (0, 0), (2, 2))  # na pravoj, ali van duzi
    assert not tacka_na_duzi((1, 0), (0, 0), (2, 2))
    print("tacka na duzi: OK")

    # tacke mreze na duzi
    assert tacke_mreze_na_duzi((0, 0), (4, 6)) == [(0, 0), (2, 3), (4, 6)]
    assert tacke_mreze_na_duzi((0, 0), (0, 3)) == [(0, 0), (0, 1), (0, 2), (0, 3)]
    assert tacke_mreze_na_duzi((0, 0), (2, 3)) == [(0, 0), (2, 3)]  # nzd = 1
    assert tacke_mreze_na_duzi((5, 5), (1, 1)) == [(5, 5), (4, 4), (3, 3), (2, 2), (1, 1)]
    assert unutrasnje_tacke_duzi((0, 0), (0, 3)) == [(0, 1), (0, 2)]
    assert unutrasnje_tacke_duzi((0, 0), (1, 2)) == []
    print("tacke mreze na duzi: OK")

    # poredjenje s "glupom" provjerom: prodji kroz sve tacke 8x8 i pitaj tacka_na_duzi
    for a in [(0, 0), (3, 1), (7, 7)]:
        for b in [(6, 4), (0, 7), (7, 1), (3, 1)]:
            spora = []
            for r in range(8):
                for k in range(8):
                    if tacka_na_duzi((r, k), a, b):
                        spora.append((r, k))
            assert sorted(spora) == sorted(tacke_mreze_na_duzi(a, b))
    print("poredjenje sa sporom provjerom: OK")

    # obod trougla
    obod = tacke_na_stranicama((0, 0), (0, 4), (2, 0))
    print("tacke na obodu trougla (0,0),(0,4),(2,0):", sorted(obod))
    assert len(obod) == 8
    print("obod trougla: OK")

    # presjek duzi - rucno napravljeni slucajevi
    assert duzi_se_sijeku((0, 0), (2, 2), (0, 2), (2, 0))      # klasicni "X"
    assert not duzi_se_sijeku((0, 0), (0, 2), (1, 0), (1, 2))  # paralelne
    assert duzi_se_sijeku((0, 0), (0, 2), (0, 2), (3, 5))      # zajednicki kraj
    assert duzi_se_sijeku((0, 0), (0, 4), (0, 2), (3, 2))      # kraj jedne na sredini druge
    assert duzi_se_sijeku((0, 0), (0, 4), (0, 3), (0, 6))      # preklapanje na istoj pravoj
    assert not duzi_se_sijeku((0, 0), (0, 2), (0, 3), (0, 6))  # ista prava, ali razmak
    assert not duzi_se_sijeku((0, 0), (2, 2), (3, 3), (5, 0))  # (3,3) je na pravoj, ali van duzi
    assert duzi_se_sijeku((0, 0), (2, 1), (2, 0), (0, 1))      # presjek u tacki (1, 0.5) koja nije tacka mreze
    print("presjek duzi (rucni slucajevi): OK")

    # Poredjenje s drugim nacinom racunanja: preko razlomaka (Fraction).
    # Za duzi koje nisu paralelne rijesim sistem a + t*(b-a) = c + u*(d-c)
    # i duzi se sijeku ako su t i u izmedju 0 i 1.
    import random
    from fractions import Fraction
    random.seed(3)
    provjereno = 0
    for i in range(5000):
        a = (random.randint(0, 5), random.randint(0, 5))
        b = (random.randint(0, 5), random.randint(0, 5))
        c = (random.randint(0, 5), random.randint(0, 5))
        d = (random.randint(0, 5), random.randint(0, 5))
        # simetrija: redoslijed duzi i krajeva ne smije mijenjati odgovor
        r = duzi_se_sijeku(a, b, c, d)
        assert r == duzi_se_sijeku(c, d, a, b) == duzi_se_sijeku(b, a, d, c)
        v = (b[0] - a[0], b[1] - a[1])
        w = (d[0] - c[0], d[1] - c[1])
        nazivnik = v[0] * w[1] - v[1] * w[0]
        if nazivnik == 0:
            continue  # paralelne (ili tacka) - to su pokrili rucni slucajevi
        ca = (c[0] - a[0], c[1] - a[1])
        t = Fraction(ca[0] * w[1] - ca[1] * w[0], nazivnik)
        u = Fraction(ca[0] * v[1] - ca[1] * v[0], nazivnik)
        ocekivano = 0 <= t <= 1 and 0 <= u <= 1
        assert r == ocekivano, (a, b, c, d)
        provjereno += 1
    print("presjek duzi (poredjenje s razlomcima,", provjereno, "parova): OK")

    # dodir trouglova
    veliki = ((0, 0), (0, 8), (8, 0))
    mali_unutra = ((1, 1), (1, 3), (3, 1))   # potpuno unutra, ne dodiruje
    assert not trouglovi_se_dodiruju(veliki, mali_unutra)
    assert not trouglovi_se_dodiruju(mali_unutra, veliki)
    assert trouglovi_se_dodiruju(veliki, ((0, 0), (5, 5), (6, 7)))   # zajednicki vrh
    assert trouglovi_se_dodiruju(veliki, ((4, 4), (6, 6), (7, 5)))   # vrh na stranici (4,4)
    assert trouglovi_se_dodiruju(veliki, ((2, 2), (9, 9), (9, 2)))   # stranice se sijeku
    assert not trouglovi_se_dodiruju(veliki, ((6, 6), (9, 9), (9, 6)))  # odvojeni
    print("dodir trouglova: OK")
    print("sve provjere prosle")
