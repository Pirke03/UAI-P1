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
    print("sve provjere prosle")
