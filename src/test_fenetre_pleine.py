"""
Deux decisions de Cedric du 24/12/2026, et ce que le code DOIT en faire.

  - « Pas de plafond, une alerte » : un apport plus fort que la cible decalee de
    sa section est garde, et signale.
  - « Proposer un dernier calcul » : quand le plan final simule moins que le plan
    de depart, la chaine dit les deux durees, ecrit les livrables, puis demande
    s'il faut le recalculer sur la duree d'origine.

Sans QGIS, sans HEC-RAS, sans ras-commander. La page Suivi est eprouvee sous QGIS
par src/test_question_sens_fenetre.py.

    python -m pytest src/test_fenetre_pleine.py -q
"""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC.parent / "calage_apports"))

import calage as cg  # noqa: E402
import noyau  # noqa: E402
import pilote_hecras as ph  # noqa: E402
import suivi as sv  # noqa: E402
import test_pont_caler as banc_pont  # noqa: E402

TEMPS = np.linspace(0.0, 48.0, 481)


def _hydro(pic, t_pic, forme=6.0):
    t = np.maximum(TEMPS, 1e-3)
    return pic * (t / t_pic) ** forme * np.exp(forme * (1 - t / t_pic))


class _Modele(cg.ModeleFictif):
    """Un modele qui sait revenir a sa duree d'origine. « rejet » : le dernier
    calcul echoue."""

    def __init__(self, laminage=0.0, rejet=False):
        super().__init__(["A1"], ["S1"], TEMPS, [_hydro(10.0, 6.0)],
                         laminage=laminage, retard_h=0.0)
        self.rejet = rejet

    def fenetre_raccourcie(self):
        return (self.duree_max, float(TEMPS[-1])) if self.duree_max else None

    def recalculer_fenetre_pleine(self, juger):
        avant, self.duree_max = self.duree_max, None
        calcul = (cg.ResultatCalcul(reussi=False, message="instable")
                  if self.rejet else self.calculer())
        if not juger(calcul):
            self.duree_max = avant
        return calcul


def _caler(modele, cible=None):
    journal = []
    cible = _hydro(100.0, 10.0) if cible is None else cible
    resultat = cg.caler(modele, ["A1"], ["S1"], [(TEMPS, cible)],
                        cg.Configuration(nb_max_essais=8), suivi=None,
                        journal=journal.append)
    return resultat, journal, [(TEMPS, cible)]


# ---------------------------------------------------------------------------
# L'apport plus fort que la cible
# ---------------------------------------------------------------------------

def test_un_troncon_qui_amortit_la_crue_fait_signaler_l_apport():
    resultat, journal, _ = _caler(_Modele(laminage=0.15))

    assert resultat.apports[0].valide, "l'alerte ne doit rien bloquer"
    alerte, = (a for a in resultat.alertes_chaine if "plus fort que" in a)
    assert "« A1 »" in alerte and "« S1 »" in alerte
    # Au Suivi, une ligne se reconnait au mot AVERTISSEMENT.
    assert any("AVERTISSEMENT" in l and alerte in l for l in journal)


def test_un_troncon_transparent_ne_signale_rien():
    resultat, _, _ = _caler(_Modele())
    assert resultat.apports[0].valide
    assert not any("plus fort que" in a for a in resultat.alertes_chaine)


@pytest.mark.parametrize("part, signale", [(1.019, False), (1.03, True)])
def test_le_seuil_est_la_tolerance_sur_la_pointe(part, signale):
    """Tolerance de 2 % : 1,9 % de trop ne se dit pas, 3 % se dit."""
    cible = _hydro(100.0, 10.0)
    etat = cg._EtatApport(0, "A1", "S1", TEMPS, cible)
    etat.decalage_zero, etat.essai_en_place = 0.0, 1
    etat.essais_diagnostiques = [{"essai": 1, "apport": part * cible}]
    resultat = cg.ResultatCalage()
    cg._signaler_apport_fort(etat, cg.Configuration(), resultat, lambda l: None)
    assert bool(resultat.alertes_chaine) is signale


def test_l_apport_se_compare_a_la_cible_decalee():
    """Dt = -3 h : l'apport injecte 3 h avant n'est pas « plus fort »."""
    cible = _hydro(100.0, 10.0)
    etat = cg._EtatApport(0, "A1", "S1", TEMPS, cible)
    etat.decalage_zero, etat.essai_en_place = -3.0, 1
    etat.essais_diagnostiques = [
        {"essai": 1, "apport": np.interp(TEMPS + 3.0, TEMPS, cible)}]
    resultat = cg.ResultatCalage()
    cg._signaler_apport_fort(etat, cg.Configuration(), resultat, lambda l: None)
    assert resultat.alertes_chaine == []


# ---------------------------------------------------------------------------
# La question de fin, cote chaine
# ---------------------------------------------------------------------------

class _Ingenieur:
    """Du suivi, la question de fin : ce qu'on lui demande, et sa reponse."""

    def __init__(self, reponse):
        self.reponse, self.questions = reponse, []

    def demander_fenetre(self, duree_h, pleine_h):
        self.questions.append((duree_h, pleine_h))
        if isinstance(self.reponse, Exception):
            raise self.reponse
        return self.reponse

    def __getattr__(self, nom):
        return lambda *a, **k: None


def _finir(modele, reponse):
    """caler(), puis la question de fin, comme pont_hecras.commande_caler."""
    resultat, journal, cibles = _caler(modele)
    durees = cg.dire_fenetre_raccourcie(modele, resultat, journal.append)
    assert durees and durees[1] == 48.0 and durees[0] < 40.0
    ingenieur = _Ingenieur(reponse)
    refait = cg.proposer_fenetre_pleine(modele, ["S1"], cibles, resultat,
                                        ingenieur, durees, journal.append)
    assert ingenieur.questions == [durees]
    return resultat, "\n".join(journal), refait


def _reserves(resultat):
    return [a for a in resultat.alertes_chaine if "le plan final simule" in a]


def test_garder_ne_calcule_rien_et_la_synthese_dit_les_deux_durees():
    modele = _Modele()
    resultat, journal, refait = _finir(modele, reponse=False)

    assert refait is False and modele.nb_calculs == resultat.nb_calculs
    reserve, = _reserves(resultat)
    assert "48 h au plan de départ" in reserve and cg._duree_en_mots(modele.duree_max) in reserve
    assert "réponse : garder" in journal


def test_recalculer_relit_les_sections_sur_toute_la_duree():
    modele = _Modele()
    resultat, _, refait = _finir(modele, reponse=True)

    assert refait is True and modele.nb_calculs == resultat.nb_calculs
    assert resultat.conforme and resultat.motif == ""
    # Une serie par section, et c'est celle du nouveau calcul.
    (_, _, temps, _), = resultat.series_finales
    assert temps[-1] == 48.0 and len(resultat.diagnostics_finaux) == 1
    assert _reserves(resultat) == []


def test_un_dernier_calcul_rejete_ne_coute_rien():
    modele = _Modele(rejet=True)
    resultat, journal, refait = _finir(modele, reponse=True)

    assert refait is False and resultat.conforme
    assert modele.fenetre_raccourcie() is not None
    assert _reserves(resultat), "la reserve sur la duree reste vraie"
    assert "dernier calcul rejeté" in journal and "instable" in journal


def test_une_question_impossible_a_poser_garde_le_plan_final():
    resultat, journal, refait = _finir(_Modele(), OSError("partage coupe"))
    assert refait is False and resultat.conforme and "partage coupe" in journal


def test_rien_a_dire_quand_la_duree_est_entiere():
    modele = _Modele()
    resultat, _, _ = _caler(modele)
    modele.duree_max = None
    assert cg.dire_fenetre_raccourcie(modele, resultat, print) is None
    assert _reserves(resultat) == []


def test_un_calage_arrete_en_chemin_ne_pose_pas_la_question():
    modele = _Modele()
    modele.duree_max = 20.0
    assert cg.dire_fenetre_raccourcie(modele, cg.ResultatCalage(), print) is None


# ---------------------------------------------------------------------------
# La reponse, du plugin a la chaine
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("recalculer", [True, False])
def test_la_chaine_lit_la_reponse_du_plugin(tmp_path, monkeypatch, recalculer):
    suivi = sv.Suivi(tmp_path, ["A1"], ["S1"])
    suivi._produire = lambda series=None: suivi._ecrire_etat()
    etats = []

    def attendre(_secondes):
        etats.append(noyau.lire_avancement(tmp_path))
        noyau.repondre_fenetre(tmp_path, recalculer)
    monkeypatch.setattr(sv.time, "sleep", attendre)

    assert suivi.demander_fenetre(26.4, 48.0) is recalculer
    etat, = etats
    # Pas de verdict pendant l'attente : la page dirait le calage termine.
    assert not etat["termine"]
    assert etat["question"] == {"type": "fenetre", "duree_h": 26.4,
                                "pleine_h": 48.0}
    texte = noyau.dire_question_fenetre(etat["question"]).replace("\u00a0", " ")
    assert "<b>26 h 24</b>, pour <b>48 h</b>" in texte
    assert "question" not in noyau.lire_avancement(tmp_path)


def test_les_mots_du_sens_ne_repondent_pas_a_la_question_de_fin():
    assert not set(sv.REPONSES_SENS) & set(sv.REPONSES_FENETRE)


# ---------------------------------------------------------------------------
# L'ordre, dans commande_caler
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("refait, attendu", [
    (False, ["livrables", "question", "verdict"]),
    (True, ["livrables", "question", "verdict", "livrables"]),
])
def test_les_livrables_d_abord_le_verdict_apres_la_reponse(
        tmp_path, capsys, monkeypatch, refait, attendu):
    """Une machine redemarree pendant l'attente ne doit rien faire perdre."""
    fabrique = banc_pont._Banc.fabrique_pilote
    vus = []

    def fabriquer(banc):
        class Raccourci(fabrique(banc)):
            def fenetre_raccourcie(self):
                return 26.4, 48.0
        vus.append(banc)
        return Raccourci

    def question(modele, sections, cibles, resultat, suivi, durees, journal):
        assert durees == (26.4, 48.0) and len(sections) == len(cibles)
        vus[0].appels.append(["question"])
        return refait
    monkeypatch.setattr(banc_pont._Banc, "fabrique_pilote", fabriquer)
    monkeypatch.setattr(cg, "proposer_fenetre_pleine", question)

    banc_pont.jouer(banc_pont.CAS["nominal"], tmp_path, capsys)

    noms = {"produire_livrables_finaux": "livrables", "question": "question",
            "suivi.conclure": "verdict"}
    assert [noms[a[0]] for a in vus[0].appels if a[0] in noms] == attendu


# ---------------------------------------------------------------------------
# Le plan HEC-RAS : ses resultats d'avant ne se perdent pas
# ---------------------------------------------------------------------------

@pytest.fixture
def pilote(tmp_path, monkeypatch):
    """Un plan final de 26 h 24 pour 48 h, avec ses resultats."""
    (tmp_path / "E.p07").write_text(
        "Plan Title=Q100\nSimulation Date=01JAN2024,0000,02JAN2024,0224\n",
        encoding="utf-8")
    p = ph.PiloteHecRas(tmp_path, "E", "p01")
    p.plan_travail, p.duree_reference_h = "07", 48.0
    p.hdf_resultats = tmp_path / "E.p07.hdf"
    p.hdf_resultats.write_text("26 h 24", encoding="utf-8")

    def calculer():
        assert p._duree_du_plan("07") == pytest.approx(48.0)
        p.hdf_resultats.write_text("48 h", encoding="utf-8")
        return cg.ResultatCalcul(reussi=True)
    monkeypatch.setattr(p, "calculer", calculer)
    return p


def _fichiers(p):
    return sorted(f.name for f in p.dossier.iterdir())


def test_le_pilote_dit_les_deux_durees(pilote):
    assert pilote.fenetre_raccourcie() == (pytest.approx(26.4), 48.0)
    pilote.duree_reference_h = 26.4
    assert pilote.fenetre_raccourcie() is None


def test_le_plan_final_recalcule_remplace_l_ancien(pilote):
    assert pilote.recalculer_fenetre_pleine(lambda c: True).reussi
    assert pilote.hdf_resultats.read_text(encoding="utf-8") == "48 h"
    assert pilote.fenetre_raccourcie() is None
    assert _fichiers(pilote) == ["E.p07", "E.p07.hdf"]


def test_un_calcul_rejete_rend_les_resultats_et_la_duree_d_avant(pilote):
    pilote.recalculer_fenetre_pleine(lambda c: False)
    assert pilote.hdf_resultats.read_text(encoding="utf-8") == "26 h 24"
    assert pilote._duree_du_plan("07") == pytest.approx(26.4)
    assert _fichiers(pilote) == ["E.p07", "E.p07.hdf"]


def test_des_resultats_tenus_ouverts_ne_lancent_aucun_calcul(pilote,
                                                             monkeypatch):
    def tenu(*_):
        raise PermissionError("utilise par un autre processus")
    monkeypatch.setattr(os, "replace", tenu)
    monkeypatch.setattr(pilote, "calculer", lambda: pytest.fail("calcul lance"))
    calcul = pilote.recalculer_fenetre_pleine(lambda c: True)
    assert not calcul.reussi and "tenu ouvert" in calcul.message
    assert pilote._duree_du_plan("07") == pytest.approx(26.4)
