"""
Ce que la chaine refuse avant de calculer, et ce qu'elle laisse intact quand un
fichier resiste. Audit du 24/12/2026 : M4 et m11 (installation), M5 (options de
debit), M8 (fichier tenu ouvert), M11 (section disparue), m7 (geometrie), m9
(plan de depart d'une reprise). Audit du 26/12/2026 : n° 23 (fichiers que le
.prj ne declare pas), n° 24 (geometrie et flux de l'ingenieur). Projet HEC-RAS
texte fabrique, aucun calcul.

    python -m pytest src/test_protections.py -q
"""
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("ras_commander")
SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC.parent / "calage_apports"))

import noyau  # noqa: E402
import pilote_hecras as ph  # noqa: E402
from test_reprise import (ZONE, _ecrire, _flux, _geometrie, _plan,  # noqa: E402
                          projet)  # noqa: F401 (fixture)


def _pilote(dossier, a_caler=("A1",), **reglages):
    return ph.PiloteHecRas(dossier, "ESSAI", "p01", version="6.6",
                           nom_zone_2d=ZONE, pas_travail_h=0.1,
                           apports_a_caler=list(a_caler),
                           activer_courant=False, **reglages)


# --- M5 : HEC-RAS n'injecterait pas le tableau ------------------------------

@pytest.mark.parametrize("ligne, dit", [
    ("Flow Hydrograph QMult= 1.5 ", "multiplicateur de 1.5"),
    ("Flow Hydrograph QMin= 3 ", "débit minimal de 3 m³/s"),
    ("Use DSS=True", "DSS"),
    ("Use Fixed Start Time=True", "heure de départ fixe")])
def test_une_option_de_debit_est_refusee_sur_un_apport_a_caler(
        projet, capsys, ligne, dit):  # noqa: F811
    lignes = _flux("reference", 1.0)
    cle = ligne.split("=")[0]
    lignes = [l for l in lignes if not l.startswith(cle)]
    lignes.insert(next(i for i, l in enumerate(lignes) if ",A2" in l), ligne)
    _ecrire(projet / "ESSAI.u01", lignes)

    with pytest.raises(ValueError, match=dit):
        _pilote(projet).preparer()
    # La meme option sur une entree que CE calage ne pilote pas : dite.
    _pilote(projet, a_caler=("A2",)).preparer()
    sortie = capsys.readouterr().out
    assert "AVERTISSEMENT" in sortie and dit in sortie


# --- M11 : une section disparue ---------------------------------------------

def test_une_section_absente_arrete_avant_tout_calcul(projet):  # noqa: F811
    pilote = _pilote(projet)
    pilote.sections_a_lire = ("SC1",)
    with pytest.raises(ValueError, match="SC1.*Fermer\\s+HEC-RAS"):
        pilote.preparer()


# --- M8 : un .hdf tenu ouvert -----------------------------------------------

def _plans_declares(dossier):
    return re.findall(r"^Plan File=(\w+)", (dossier / "ESSAI.prj").read_text(
        encoding="cp1252"), re.M)


def test_un_resultat_ouvert_laisse_le_plan_et_le_prj_intacts(
        projet, monkeypatch):  # noqa: F811
    pilote = _pilote(projet)
    pilote.preparer()
    hdf = projet / "ESSAI.p20.hdf"
    hdf.write_bytes(b"resultats")
    vrai = Path.unlink

    def unlink(self, *a, **k):
        if self == hdf:
            raise PermissionError(13, "utilise par un autre processus")
        return vrai(self, *a, **k)

    monkeypatch.setattr(Path, "unlink", unlink)
    with pytest.raises(PermissionError, match="ESSAI.p20.hdf.*ouvert"):
        pilote._remplacer_homonymes("Q100-A1")
    assert (projet / "ESSAI.p20").is_file()
    assert "p20" in _plans_declares(projet)

    monkeypatch.undo()
    assert "p20" in pilote._remplacer_homonymes("Q100-A1")
    assert not (projet / "ESSAI.p20").is_file()
    assert "p20" not in _plans_declares(projet)


# --- m9 : l'elagage ---------------------------------------------------------

def test_l_elagage_retire_le_plan_de_depart_d_une_reprise(projet):  # noqa: F811
    for numero, titre in (("21", "Q100-sans A2"), ("22", "Q100"),
                          ("23", "Q100-V2-A1")):
        _ecrire(projet / f"ESSAI.p{numero}",
                _plan(titre, "01", "01", "02JAN2024,1200"))
    rendu = _pilote(projet).elaguer_etapes("Q100", ["A1", "A2"])
    assert rendu["etapes"] == ["20", "21"]


# --- m7 : une ecriture qui echoue en chemin ---------------------------------

def test_une_geometrie_revient_telle_quelle_si_l_ecriture_echoue(
        projet, monkeypatch):  # noqa: F811
    gpd = pytest.importorskip("geopandas")
    import ras_commander
    from shapely.geometry import LineString

    import geometrie as geo

    chemin = projet / "ESSAI.g01"
    _ecrire(chemin, _geometrie("Gère") + [
        "Reference Line Name=SC1", f"Reference Line Storage Area={ZONE}",
        "Reference Line Start Position= 0 , 5 ",
        "Reference Line Middle Position= 1 , 5 ",
        "Reference Line End Position= 2 , 5 ", "Reference Line Arc= 2 ",
        "               0               5               2               5",
        "Reference Line Text Position= 1.79769313486232E+308 , "
        "1.79769313486232E+308 "])
    avant, date = chemin.read_bytes(), chemin.stat().st_mtime_ns
    assert geo.noms_objets_geometrie(chemin)["sections"] == ["SC1"]

    def refuser(*a, **k):
        assert b"SC1" not in chemin.read_bytes(), "la ligne est deja retiree"
        raise PermissionError(13, "fichier utilise")

    monkeypatch.setattr(ras_commander.GeomReferenceFeatures,
                        "add_reference_lines", staticmethod(refuser))
    sections = gpd.GeoDataFrame({"nom": ["SC1"]}, crs=2154,
                                geometry=[LineString([(0, 5), (2, 5)])])
    with pytest.raises(PermissionError):
        geo.ecrire_dans_geometrie(chemin, sections, nom_zone_2d=ZONE,
                                  remplacer=True)
    assert chemin.read_bytes() == avant
    assert chemin.stat().st_mtime_ns == date


# --- M4, m11 : l'installation -----------------------------------------------

def test_l_installation_pose_ce_que_le_calcul_exige():
    """psutil n'est que dans l'extra « compute » de ras-commander."""
    from importlib.metadata import requires

    exiges = {re.split(r"[<>=;! ]", r)[0].lower()
              for r in requires("ras-commander") if 'extra == "compute"' in r}
    poses = {re.split(r"[<>=]", pip)[0].lower()
             for _, pip in noyau.PAQUETS_HECRAS}
    assert exiges <= poses


def test_un_environnement_au_python_trop_ancien_se_dit(monkeypatch, tmp_path):
    assert noyau.PYTHON_MINIMUM == (3, 10)
    interpreteur = tmp_path / "venv" / "bin" / "python"
    interpreteur.parent.mkdir(parents=True)
    interpreteur.write_text("x")

    def lancer(commande, **options):
        if commande[1:3] == ["-m", "pip"]:
            return SimpleNamespace(returncode=1, stdout="",
                                   stderr="No matching distribution found")
        return SimpleNamespace(returncode=0, stdout="3.9.13\n", stderr="")

    monkeypatch.setattr(noyau.subprocess, "run", lancer)
    chemin, message = noyau.installer_interpreteur(
        sys.executable, cible=tmp_path / "venv")
    assert chemin is None
    assert "antérieur à 3.10" in message and str(tmp_path / "venv") in message


# --- n° 23 (26/12/2026) : un clone n'ecrase aucun fichier non declare --------

def _derouler(pilote, prefixe):
    """Les etapes d'un calage a deux apports, sans calcul."""
    pilote.preparer()
    for etape in ("sans", "A1", "A2"):
        pilote.jalonner(f"{prefixe}-{etape}")
    pilote.conclure(prefixe)


def _contenus(dossier):
    return {p.name: p.read_bytes() for p in sorted(dossier.iterdir())}


def test_un_plan_non_declare_n_est_pas_ecrase(projet):  # noqa: F811
    """Le .prj reecrit par HEC-RAS sans les plans du Q100 : le Q10 suivant les
    remplacait un par un."""
    prj = (projet / "ESSAI.prj").read_bytes()
    _derouler(_pilote(projet, ("A1", "A2")), "Q100")
    (projet / "ESSAI.prj").write_bytes(prj)
    avant = _contenus(projet)

    with pytest.raises(ValueError) as refus:
        _pilote(projet, ("A1", "A2")).preparer()

    for dit in ("ESSAI.p02 (« Q100-sans »)", "ESSAI.p04 (« Q100 »)",
                "ESSAI.u03 (« Q100-A1 »)", "hors du dossier"):
        assert dit in str(refus.value)
    assert "ESSAI.p01" not in str(refus.value)
    assert _contenus(projet) == avant


def test_une_geometrie_non_declaree_n_est_pas_ecrasee(projet):  # noqa: F811
    _ecrire(projet / "ESSAI.g03", _geometrie("variante gardee"))
    with pytest.raises(ValueError, match="ESSAI.g03 .« variante gardee »"):
        _pilote(projet, geometrie_override="g01").preparer()
    # Sans copie de geometrie, rien ne la menace.
    _pilote(projet).preparer()


def test_le_meme_calage_puis_une_autre_crue_se_relancent(projet):  # noqa: F811
    """Calage arrete, relance, puis deuxieme crue : les clones laisses dans le
    projet sont declares. Un plan garde de cote sous un autre numero reste."""
    _ecrire(projet / "ESSAI.p60", _plan("a part", "01", "01", "02JAN2024,1200"))
    arrete = _pilote(projet, ("A1", "A2"))
    arrete.preparer()
    arrete.jalonner("Q100-sans")
    arrete.jalonner("Q100-A1")

    for prefixe in ("Q100", "Q100", "Q10"):
        _derouler(_pilote(projet, ("A1", "A2")), prefixe)

    titres = [ph._lire_lignes(projet / f"ESSAI.{n}")[0].strip()
              for n in _plans_declares(projet)]
    assert sorted(titres) == [f"Plan Title={t}" for t in (
        "Q10", "Q10-A1", "Q10-sans", "Q100", "Q100-A1", "Q100-sans",
        "reference")]
    assert (projet / "ESSAI.p60").is_file()


def test_un_prj_reecrit_en_cours_de_calage_n_ouvre_pas_l_etape(
        projet):  # noqa: F811
    pilote = _pilote(projet, ("A1", "A2"))
    prj = (projet / "ESSAI.prj").read_bytes()
    pilote.preparer()
    pilote.jalonner("Q100-sans")
    (projet / "ESSAI.prj").write_bytes(prj)
    avant = _contenus(projet)

    with pytest.raises(ValueError, match="ESSAI.p02") as refus:
        pilote.jalonner("Q100-A1")
    assert _contenus(projet) == avant and pilote.etape == "Q100-sans"
    # Le calage, lui, continue : la phrase ne dit pas le contraire.
    assert "arrête" not in str(refus.value)


def test_une_geometrie_gardee_de_cote_n_arrete_pas_les_etapes(
        projet):  # noqa: F811
    """La copie de geometrie est faite une fois, a la preparation : une
    variante non declaree sous le numero suivant ne menace aucune etape."""
    _ecrire(projet / "ESSAI.g04", _geometrie("variante gardee"))
    _derouler(_pilote(projet, ("A1", "A2"), geometrie_override="g01",
                      nom_clone_geometrie="Geometrie_calage"), "Q10")

    assert [ph._lire_lignes(projet / f"ESSAI.p{n}")[0].strip()
            for n in ("02", "03", "04")] == [
        f"Plan Title=Q10{fin}" for fin in ("-sans", "-A1", "")]


TITRES = ["Q100-sans", "Q100-A1", "Q100-A2"]


def _relance(dossier, copie):
    """La relance du calage « Q100 », jouee sur une copie du projet : les
    fichiers qu'elle prend, ou son refus."""
    shutil.copytree(dossier, copie)
    pilote = _pilote(copie, ("A1", "A2"))
    pilote.etapes_prevues = TITRES
    try:
        pilote.preparer()
    except ValueError as e:
        return None, str(e)
    pris = set()
    for titre in TITRES:
        pilote.jalonner(titre)
        pris |= {f"ESSAI.p{pilote.plan_travail}", pilote.fichier_unsteady.name}
    return pris, None


@pytest.mark.parametrize("calages_d_avant", [0, 1, 2, 3])
def test_seuls_les_numeros_que_la_relance_prendra_la_font_refuser(
        projet, tmp_path_factory, calages_d_avant):  # noqa: F811
    """Chaque etape libere les fichiers de l'etape du meme nom du calage
    d'avant : la suivante prend ces numeros-la, pas les suivants."""
    copies = tmp_path_factory.mktemp("copies")
    for _ in range(calages_d_avant):
        _derouler(_pilote(projet, ("A1", "A2")), "Q100")
    pris, _ = _relance(projet, copies / "sans rien de cote")

    for nom in [f"ESSAI.{lettre}{n:02d}" for lettre in "pu"
                for n in range(2, 10)]:
        garde = projet / nom
        if garde.exists():
            continue
        _ecrire(garde, _plan("garde de cote", "01", "01", "02JAN2024,1200")
                if ".p" in nom else _flux("garde de cote", 1.0))
        refus = _relance(projet, copies / nom)[1]
        garde.unlink()
        assert (refus is not None) == (nom in pris), f"{nom} : {refus}"
        assert refus is None or nom in refus


def test_une_reprise_ne_compte_que_les_etapes_restantes(
        projet, monkeypatch):  # noqa: F811
    """Par la vraie commande : reprise au dernier apport, p04 garde de cote.
    Elle ne prend que p02 et p03 ; p03 garde de cote, lui, l'arrete."""
    import calage
    import parametres
    import pont_hecras
    from test_lancement_noyau import H, _cible, _classeur

    classeur = _classeur(projet, H, _cible(36), _cible(36))
    parametres.ecrire(classeur, {
        "Dossier_projet_HECRAS": str(projet), "Nom_projet": "ESSAI",
        "Plan_reference": "p01", "Prefixe_scenario": "Q100",
        "Premier_apport": "A2", "Nom_zone_2D": ZONE, "Version_HECRAS": "6.6"})

    class Prepare(Exception):
        pass

    def caler(pilote, *_, **__):
        pilote.activer_courant, pilote.sections_a_lire = False, ()
        pilote.preparer()
        raise Prepare("prepare")

    monkeypatch.setattr(calage, "caler", caler)
    for numero, issue, dit in (("03", ValueError, "ESSAI.p03"),
                               ("04", Prepare, "prepare")):
        garde = projet / f"ESSAI.p{numero}"
        _ecrire(garde, _plan("garde de cote", "01", "01", "02JAN2024,1200"))
        with pytest.raises(issue, match=dit):
            pont_hecras.commande_caler(SimpleNamespace(template=str(classeur)))
        garde.unlink()


# --- n° 24 (26/12/2026) : ne partent que les copies faites par la chaine -----

def _presents(dossier, lettre):
    return sorted(p.name for p in dossier.glob(f"ESSAI.{lettre}*"))


def test_relancer_un_calage_garde_la_geometrie_de_l_ingenieur(
        projet):  # noqa: F811
    """1er calage sur p01/g01 ; p01 rattache a g02 ; 2e calage : l'effacement
    du dernier ancien plan emportait g01 et son .hdf."""
    (projet / "ESSAI.g01.hdf").write_bytes(b"maillage")
    _derouler(_pilote(projet, ("A1", "A2")), "Q100")
    _ecrire(projet / "ESSAI.p01",
            _plan("reference", "02", "01", "02JAN2024,1200"))

    _derouler(_pilote(projet, ("A1", "A2")), "Q100")

    assert _presents(projet, "g") == ["ESSAI.g01", "ESSAI.g01.hdf",
                                      "ESSAI.g02"]
    assert "Geom File=g01" in (projet / "ESSAI.prj").read_text("cp1252")


def test_la_copie_de_geometrie_d_un_calage_precedent_part(
        projet):  # noqa: F811
    for _ in range(3):
        _derouler(_pilote(projet, ("A1", "A2"), geometrie_override="g01",
                          nom_clone_geometrie="Geometrie_calage"), "Q100")

    titres = [ph._lire_lignes(projet / n)[0].strip()
              for n in _presents(projet, "g") if ".bak" not in n]
    assert sorted(titres) == ["Geom Title=Geometrie_calage", "Geom Title=geom",
                              "Geom Title=geom de travail"]
    assert len(_presents(projet, "u")) == 5       # u01, u05, trois etapes


@pytest.mark.parametrize("titre_flux", ["crue de projet", "Q100"])
def test_le_plan_source_remplace_laisse_son_flux(
        projet, titre_flux):  # noqa: F811
    """L'ingenieur accepte que le plan final prenne la place de son plan : son
    hydrogramme et sa geometrie d'origine, eux, restent, meme si le flux porte
    le nom du plan."""
    _ecrire(projet / "ESSAI.p01", _plan("Q100", "01", "01", "02JAN2024,1200"))
    _ecrire(projet / "ESSAI.u01", _flux(titre_flux, 1.0))
    _derouler(_pilote(projet, ("A1", "A2"), plan_a_remplacer="p01"), "Q100")

    assert not (projet / "ESSAI.p01").exists()
    assert {"ESSAI.g01", "ESSAI.u01"} <= set(
        _presents(projet, "g") + _presents(projet, "u"))


@pytest.mark.parametrize("titre_flux, partage, part", [
    ("Q100", False, ["06"]), ("Q100", True, []), ("crue", False, [])])
def test_la_question_nomme_le_flux_qui_partira_avec_le_plan(
        projet, titre_flux, partage, part):  # noqa: F811
    """Un AUTRE plan de l'ingenieur porte le nom du plan final : ce que la
    question du lancement annonce est ce que le calage supprime."""
    _ecrire(projet / "ESSAI.p06", _plan("Q100", "01", "06", "02JAN2024,1200"))
    _ecrire(projet / "ESSAI.u06", _flux(titre_flux, 7.0))
    lignes = "Unsteady File=u06\r\nPlan File=p06\r\n"
    if partage:
        _ecrire(projet / "ESSAI.p07",
                _plan("variante", "01", "06", "02JAN2024,1200"))
        lignes += "Plan File=p07\r\n"
    with (projet / "ESSAI.prj").open("ab") as prj:
        prj.write(lignes.encode("cp1252"))

    annonces = noyau.flux_remplaces(
        noyau.lister_projet_hecras(projet / "ESSAI.prj"), ["06"], "Q100")
    _derouler(_pilote(projet, ("A1", "A2")), "Q100")

    assert annonces == part
    assert not (projet / "ESSAI.p06").exists()
    assert (projet / "ESSAI.u06").exists() is (not part)
