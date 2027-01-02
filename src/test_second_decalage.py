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
    def leve(*a, **k):
        raise AssertionError("second decalage cherche sans raison")
    monkeypatch.setattr(cg, "second_decalage", leve)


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
    assert a.motif.startswith(s.motif.rstrip(" .") + ". Une dernière tentative")


def test_le_repli_a_son_propre_nombre_d_essais():
    modele, resultat, _ = _jouer_hors_d_atteinte()
    assert resultat.apports[0].essais == modele.nb_calculs - 1 <= 8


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

def test_la_duree_simulee_couvre_la_fenetre_du_second_decalage():
    modele, resultat, _ = _caler()
    fin = resultat.apports[0].fenetre_principale[1]
    duree = modele.duree_max or T[-1]
    assert duree >= min(fin + cg.Configuration().marge_duree_h, T[-1]) - 0.11
