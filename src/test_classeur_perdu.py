"""
Ce que noyau.preparer_classeur DOIT laisser derriere lui quand l'ecriture du
nouveau classeur echoue.

Defaut corrige le 11/11/2026. Recomposer met l'ancien classeur de cote
(« <nom>.precedent.xlsx ») PUIS ecrit le nouveau. Si cette ecriture echouait
(disque plein, droit refuse, partage reseau coupe), le classeur canonique
n'existait plus : la chaine ne trouvait plus de classeur, et la saisie de
l'ingenieur ne vivait plus que dans le fichier mis de cote. Or la composition
est AUTOMATIQUE : la suivante repartait d'un classeur absent, en ecrivait un
VIDE, et celle d'apres mettait ce vide de cote PAR-DESSUS la saisie. Deux
compositions apres l'echec, les hydrogrammes colles a la main etaient perdus.

Desormais un echec d'ecriture REMET EN PLACE le classeur mis de cote, puis
laisse remonter l'erreur.

    python -m pytest src/test_classeur_perdu.py -q
"""
import sys
from pathlib import Path
from unittest import mock

import openpyxl
import pandas as pd  # AVANT tout appel : les aides du filet posent un
#                      mock.patch.dict sur sys.modules, qui RETIRE a sa sortie
#                      ce qui a ete importe dedans ; numpy ne se recharge pas.
import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))

import controle_donnees  # noqa: E402  (meme raison que pandas)
import parametres  # noqa: E402  (idem)
import test_noyau_classeur as filet  # noqa: E402  (aides : composer, saisir)

noyau = filet.noyau

SAISIE = {"Temps_h": [0.0, 1.0, 2.0], "Cible_S1": [10.0, 20.0, 30.0]}


def _cibles(chemin):
    """{en-tete: valeurs non vides} de la feuille Cibles."""
    feuille = openpyxl.load_workbook(chemin)["Cibles"]
    return {c.value: [v for v in (feuille.cell(row=r, column=c.column).value
                                  for r in range(2, feuille.max_row + 1))
                      if v is not None]
            for c in feuille[1] if c.value}


def _saisie_presente(chemin):
    lues = _cibles(chemin)
    return all(lues.get(nom) == valeurs for nom, valeurs in SAISIE.items())


@pytest.fixture()
def classeur(tmp_path):
    """Un classeur compose, ou l'ingenieur a colle un hydrogramme."""
    chemin = filet.composer_avant(tmp_path)
    filet.saisir(chemin, SAISIE)
    assert _saisie_presente(chemin)
    return tmp_path, Path(chemin)


def _disque_plein(*a, **k):
    raise PermissionError("disque plein")


def test_un_echec_d_ecriture_laisse_le_classeur_en_place(classeur):
    dossier, chemin = classeur
    avant = chemin.read_bytes()

    rendu = filet.preparer(
        dossier, patchs=[mock.patch.object(pd, "ExcelWriter", _disque_plein)])

    assert rendu["exception"] == "PermissionError", "l'erreur doit remonter"
    assert chemin.exists(), (
        "le classeur canonique a disparu apres un echec d'ecriture.")
    assert chemin.read_bytes() == avant, "ce n'est plus le classeur d'avant."


def test_un_echec_apres_l_ecriture_du_classeur_rend_l_ancien(classeur):
    """Le .xlsx neuf est ecrit, puis le JSON des parametres echoue : un
    classeur neuf SANS ses parametres ne doit pas remplacer l'ancien."""
    dossier, chemin = classeur
    avant = chemin.read_bytes()

    rendu = filet.preparer(
        dossier, patchs=[mock.patch.object(parametres, "ecrire",
                                           _disque_plein)])

    assert rendu["exception"] == "PermissionError"
    assert chemin.read_bytes() == avant, "ce n'est plus le classeur d'avant."


def test_la_saisie_survit_a_deux_compositions_apres_un_echec(classeur):
    """Le scenario de la perte : echec, puis deux compositions automatiques."""
    dossier, chemin = classeur
    filet.preparer(
        dossier, patchs=[mock.patch.object(pd, "ExcelWriter", _disque_plein)])

    for _ in range(2):
        rendu = filet.preparer(dossier)
        assert "exception" not in rendu, rendu

    assert _saisie_presente(chemin), (
        "les hydrogrammes saisis ont ete perdus deux compositions apres "
        "l'echec d'ecriture.")


def test_une_composition_reussie_met_toujours_l_ancien_de_cote(classeur):
    dossier, chemin = classeur

    rendu = filet.preparer(dossier)

    assert "exception" not in rendu, rendu
    precedent = chemin.with_name(chemin.stem + ".precedent" + chemin.suffix)
    assert _saisie_presente(precedent) and _saisie_presente(chemin)


def test_sans_mise_de_cote_un_echec_ne_touche_a_rien(classeur):
    """Classeur ouvert dans Excel : le renommage est refuse, rien n'a bouge,
    il n'y a donc rien a remettre en place."""
    dossier, chemin = classeur

    def refuser(self, cible):
        raise PermissionError("[WinError 32] fichier ouvert dans Excel")

    rendu = filet.preparer(dossier, patchs=[
        mock.patch.object(Path, "replace", refuser),
        mock.patch.object(pd, "ExcelWriter", _disque_plein)])

    assert rendu["exception"] == "PermissionError"
    assert _saisie_presente(chemin)


# --- le JSON des parametres (16/12/2026) --------------------------------------
#
# parametres.ecrire reecrivait le JSON sur place : un echec en cours d'ecriture
# (disque plein, partage coupe) le laissait tronque, et la composition suivante
# repartait de parametres perdus. Il ecrit maintenant un fichier provisoire,
# puis le met a la place de l'ancien.

def test_un_echec_d_ecriture_laisse_l_ancien_json_entier(tmp_path, monkeypatch):
    classeur_x = tmp_path / "donnees.xlsx"
    parametres.ecrire(classeur_x, {"Premier_apport": "A2", "Prefixe_scenario": "R"})
    avant = parametres.chemin(classeur_x).read_bytes()
    ecrire_vrai = Path.write_text

    def coupe(self, texte, *a, **k):
        ecrire_vrai(self, texte[:10], *a, **k)
        raise OSError(28, "disque plein")
    monkeypatch.setattr(Path, "write_text", coupe)

    with pytest.raises(OSError):
        parametres.ecrire(classeur_x, {"Premier_apport": "A3"})
    monkeypatch.undo()

    assert parametres.chemin(classeur_x).read_bytes() == avant
    assert sorted(p.name for p in tmp_path.iterdir()) == ["donnees.json"]


def test_le_json_des_parametres_se_reecrit_en_entier(tmp_path):
    classeur_x = tmp_path / "donnees.xlsx"
    parametres.ecrire(classeur_x, {"Premier_apport": "A2", "Prefixe_scenario": "R"})
    parametres.ecrire_un(classeur_x, "Premier_apport", "A3")

    assert parametres.lire(classeur_x) == {"Premier_apport": "A3",
                                           "Prefixe_scenario": "R"}
    assert sorted(p.name for p in tmp_path.iterdir()) == ["donnees.json"]


# --- une section renommee ou retiree (26/12/2026, audit n° 19) ------------------
#
# Sa colonne quittait la feuille Cibles a la composition, et la suivante
# remplacait le « .precedent.xlsx » qui la portait encore. La saisie passe
# maintenant dans la feuille « Cibles_retirees », avec son temps.

S2 = [2.0, None, 8.0]


@pytest.fixture()
def deux_sections(classeur):
    dossier, chemin = classeur
    filet.saisir(chemin, {"Cible_S2": S2})
    return dossier, chemin


def _composer(dossier, *sections):
    rendu = filet.preparer(dossier, style="reel", paires=[
        (f"A{i}", s) for i, s in enumerate(sections, 1)])
    assert "exception" not in rendu, rendu


def _retirees(chemin):
    classeur_x = openpyxl.load_workbook(chemin)
    if "Cibles_retirees" not in classeur_x.sheetnames:
        return None
    return {c[0].value: [x.value for x in c[1:]]
            for c in classeur_x["Cibles_retirees"].columns}


def test_une_section_renommee_garde_son_hydrogramme(deux_sections):
    dossier, chemin = deux_sections

    for _ in range(3):                         # la composition est automatique
        _composer(dossier, "S1", "S2b")

    assert _cibles(chemin)["Cible_S2b"] == []
    assert _retirees(chemin) == {"Temps_h (Cible_S2)": [0, 1, 2],
                                 "Cible_S2": S2}
    dit = [m for _, m in controle_donnees.controler_template(chemin)
           if "Cibles_retirees" in m]
    assert len(dit) == 1 and "Cible_S2" in dit[0]
    assert (controle_donnees.FEUILLE_CIBLES_RETIREES
            == noyau.FEUILLE_CIBLES_RETIREES)


def test_le_nom_retabli_rend_l_hydrogramme(deux_sections):
    dossier, chemin = deux_sections
    _composer(dossier, "S1", "S2b")
    _composer(dossier, "S1")

    _composer(dossier, "S2", "S1")

    feuille = pd.read_excel(chemin, sheet_name="Cibles")
    assert [None if pd.isna(v) else v for v in feuille["Cible_S2"]] == S2
    assert _cibles(chemin)["Cible_S1"] == SAISIE["Cible_S1"]
    assert _retirees(chemin) is None


def test_sur_une_autre_base_de_temps_l_hydrogramme_reste_a_part(deux_sections):
    """Temps_h recolle entre-temps : rendre les debits les decalerait."""
    dossier, chemin = deux_sections
    _composer(dossier, "S1")
    filet.saisir(chemin, {"Temps_h": [0.0, 0.5, 1.0]})

    _composer(dossier, "S1", "S2")

    assert _cibles(chemin)["Cible_S2"] == []
    assert _retirees(chemin) == {"Temps_h (Cible_S2)": [0, 1, 2],
                                 "Cible_S2": S2}


def test_une_section_retiree_sans_saisie_ne_laisse_rien(classeur):
    dossier, chemin = classeur
    _composer(dossier, "S1")
    assert _retirees(chemin) is None


def _vider(chemin, entete):
    classeur_x = openpyxl.load_workbook(chemin)
    feuille = classeur_x["Cibles"]
    colonne = next(c.column for c in feuille[1] if c.value == entete)
    for ligne in range(2, feuille.max_row + 1):
        feuille.cell(row=ligne, column=colonne).value = None
    classeur_x.save(chemin)


def test_un_temps_h_efface_ne_fait_pas_perdre_l_hydrogramme(deux_sections):
    """Feuille Cibles videe entre-temps : rien ou le remettre, il reste a part."""
    dossier, chemin = deux_sections
    _vider(chemin, "Temps_h")
    _vider(chemin, "Cible_S1")
    _composer(dossier, "S1")

    for _ in range(2):
        _composer(dossier, "S1", "S2")

    assert _retirees(chemin)["Cible_S2"] == S2


def _corriger_retirees(chemin, entete, nouveau):
    """L'en-tete corrige a la main dans la feuille ; None : colonne otee."""
    classeur_x = openpyxl.load_workbook(chemin)
    feuille = classeur_x["Cibles_retirees"]
    cellule = next(c for c in feuille[1] if c.value == entete)
    if nouveau:
        cellule.value = nouveau
    else:
        feuille.delete_cols(cellule.column)
    classeur_x.save(chemin)


def test_l_en_tete_corrige_rend_l_hydrogramme_a_la_section_renommee(
        deux_sections):
    """S2 devient S2b, et l'ingenieur le dit dans la feuille des retirees :
    l'hydrogramme n'etait plus nulle part apres la composition suivante."""
    dossier, chemin = deux_sections
    _composer(dossier, "S1", "S2b")
    _corriger_retirees(chemin, "Cible_S2", "Cible_S2b")

    _composer(dossier, "S1", "S2b")

    assert _cibles(chemin)["Cible_S2b"] == [v for v in S2 if v is not None]
    assert _retirees(chemin) is None


@pytest.mark.parametrize("entete, nouveau, reste", [
    ("Cible_S2", "Cible_autre", {"Temps_h (Cible_autre)": [0, 1, 2],
                                 "Cible_autre": S2}),
    ("Temps_h (Cible_S2)", None, {"Temps_h (Cible_S2)": [None] * 3,
                                  "Cible_S2": S2}),
])
def test_une_feuille_des_retirees_retouchee_ne_perd_rien(
        deux_sections, entete, nouveau, reste):
    dossier, chemin = deux_sections
    _composer(dossier, "S1", "S2b")
    _corriger_retirees(chemin, entete, nouveau)

    for _ in range(2):
        _composer(dossier, "S1", "S2b")

    assert _retirees(chemin) == reste


def test_une_section_revenue_et_ressaisie_n_est_plus_annoncee(deux_sections):
    """S2 revient sur un autre temps : a recopier tant que sa colonne est
    vide, plus rien a dire une fois l'hydrogramme ressaisi."""
    dossier, chemin = deux_sections
    _composer(dossier, "S1")
    filet.saisir(chemin, {"Temps_h": [0.0, 0.5, 1.0]})
    _composer(dossier, "S1", "S2")

    def dits():
        return [m for _, m in controle_donnees.controler_template(chemin)
                if "Cibles_retirees" in m]

    assert len(dits()) == 1 and "Cible_S2" in dits()[0]
    assert "n'est plus a caler" not in dits()[0]

    filet.saisir(chemin, {"Cible_S2": [3.0, 60.0, 20.0]})
    assert dits() == []
