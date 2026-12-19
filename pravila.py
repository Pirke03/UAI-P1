# pravila.py
# Provjera da li je potez (trougao) dozvoljen u igri Triba.
# Potez je trojka tacaka (a, b, c). "trouglovi" je lista do sada odigranih trouglova.

from geometrija import je_trougao, tacke_na_stranicama, trouglovi_se_dodiruju


def potrosene_tacke(trouglovi):
    # Tacke koje se vise ne mogu koristiti kao vrh: vrhovi postojecih trouglova
    # i sve tacke mreze preko kojih prolaze njihove stranice.
    skup = set()
    for t in trouglovi:
        for tacka in tacke_na_stranicama(t[0], t[1], t[2]):
            skup.add(tacka)
    return skup


def provjeri_potez(tabla, trouglovi, potez, potrosene=None):
    # Vraca par (True, "") ako je potez dozvoljen,
    # a (False, razlog) ako nije. Razlog ce trebati u GUI-ju da kazemo igracu sta ne valja.
    # "potrosene" se moze proslijediti gotovo (klasa Igra ih cuva), da se ne racunaju svaki put.
    if len(potez) != 3:
        return (False, "potez mora imati tacno 3 tacke")

    if potrosene is None:
        potrosene = potrosene_tacke(trouglovi)
    for tacka in potez:
        if not tabla.je_na_tabli(tacka):
            return (False, "tacka " + str(tacka) + " nije na tabli")
        if tacka in tabla.izbacene:
            return (False, "tacka " + str(tacka) + " je izbacena")
        if tacka in potrosene:
            return (False, "tacka " + str(tacka) + " je vec iskoristena")

    if not je_trougao(potez[0], potez[1], potez[2]):
        return (False, "tacke su na istoj pravoj (ili se ponavljaju)")

    # stranice novog trougla ne smiju imati zajednicku tacku ni s jednim starim trouglom
    for i in range(len(trouglovi)):
        if trouglovi_se_dodiruju(potez, trouglovi[i]):
            return (False, "trougao sijece ili dodiruje trougao broj " + str(i + 1))

    return (True, "")


def je_dozvoljen_potez(tabla, trouglovi, potez):
    # kraca verzija kad nas zanima samo da/ne
    rezultat = provjeri_potez(tabla, trouglovi, potez)
    return rezultat[0]


# testiranje (pokrece se samo kad se pokrene ovaj fajl direktno)
if __name__ == "__main__":
    from tabla import Tabla

    t = Tabla(6, 6)
    trouglovi = []

    # prvi potez: veliki trougao preko pola table
    prvi = ((0, 0), (0, 4), (4, 0))
    print("prvi potez:", provjeri_potez(t, trouglovi, prvi))
    assert je_dozvoljen_potez(t, trouglovi, prvi)
    trouglovi.append(prvi)

    pot = potrosene_tacke(trouglovi)
    print("potrosene tacke:", sorted(pot))
    assert (0, 2) in pot       # na stranici (0,0)-(0,4)
    assert (2, 2) in pot       # na stranici (0,4)-(4,0)
    assert (1, 1) not in pot   # unutra, ali nije na stranici

    # mali trougao unutar velikog, bez dodira -> dozvoljeno
    assert je_dozvoljen_potez(t, trouglovi, ((1, 1), (1, 2), (2, 1)))
    # zajednicki vrh -> nije dozvoljeno
    print("zajednicki vrh:", provjeri_potez(t, trouglovi, ((0, 0), (5, 5), (5, 3))))
    assert not je_dozvoljen_potez(t, trouglovi, ((0, 0), (5, 5), (5, 3)))
    # vrh na stranici postojeceg -> nije dozvoljeno
    assert not je_dozvoljen_potez(t, trouglovi, ((2, 2), (5, 5), (5, 3)))
    # stranica sijece postojeci trougao -> nije dozvoljeno
    print("sjecenje:", provjeri_potez(t, trouglovi, ((1, 1), (5, 5), (5, 3))))
    assert not je_dozvoljen_potez(t, trouglovi, ((1, 1), (5, 5), (5, 3)))
    # kolinearne tacke -> nije dozvoljeno
    assert not je_dozvoljen_potez(t, trouglovi, ((5, 0), (5, 2), (5, 5)))
    # tacka van table -> nije dozvoljeno
    assert not je_dozvoljen_potez(t, trouglovi, ((5, 5), (5, 3), (6, 6)))
    # odvojen trougao u donjem desnom uglu -> dozvoljeno
    assert je_dozvoljen_potez(t, trouglovi, ((5, 5), (5, 3), (3, 5)))

    # posebna ploca: izbacena tacka ne moze biti vrh, ali stranica smije preko nje
    t2 = Tabla(6, 6)
    t2.izbaci_tacku((0, 2))
    assert not je_dozvoljen_potez(t2, [], ((0, 2), (3, 3), (5, 0)))
    assert je_dozvoljen_potez(t2, [], ((0, 0), (0, 4), (4, 0)))  # stranica prolazi preko (0,2)
    print("izbacena tacka:", provjeri_potez(t2, [], ((0, 2), (3, 3), (5, 0))))

    # trougao oko vec postojeceg (stari je unutra) -> dozvoljeno ako se ne dodiruju
    t3 = Tabla(6, 6)
    assert je_dozvoljen_potez(t3, [((1, 1), (1, 2), (2, 1))], ((0, 0), (0, 5), (5, 0)))
    print("sve provjere prosle")
