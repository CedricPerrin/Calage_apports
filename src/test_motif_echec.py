"""
Ce que dit un calage arrete en rouge (02/01/2027).

LE CONSTAT (audit du 02/01/2027, vraie fenetre, clics reels) : 99 mots, et une
cause fausse. « Le modele repond de facon trop non lineaire a cet apport »
s'ecrivait des que deux essais s'eloignaient, sur une riviere LINEAIRE aussi :
la chaine ne mesure pas la linearite. Le conseil, « reprendre les apports
amont ou la cible », envoyait refaire ce qui etait juste.

LA REGLE : trois phrases. Ce qui manque (mesure), ce qui a ete essaye, et le
geste, en dernier. Le geste ne nomme une cause que si la chaine l'a mesuree
(le volume deja la sans l'apport, la pointe qui montait encore) ; sinon il dit
quoi verifier d'abord.

    python -m pytest src/test_motif_echec.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calage as cg
import test_caracterisation_caler as car
import test_second_decalage as sd

GESTE_DT = "À vérifier d'abord : Δt"


def _jouer(scenario):
    """Le resultat d'un montage de la caracterisation."""
    monte = car.SCENARIOS[scenario]()
    return cg.caler(monte["modele"], monte["apports"], monte["sections"],
                    monte["cibles"], monte["config"],
                    journal=lambda *a, **k: None)


def _rouge(resultat):
    assert not resultat.conforme
    return [a for a in resultat.apports if not a.valide][0]


def _mots(texte):
    return len(texte.split())


def test_une_riviere_lineaire_n_est_pas_accusee(monkeypatch):
    monkeypatch.setattr(cg, "second_decalage", lambda *a, **k: None)
    _, resultat, journal = sd._caler()
    apport = _rouge(resultat)
    assert "essais s'éloignent" in apport.motif
    for texte in (apport.motif, resultat.motif, journal):
        assert "lineaire" not in texte and "linéaire" not in texte
    assert GESTE_DT in resultat.motif
    assert _mots(resultat.motif) <= 45, resultat.motif


def test_le_motif_donne_les_ecarts_de_l_essai_retenu(monkeypatch):
    """Pas ceux du dernier essai, plus loin de l'objectif."""
    monkeypatch.setattr(cg, "second_decalage", lambda *a, **k: None)
    apport = _rouge(sd._caler()[1])
    d = apport.diagnostic
    assert apport.historique[-1]["pic"] != pytest.approx(d.rapport_pic)
    for valeur in (d.rapport_volume, d.rapport_pic, d.r):
        assert f"{100 * valeur:.1f} %" in apport.motif


def test_le_geste_vient_apres_la_derniere_tentative():
    for motif in (_rouge(sd._jouer_hors_d_atteinte()[1]).motif,
                  _rouge(_jouer("un_seul_essai_autorise")).motif):
        assert "dernière tentative" in motif
        phrases = motif.rstrip(".").split(". ")
        assert phrases[-1].startswith(("À vérifier", "La pointe montait")), motif
        assert _mots(motif) <= 45, motif


def test_un_volume_deja_la_se_dit_et_lui_seul():
    """Le plancher est MESURE : c'est lui la cause, pas le nombre d'essais."""
    for scenario in ("volume_plancher_cliquet", "pointe_qui_progresse_lentement",
                     "volume_excedentaire_pointe_deficitaire"):
        motif = _rouge(_jouer(scenario)).motif
        assert "sans cet apport" in motif and "apports amont" in motif
        assert "maximum d'essais" not in motif, scenario
        assert _mots(motif) <= 60, motif


def test_une_pointe_qui_montait_encore_demande_des_essais():
    motif = _rouge(_jouer("essais_epuises")).motif
    assert "maximum d'essais par apport" in motif
    assert "environ 0" not in motif
    assert GESTE_DT not in motif


def test_un_calcul_rejete_ne_parle_pas_du_decalage():
    """La cause est dans le calcul : Dt n'y est pour rien."""
    for scenario in ("bilan_de_masse_rejete_en_cours",
                     "calcul_rate_au_second_apport", "cible_sous_le_residuel"):
        assert "Δt" not in _rouge(_jouer(scenario)).motif, scenario


def test_une_pointe_qui_ne_monte_presque_plus_ne_demande_pas_d_essais(
        monkeypatch):
    """Trois points a prendre au pas d'un millieme : ce n'est pas un conseil."""
    etat = cg._EtatApport(0, "A1", "S1", sd.T, sd.RIVIERE)
    etat.diag = cg.diagnostiquer(sd.T, sd.RIVIERE, sd.T, 0.94 * sd.RIVIERE)
    for pas, geste in ((0.02, "maximum d'essais"), (1e-4, GESTE_DT)):
        monkeypatch.setattr(cg, "_progression_pic", lambda h, p=pas: p)
        cg._motiver_essais_epuises(etat, cg.Configuration())
        assert geste in etat.geste
