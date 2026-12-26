"""
Une section ou une injection retracee garde son nom. Recharger les couches doit
rendre le trace du .gXX TEXTE, qui fait foi, et non celui du .gXX.hdf, perime
jusqu'au prochain pretraitement : la composition suivante reecrit dans la
geometrie ce que QGIS montre (audit du 26/12/2026, n° 25).

Les lignes du .hdf sont doublees (test_pont_lecture.jouer_modele) ; le texte est
lu pour de vrai.

    python -m pytest src/test_trace_du_texte.py -q
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("h5py")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_pont_lecture as filet  # noqa: E402


def _charger(tmp_path, capsys, sections, injections=(),
             ref=filet.HDF_REF, bc=filet.HDF_BC):
    """Reponse de la commande « modele » ; sections et injections : celles du
    texte, [(nom, points)]."""
    texte = ["Geom Title=essai", "Program Version=6.60"]
    for genre, objets in (("Reference", sections), ("BC", injections)):
        for nom, points in objets:
            texte += filet._objet(genre, nom, "Perimeter 1", points)
    filet.cas_modele("essai", texte=texte, ref=ref, bc=bc)
    try:
        return filet.jouer_modele("essai", tmp_path, capsys)["reponse"]
    finally:
        del filet.CAS_MODELE["essai"]


def _points(wkt):
    return [tuple(float(v) for v in p.split())
            for p in wkt[wkt.index("(") + 1:-1].split(",")]


@pytest.mark.parametrize("trace", [
    [(700, 0), (700, 800)],                    # deplacee
    [(100, 800), (100, 0)],                    # retournee : le debit change de signe
    [(100, 0), (100, 500)],                    # raccourcie
    [(100, 0), (300, 400), (100, 800)],        # coudee, memes extremites
])
def test_une_section_retracee_garde_son_nouveau_trace(
        tmp_path, capsys, trace):
    rendu = _charger(tmp_path, capsys, [("S1", trace)])

    assert [o["nom"] for o in rendu["sections"]] == ["S1"]
    assert _points(rendu["sections"][0]["wkt"]) == trace
    assert rendu["en_attente_pretraitement"] == ["S1"]


def test_l_ordre_et_les_autres_lignes_ne_bougent_pas(
        tmp_path, capsys):
    neuf = [(55, 100), (65, 200)]
    rendu = _charger(tmp_path, capsys,
                     [("S1", [(100, 0), (100, 800)])],
                     [("A2", [(400, 100), (410, 200)]), ("A1", neuf)])

    assert [o["nom"] for o in rendu["injections"]] == ["A1", "A2"]
    assert _points(rendu["injections"][0]["wkt"]) == neuf
    assert rendu["en_attente_pretraitement"] == ["A1"]


def test_un_ecart_d_ecriture_n_est_pas_un_nouveau_trace(
        tmp_path, capsys):
    """Le texte arrondit, et peut porter un point de plus sur la meme ligne :
    c'est le trace du .hdf, au chiffre pres, qui reste."""
    ref = [("S1", "LINESTRING (100.00004 0, 100 800)")]
    rendu = _charger(tmp_path, capsys,
                     [("S1", [(100, 0), (100, 400), (100, 800)])], ref=ref)

    assert _points(rendu["sections"][0]["wkt"]) == [(100.00004, 0), (100, 800)]
    assert rendu["en_attente_pretraitement"] == []


def test_deux_lignes_de_meme_nom_se_suivent_ensemble(tmp_path, capsys):
    """Un meme nom dans deux zones 2D : inchangees, elles restent ; l'une
    retracee, les deux viennent du texte."""
    a, b = [(100, 0), (100, 800)], [(900, 0), (900, 800)]
    ref = [("S1", "LINESTRING (100 0, 100 800)"),
           ("S1", "LINESTRING (900 0, 900 800)")]

    rendu = _charger(tmp_path, capsys, [("S1", b), ("S1", a)], ref=ref)
    assert [_points(o["wkt"]) for o in rendu["sections"]] == [a, b]
    assert rendu["en_attente_pretraitement"] == []

    neuf = [(950, 0), (950, 800)]
    rendu = _charger(tmp_path, capsys, [("S1", a), ("S1", neuf)], ref=ref)
    assert [_points(o["wkt"]) for o in rendu["sections"]] == [a, neuf]
    assert rendu["en_attente_pretraitement"] == ["S1"]
