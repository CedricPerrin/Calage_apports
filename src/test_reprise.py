"""
La reprise d'un calage (« Premier apport a caler ») repart d'un plan d'etape.
Audit du 24/12/2026, C1 et C2 : le plan de travail doit porter les apports amont
CALES et la fenetre ENTIERE du calage. Projet HEC-RAS texte fabrique ; les vraies
fonctions du pont et du pilote, avec ras-commander. Aucun calcul.

    python -m pytest src/test_reprise.py -q
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("ras_commander")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pilote_hecras as ph  # noqa: E402
import pont_hecras as pont  # noqa: E402

ZONE = "Zone 2D"
CONDITIONS = ("AMONT", "A1", "A2")
DEBUT = "01JAN2024,0000"


def _ecrire(chemin, lignes):
    chemin.write_bytes(("\r\n".join(lignes) + "\r\n").encode("cp1252"))


def _plan(titre, geom, flux, fin):
    return [f"Plan Title={titre}", "Program Version=6.60",
            f"Short Identifier={titre:<80s}",
            f"Simulation Date={DEBUT},{fin}", f"Geom File=g{geom}",
            f"Flow File=u{flux}", "Computation Interval=10SEC",
            "Output Interval=6MIN", "Instantaneous Interval=1HOUR",
            "Mapping Interval=1HOUR", "Run HTab= 1 ", "Run UNet= 1 ",
            "UNET D2 Cores= 0 "]


def _flux(titre, a1=0.0, nb=361):
    """AMONT non cale a 5 m3/s, A1 a « a1 », A2 nul ; nb valeurs au pas de 6 min."""
    lignes = [f"Flow Title={titre}", "Program Version=6.60"]
    for nom, q in zip(CONDITIONS, (5.0, a1, 0.0)):
        champs = [f"{q:8.2f}"] * nb
        lignes += [ph.ligne_localisation(nom, ZONE), "Interval=6MIN",
                   f"Flow Hydrograph= {nb} "]
        lignes += ["".join(champs[i:i + 10]) for i in range(0, nb, 10)]
        lignes += ["Stage Hydrograph TW Check=0", "Flow Hydrograph Slope= 0.01 ",
                   "DSS Path=", "Use DSS=False", "Use Fixed Start Time=False"]
    return lignes


def _geometrie(titre):
    return ([f"Geom Title={titre}", "Program Version=6.60",
             f"Storage Area={ZONE:<16s},0,0", "Storage Area Is2D=-1"]
            + [f"BC Line Name={n:<32s}" for n in CONDITIONS])


@pytest.fixture
def projet(tmp_path):
    """p01 : reference, 36 h. p20 : etape « Q100-A1 », A1 cale a 42 m3/s,
    raccourcie a 20 h 06. u05 : le flux choisi a l'etape Modele."""
    plans = {"01": _plan("reference", "01", "01", "02JAN2024,1200"),
             "20": _plan("Q100-A1", "02", "20", "01JAN2024,2006")}
    flux = {"01": _flux("reference", 1.0), "05": _flux("autre flux"),
            "20": _flux("Q100-A1", 42.0)}
    geoms = {"01": _geometrie("geom"), "02": _geometrie("geom de travail")}
    _ecrire(tmp_path / "ESSAI.prj",
            ["Proj Title=ESSAI", "Current Plan=p01", "SI Units"]
            + [f"Geom File=g{n}" for n in geoms]
            + [f"Unsteady File=u{n}" for n in flux]
            + [f"Plan File=p{n}" for n in plans])
    for lettre, contenus in (("p", plans), ("u", flux), ("g", geoms)):
        for numero, lignes in contenus.items():
            _ecrire(tmp_path / f"ESSAI.{lettre}{numero}", lignes)
    return tmp_path


def _reprendre(dossier, mode="plan", **parametres):
    """preparer() d'une reprise a A2, par les vraies fonctions du pont."""
    valeurs = {"Dossier_projet_HECRAS": str(dossier), "Nom_projet": "ESSAI",
               "Plan_reference": "p01", "Prefixe_scenario": "Q100",
               "Premier_apport": "A2", "Nom_zone_2D": ZONE,
               "Mode_selection_modele": mode, "Geometrie_reference": "g01",
               "Unsteady_reference": "u05", **parametres}
    erreur, _, _, plan, pleine = pont._depart_du_calage(
        valeurs, ["A1", "A2"], ["SC1", "SC2"], "Q100")
    assert erreur is None and plan == "p20"
    pilote = pont._construire_pilote(valeurs, plan, "6.6", 0.1, ["A1", "A2"],
                                     pleine)
    pilote.activer_courant = False
    pilote.preparer()
    return pilote


def _debit(pilote, nom):
    info = ph.cartographier_hydrogrammes(pilote.fichier_unsteady, ZONE)[nom]
    return ph.lire_hydrogramme_unsteady(pilote.fichier_unsteady, info["debut"],
                                        info["fin"])


@pytest.mark.parametrize("mode", ["plan", "override"])
def test_l_amont_cale_est_garde_quel_que_soit_le_mode_de_choix(projet, mode):
    """C1 : en « override », le flux u05 remplacait celui de l'etape : A1 = 0."""
    pilote = _reprendre(projet, mode)
    assert _debit(pilote, "A1").max() == pytest.approx(42.0)
    assert pilote._geometrie_du_plan(pilote.plan_travail).name == "ESSAI.g02"


def test_hors_reprise_le_choix_de_geometrie_et_de_flux_s_applique(projet):
    valeurs = {"Dossier_projet_HECRAS": str(projet), "Nom_projet": "ESSAI",
               "Mode_selection_modele": "override",
               "Geometrie_reference": "g01", "Unsteady_reference": "u05"}
    pilote = pont._construire_pilote(valeurs, "p01", "6.6", 0.1, ["A1"], None)
    assert (pilote.geometrie_override, pilote.unsteady_override) == ("01", "05")
    assert pilote.flux_de_depart is None


def test_le_calcul_de_reference_couvre_la_fenetre_entiere(projet):
    """C2 : le plafond valait bien 36 h, mais le plan restait a 20 h 06."""
    pilote = _reprendre(projet)
    assert pilote._duree_du_plan(pilote.plan_travail) == pytest.approx(36.0)
    assert pilote.duree_reference_h == pytest.approx(36.0)
    # Les plans du projet, eux, ne sont pas touches.
    assert pilote._duree_du_plan("20") == pytest.approx(20.1)


def test_une_fenetre_imposee_est_aussi_le_plafond(projet):
    for numero in ("01", "05", "20"):
        _ecrire(projet / f"ESSAI.u{numero}",
                _flux("long", 42.0 if numero == "20" else 0.0, nb=481))
    pilote = _reprendre(projet, Simulation_debut=DEBUT,
                        Simulation_fin="03JAN2024,0000")
    assert pilote._duree_du_plan(pilote.plan_travail) == pytest.approx(48.0)
    assert pilote.duree_reference_h == pytest.approx(48.0)


@pytest.mark.parametrize("mode", ["plan", "override"])
def test_le_retard_de_l_axe_du_calage_d_avant_s_ajoute(projet, mode):
    """Retarde de 7 h, le flux de l'etape couvre 43 h : la reprise aussi."""
    ph.retarder_hydrogrammes(projet / "ESSAI.u20", 70, ["A1", "A2"], ZONE)
    pilote = _reprendre(projet, mode)
    assert pilote.duree_reference_h == pytest.approx(43.0)
    assert pilote._duree_du_plan(pilote.plan_travail) == pytest.approx(43.0)


def test_un_apport_prolonge_par_le_calage_n_est_pas_un_retard(projet):
    """Le calage prolonge SES apports pour couvrir la simulation : A1 passe de
    20 h a 36 h sans que l'axe ait bouge."""
    lignes = _flux("reference", 1.0)
    court = _flux("reference", 1.0, nb=201)
    debut = lignes.index(ph.ligne_localisation("A1", ZONE))
    fin = lignes.index(ph.ligne_localisation("A2", ZONE))
    debut_c = court.index(ph.ligne_localisation("A1", ZONE))
    fin_c = court.index(ph.ligne_localisation("A2", ZONE))
    _ecrire(projet / "ESSAI.u01",
            lignes[:debut] + court[debut_c:fin_c] + lignes[fin:])
    assert _reprendre(projet).duree_reference_h == pytest.approx(36.0)


def test_plan_de_reference_illisible_dit_et_garde_l_etape(projet, capsys):
    pilote = ph.PiloteHecRas(projet, "ESSAI", "p20", plan_fenetre_pleine="p99")
    pilote.plan_travail, pilote.fichier_unsteady = "20", projet / "ESSAI.u20"
    assert pilote._rendre_fenetre_pleine() is None
    assert "p99 illisible" in capsys.readouterr().out
    assert pilote._duree_du_plan("20") == pytest.approx(20.1)
