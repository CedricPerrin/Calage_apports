"""
Le second decalage, essaye en dernier recours (02/01/2027).

LA DEMANDE : « Peux tu coder le Delta T en valise de repli ? ». Le Dt pic
contre pic reste la regle. Quand il mene a un apport en rouge, et seulement
la, la recherche est refaite UNE fois avec un autre Dt : celui qui donne
l'apport le moins heurte, et une correction avancee du transit entre
l'injection et la section.

CE QUI NE DOIT PAS BOUGER : un apport vert ou orange avec le premier Dt ne
coute pas un calcul de plus, et un repli qui echoue rend l'etat d'avant.

LE MONTAGE. Une riviere qui culmine a 10 h, un affluent bref, deux heures
entre l'injection et la section. La cible est ce que donne le modele avec le
vrai affluent : elle est donc atteignable.

    python -m pytest src/test_second_decalage.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calage as cg

T = np.round(np.arange(0.0, 40.01, 0.1), 6)


def _crue(pic, t_pic, forme):
    t = np.maximum(T, 1e-3)
    return pic * (t / t_pic) ** forme * np.exp(forme * (1 - t / t_pic))


RIVIERE = _crue(100.0, 10.0, 3.0)
AFFLUENT = _crue(20.0, 8.0, 40.0)           # bref, avant la pointe


def _modele(affluent=AFFLUENT, riviere=RIVIERE, transit=2.0, **options):
    return cg.ModeleFictif(["A1"], ["S1"], T, [affluent.copy()],
                           debit_base=riviere, retard_h=transit, **options)


def _cible(**montage):
    m = _modele(**montage)
    m.appliquer_facteur("A1", 1.0)
    t, q = m.lire_section("S1")
    return t.copy(), q.copy()


def _caler(modele=None, cible=None, suivi=None, **reglages):
    modele = modele or _modele()
    journal = []
    resultat = cg.caler(modele, ["A1"], ["S1"], [cible or _cible()],
                        cg.Configuration(**reglages), suivi=suivi,
                        journal=journal.append)
    return modele, resultat, "\n".join(journal)


@pytest.fixture
def sans_repli(monkeypatch):
    """La chaine d'avant : le second decalage n'existe pas."""
    monkeypatch.setattr(cg, "second_decalage", lambda *a, **k: None)


# ---------------------------------------------------------------------------
# Le repli sert
# ---------------------------------------------------------------------------

def test_le_montage_echoue_sans_repli(sans_repli):
    """Sans quoi tout ce qui suit ne prouverait rien."""
    _, resultat, _ = _caler()
    assert not resultat.conforme and not resultat.apports[0].valide


def test_un_apport_en_rouge_aboutit_avec_le_second_decalage():
    _, resultat, journal = _caler()
    apport = resultat.apports[0]
    assert resultat.conforme and apport.valide and not apport.degrade
    assert apport.decalage_fenetre_h == pytest.approx(0.1, abs=0.051)
    assert "AVERTISSEMENT" in journal and "+1.50 h" in journal


def test_le_recours_au_second_decalage_se_lit_dans_la_synthese():
    _, resultat, _ = _caler()
    assert any("dernière tentative" in a for a in resultat.alertes_chaine)


def test_seul_le_trajet_change_la_phrase_le_dit(monkeypatch):
    """Jamais « +1.50 h au lieu de +1.50 h »."""
    monkeypatch.setattr(cg, "second_decalage",
                        lambda *a: cg.decalage_minimisant_ecart(*a[:4]))
    _, resultat, journal = _caler()
    textes = "\n".join([journal, resultat.apports[0].motif,
                        *resultat.alertes_chaine])
    assert "au lieu de" not in textes
    assert "correction avancée de 2.00 h" in textes


def test_l_apport_avance_n_est_pas_pris_pour_un_apport_trop_fort():
    """Il part deux heures avant la cible : c'est le trajet, pas un exces."""
    cas = dict(affluent=_crue(60.0, 8.0, 20.0), riviere=_crue(20.0, 8.0, 6.0))
    _, resultat, journal = _caler(_modele(**cas), _cible(**cas))
    assert resultat.conforme and "Dernière tentative" in journal
    assert not any("plus fort que la cible" in a
                   for a in resultat.alertes_chaine)


def test_l_apport_trouve_est_celui_de_la_cible():
    """Le montage est lineaire : la vraie crue de l'affluent est retrouvee."""
    modele, _, _ = _caler()
    trouve = modele.facteurs["A1"] * modele.formes["A1"]
    assert trouve.max() == pytest.approx(20.0, rel=0.05)
    assert T[trouve.argmax()] == pytest.approx(8.0, abs=0.15)


def test_les_essais_se_comptent_a_la_suite():
    modele, resultat, _ = _caler()
    apport = resultat.apports[0]
    assert apport.essais == modele.nb_calculs - 1          # la reference
    assert [h["essai"] for h in apport.historique] == list(
        range(1, apport.essais + 1))


# ---------------------------------------------------------------------------
# Le repli ne s'invite pas
# ---------------------------------------------------------------------------

@pytest.fixture
def repli_interdit(monkeypatch):
    """Les appels sont NOTES : une exception levee ici serait avalee par
    _sans_interrompre, et le test ne pourrait pas echouer."""
    appels = []
    monkeypatch.setattr(cg, "second_decalage",
                        lambda *a, **k: appels.append(a))
    yield
    assert not appels, "second decalage cherche sans raison"


def test_un_apport_vert_ne_le_cherche_pas(repli_interdit):
    doux = dict(affluent=_crue(20.0, 9.0, 4.0), transit=0.5)
    _, resultat, _ = _caler(_modele(**doux), _cible(**doux))
    assert resultat.conforme


def test_un_apport_en_orange_ne_le_cherche_pas(repli_interdit):
    cas = dict(affluent=_crue(20.0, 6.0, 12.0), riviere=_crue(100.0, 10.0, 2.0))
    _, resultat, _ = _caler(_modele(**cas), _cible(**cas))
    assert resultat.apports[0].degrade


def test_un_calcul_rejete_ne_le_cherche_pas(repli_interdit):
    _, resultat, _ = _caler(_modele(seuil_instabilite=0.5,
                                       bilan_masse_instable=9.0))
    assert "qualite numerique" in resultat.apports[0].motif


class _ModeleEnPanne(cg.ModeleFictif):
    """Un calcul rejete, ou une section illisible, a partir du n-ieme."""
    rejete = illisible = 99

    def calculer(self):
        calcul = super().calculer()
        if self.nb_calculs == self.rejete:
            calcul.reussi, calcul.message = False, "HEC-RAS ferme"
        return calcul

    def lire_section(self, nom):
        if self.nb_calculs >= self.illisible:
            raise RuntimeError("section illisible")
        return super().lire_section(nom)


def _en_panne(affluent=AFFLUENT, riviere=RIVIERE, transit=2.0, **pannes):
    modele = _ModeleEnPanne(["A1"], ["S1"], T, [affluent.copy()],
                            debit_base=riviere, retard_h=transit)
    for nom, valeur in pannes.items():
        setattr(modele, nom, valeur)
    return modele


def test_un_recalcul_rejete_ne_le_cherche_pas(repli_interdit):
    """L'essai orange est remis en place, son recalcul est rejete : c'est le
    calcul qui a echoue, pas l'objectif."""
    cas = dict(affluent=_crue(40.0, 4.5, 20.0), riviere=_crue(100.0, 10.0, 2.0),
               transit=1.0)
    temoin, _, journal = _caler(_modele(**cas), _cible(**cas))
    assert "recalcul de cet essai" in journal
    n = next(n for n in range(3, temoin.nb_calculs + 1)
             if "est rejete" in _caler(
                 _en_panne(**cas, rejete=n),
                 _cible(**cas))[1].apports[0].motif)
    modele, resultat, _ = _caler(_en_panne(**cas, rejete=n), _cible(**cas))
    assert modele.nb_calculs == n
    assert resultat.apports[0].motif.endswith("HEC-RAS ferme")


def test_une_pointe_deja_trop_haute_ne_coute_aucun_calcul():
    """Un apport ne sait qu'ajouter du debit : quand la section depasse deja la
    pointe cible, aucun decalage n'y changera rien."""
    modele, resultat, journal = _caler(cible=(T, _crue(90.0, 9.0, 1.0)))
    assert not resultat.apports[0].valide
    assert modele.nb_calculs == 1 + resultat.apports[0].essais
    assert resultat.apports[0].essais <= cg.Configuration().nb_max_essais
    assert "pas de dernière tentative" in journal
    assert "de la pointe cible" in journal
    assert journal.count("hydrogramme principal") == 1


def test_rien_d_autre_a_essayer_ne_coute_aucun_calcul(monkeypatch):
    """Meme Dt, aucun transit : refaire les memes essais n'apprend rien."""
    monkeypatch.setattr(cg, "second_decalage",
                        lambda *a: cg.decalage_minimisant_ecart(*a[:4]))
    monkeypatch.setattr(cg, "transit_mesure", lambda etat: 0.0)
    modele, resultat, journal = _caler()
    assert modele.nb_calculs == 1 + resultat.apports[0].essais
    assert "Dernière tentative" not in journal


@pytest.mark.parametrize("mesure", ["second_decalage", "transit_mesure"])
def test_une_mesure_en_panne_rend_l_arret_d_avant(monkeypatch, mesure):
    """Un dernier recours ne fait jamais perdre un calage."""
    def panne(*a):
        raise ValueError("serie illisible")
    monkeypatch.setattr(cg, mesure, panne)
    _, resultat, _ = _caler()
    assert len(resultat.apports) == 1


def test_la_fin_de_crue_perdue_ne_coute_aucun_calcul(monkeypatch):
    """Le residuel s'arreterait avant la fin de l'evenement ainsi decale :
    l'apport serait cale sans la fin de la crue (audit du 24/12/2026, M2)."""
    vraie = cg._fin_de_l_evenement
    monkeypatch.setattr(
        cg, "_fin_de_l_evenement",
        lambda etat, config: 50.0 if etat.transit else vraie(etat, config))
    modele, resultat, journal = _caler()
    assert not resultat.conforme
    assert modele.nb_calculs == 1 + resultat.apports[0].essais
    assert "trop courte" in journal


# ---------------------------------------------------------------------------
# Le repli echoue : l'etat d'avant
# ---------------------------------------------------------------------------

def _jouer_hors_d_atteinte():
    """La section lamine : aucun essai ne tient, avec l'un ou l'autre Dt."""
    return _caler(_modele(laminage=3.0), _cible(), nb_max_essais=4)


def test_un_repli_en_echec_rend_l_etat_d_avant(monkeypatch):
    modele, avec, journal = _jouer_hors_d_atteinte()
    monkeypatch.setattr(cg, "second_decalage", lambda *a, **k: None)
    temoin, sans, _ = _jouer_hors_d_atteinte()
    a, s = avec.apports[0], sans.apports[0]
    assert modele.nb_calculs > temoin.nb_calculs and "Dernière tentative" in journal
    assert not a.valide and not s.valide
    assert a.decalage_fenetre_h == s.decalage_fenetre_h
    assert a.fenetre_principale == s.fenetre_principale
    assert a.diagnostic.rapport_pic == s.diagnostic.rapport_pic
    assert a.facteur == s.facteur
    np.testing.assert_array_equal(modele.formes["A1"], temoin.formes["A1"])
    fait, geste = s.motif.split(". ", 1)
    assert a.motif == (f"{fait}. Une dernière tentative ne tient pas "
                       f"l'objectif non plus. {geste}")


def test_le_repli_a_son_propre_nombre_d_essais(monkeypatch):
    """Quatre essais avec le premier Dt, puis jusqu'a quatre de plus."""
    monkeypatch.setattr(cg, "second_decalage", lambda *a: None)
    sans = _jouer_hors_d_atteinte()[1].apports[0].essais
    monkeypatch.undo()
    modele, resultat, _ = _jouer_hors_d_atteinte()
    assert resultat.apports[0].essais == modele.nb_calculs - 1
    assert sans + 2 <= resultat.apports[0].essais <= sans + 4


@pytest.mark.parametrize("panne", ["rejete", "illisible"])
def test_une_panne_pendant_le_repli_rend_l_etat_d_avant(monkeypatch, panne):
    """HEC-RAS qui echoue au premier calcul du repli : la cause est dite, le
    calage s'arrete proprement, le premier essai retenu est remis."""
    monkeypatch.setattr(cg, "second_decalage", lambda *a: None)
    temoin, sans, _ = _caler()
    monkeypatch.undo()
    n = temoin.nb_calculs + 1
    modele, avec, _ = _caler(_en_panne(**{panne: n}))
    a, s = avec.apports[0], sans.apports[0]
    assert not a.valide and modele.nb_calculs == n
    assert a.decalage_fenetre_h == s.decalage_fenetre_h
    np.testing.assert_array_equal(modele.formes["A1"], temoin.formes["A1"])
    fait, geste = s.motif.split(". ", 1)
    assert a.motif.startswith(fait) and a.motif.endswith(geste)
    assert {"rejete": "HEC-RAS ferme",
            "illisible": "section illisible"}[panne] in a.motif
    assert "0 essai" not in a.motif


def test_le_journal_d_un_repli_se_relit_apport_par_apport(tmp_path):
    """reconstruire_livrables lit UNE fenetre et UN Dt par apport : ceux de
    l'essai retenu, que le repli aboutisse ou non."""
    from reconstruire_livrables import fenetres_et_decalages_du_journal
    for jeu in (_caler, _jouer_hors_d_atteinte):
        _, resultat, journal = jeu()
        assert journal.count("hydrogramme principal") == 2
        fichier = tmp_path / "journal.txt"
        fichier.write_text(journal, encoding="utf-8")
        fenetres, decalages = fenetres_et_decalages_du_journal(fichier)
        apport = resultat.apports[0]
        assert fenetres == [pytest.approx(apport.fenetre_principale, abs=.01)]
        assert decalages == [pytest.approx(apport.decalage_fenetre_h, abs=.01)]


def test_l_echec_n_est_dit_qu_une_fois_au_suivi():
    appels = []

    class Suivi:
        def __getattr__(self, nom):
            return lambda *a, **k: appels.append(nom)

    _caler(_modele(laminage=3.0), _cible(), Suivi(), nb_max_essais=4)
    assert appels.count("echouer_apport") == 1
    assert appels.count("valider_apport") == 0


# ---------------------------------------------------------------------------
# Les deux mesures
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("horloge", [-13.0, -2.0, 0.0, 1.5])
def test_second_decalage_retrouve_l_ecart_d_horloge(horloge):
    """A trois pas de temps pres. La cible est celle du modele, lue a une autre
    heure. Le Dt pic contre
    pic, lui, se trompe de plus d'une heure."""
    riviere = _crue(100.0, 16.0, 8.0)
    affluent = _crue(60.0, 13.0, 40.0)
    cible = np.interp(T + horloge, T, riviere + affluent)
    pics = cg.decalage_minimisant_ecart(T, cible, T, riviere)
    assert abs(pics - horloge) > 1.0
    assert cg.second_decalage(T, cible, T, riviere, pics) == pytest.approx(
        horloge, abs=0.35)


def test_second_decalage_ne_propose_rien_sous_une_section_trop_forte():
    assert cg.second_decalage(T, RIVIERE, T, 1.5 * RIVIERE, 0.0) is None


def _lache(t, *series):
    """Les memes series, au pas de 0,1 h jusqu'a 20 h puis de 0,5 h."""
    garde = (t <= 20.0) | (np.arange(t.size) % 5 == 0)
    return [s[garde] for s in (t, *series)]


def test_second_decalage_sur_une_cible_au_pas_irregulier():
    """La chaine accepte une cible dont le pas change : seul le pas median est
    controle."""
    riviere, affluent = _crue(100.0, 16.0, 8.0), _crue(60.0, 13.0, 40.0)
    t, cible = _lache(T, riviere + affluent)
    pics = cg.decalage_minimisant_ecart(T, riviere + affluent, T, riviere)
    assert cg.second_decalage(t, cible, T, riviere, pics) == pytest.approx(
        0.0, abs=0.35)


def test_transit_mesure_sur_une_cible_au_pas_irregulier():
    affluent = _crue(20.0, 24.0, 40.0)            # dans la partie lache
    t, apport = _lache(T, affluent)
    etat = _etat(apport, np.interp(T - 2.0, T, affluent))
    etat.temps_cible = t
    assert cg.transit_mesure(etat) == pytest.approx(2.0, abs=0.11)


def _etat(apport, ajoute, section=RIVIERE):
    return SimpleNamespace(
        temps_cible=T, temps_residuel=T, residuel=section,
        essais_diagnostiques=[{"apport": apport, "series": (
            T, RIVIERE, T, section + ajoute)}])


def test_transit_mesure_le_retard_entre_injection_et_section():
    ajoute = np.interp(T - 1.3, T, AFFLUENT)
    assert cg.transit_mesure(_etat(AFFLUENT, ajoute)) == pytest.approx(1.3)


def test_transit_mesure_rend_zero_sans_reponse_de_la_section():
    assert cg.transit_mesure(_etat(AFFLUENT, np.zeros_like(T))) == 0.0


# ---------------------------------------------------------------------------
# La duree simulee suit le second decalage
# ---------------------------------------------------------------------------

def test_ce_que_l_apport_suivant_recoit_est_le_second_decalage(monkeypatch):
    """Deux apports, le premier repris avec le second Dt. Sa fenetre finit plus
    tard (12 h, puis 33 h) : la duree simulee suit et le reste pour le suivant.
    Le Dt juge le long de l'axe est celui qui a servi."""
    demandees, axe = [], []
    duree, coherence = cg._ajuster_duree_simulee, cg._coherence_points

    def notee(modele, durees, i, en_vigueur, config, dire):
        demandees.append((i, durees[i], en_vigueur))
        return duree(modele, durees, i, en_vigueur, config, dire)

    def jugee(points, *a, **k):
        axe.extend(points)
        return coherence(points, *a, **k)

    monkeypatch.setattr(cg, "_ajuster_duree_simulee", notee)
    monkeypatch.setattr(cg, "_coherence_points", jugee)

    def modele():
        return cg.ModeleFictif(
            ["A1", "A2"], ["S1", "S2"], T,
            [_crue(20.0, 6.0, 40.0), _crue(20.0, 12.0, 40.0)],
            debit_base=RIVIERE, retard_h=2.0)

    but = modele()
    for nom in ("A1", "A2"):
        but.appliquer_facteur(nom, 1.0)
    cibles = [but.lire_section(s) for s in ("S1", "S2")]
    m = modele()
    monkeypatch.setattr(cg.time, "time", lambda: float(m.nb_calculs))
    resultat = cg.caler(m, ["A1", "A2"], ["S1", "S2"], cibles,
                        cg.Configuration(marge_duree_h=0.5),
                        journal=lambda ligne: None)
    assert resultat.conforme and resultat.alertes_chaine
    un = resultat.apports[0]
    fin = un.fenetre_principale[1]
    assert [i for i, *_ in demandees][:3] == [0, 0, 1]
    assert demandees[1][1] >= fin + 0.5 > demandees[0][1] + 10.0
    assert demandees[2][2] == pytest.approx(demandees[1][1], abs=0.11)
    assert [p[1] for p in axe] == [a.decalage_fenetre_h
                                   for a in resultat.apports]
    assert un.duree_s == un.essais          # une horloge qui compte les calculs
