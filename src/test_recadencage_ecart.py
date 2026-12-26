"""
Le re-cadencage d'une condition limite NON CALEE doit dire ce qu'il change a
sa pointe, quand le pas de travail n'est pas un diviseur de son pas d'origine.

Decision de Cedric du 11/11/2026, apres diagnostic. L'interpolation lineaire
ne retrouve les valeurs d'origine A LEURS INSTANTS que si la nouvelle grille
contient l'ancienne (30 -> 6 min). Sinon (15 -> 6, 10 -> 6, 5 -> 6 min, ou un
pas de travail plus grossier), un point d'origine tombe entre deux points
neufs et il est rabote. Mesure sur des crues realistes : le VOLUME est
conserve a mieux que 0,03 %, mais la POINTE d'une crue eclair perd jusqu'a
2,5 % a 15 -> 6 min, et jusqu'a 12 % vers un pas de 30 min.

Le calcul n'est PAS change : on garde l'interpolation, et on AFFICHE l'ecart.
  - Les apports CALES ne sont pas concernes : le calage les reecrit en
    entier a chaque essai.
  - Sous SEUIL_ECART_RECADENCAGE (1 % de la pointe), une ligne d'information.
  - Au-dessus, la ligne porte « AVERTISSEMENT » : l'etape Suivi la montre
    alors sous sa banniere, au debut du calage (elle ne lit que la fin du
    journal ; la ligne y reste, elle).

    python -m pytest src/test_recadencage_ecart.py -q
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))

pytest.importorskip("ras_commander")

import pilote_hecras as ph  # noqa: E402
import test_pilote_recadence as filet  # noqa: E402  (fabrique des .u02)


def crue(duree_h, montee_h, pas_min, pointe=250.0, base=5.0):
    """Montee rapide, longue decrue ; echantillonnee au pas, au centieme."""
    t = np.arange(0, duree_h + 1e-9, pas_min / 60.0)
    x = t / montee_h
    return [round(float(v), 2)
            for v in base + (pointe - base) * x ** 3 * np.exp(3 * (1 - x))]


ECLAIR_15 = crue(8, 0.75, 15)        # pointe a 45 min, donnee a 15 min
LENTE_15 = crue(48, 12.25, 15)       # pointe a 12 h 15, donnee a 15 min
ECLAIR_30 = crue(8, 1.0, 30)         # donnee a 30 min : 6 min la divise


def _ecart_independant(valeurs, pas_avant, apres, pas_apres):
    """La meme mesure, refaite ici : les deux series lues lineairement."""
    t0 = np.arange(len(valeurs)) * pas_avant
    t1 = np.arange(len(apres)) * pas_apres
    instants = np.union1d(t0, t1[t1 <= t0[-1] + 1e-9])
    return float(np.max(np.abs(np.interp(instants, t1, apres)
                               - np.interp(instants, t0, valeurs))))


# --- la mesure, dans le compte rendu -----------------------------------------

def test_le_compte_rendu_mesure_l_ecart_a_la_serie_d_origine(tmp_path):
    u = tmp_path / "ESSAI.u02"
    u.write_bytes(filet.unsteady(filet.bloc("AMONT", ECLAIR_15, "15MIN")))

    cr = ph.imposer_intervalle_apport(u, "AMONT", None, intervalle="6MIN")

    carte = ph.cartographier_hydrogrammes(u, None)["AMONT"]
    apres = ph.lire_hydrogramme_unsteady(u, carte["debut"], carte["fin"])
    attendu = _ecart_independant(ECLAIR_15, 0.25, apres, 0.1)
    assert attendu > 5.0, "le cas doit raboter la pointe pour prouver quoi que ce soit"
    # au centieme pres : le fichier est ecrit avec deux decimales
    assert cr["ecart_max"] == pytest.approx(attendu, abs=0.011)


def test_un_pas_diviseur_ne_deplace_rien(tmp_path):
    u = tmp_path / "ESSAI.u02"
    u.write_bytes(filet.unsteady(filet.bloc("AMONT", ECLAIR_30, "30MIN")))

    cr = ph.imposer_intervalle_apport(u, "AMONT", None, intervalle="6MIN")

    assert cr["ecart_max"] == pytest.approx(0.0, abs=1e-9)
    assert cr["pic_apres"] == pytest.approx(cr["pic_avant"])


# --- l'affichage --------------------------------------------------------------

def _journal(tmp_path, blocs, pas_h, apports=None, plan=None):
    cas = dict(u=filet.unsteady(*blocs), pas=pas_h)
    if apports:
        cas["apports"] = apports
    if plan:
        cas["p"] = plan
    pilote = filet._pilote(tmp_path / "jeu", cas)
    sortie = io.StringIO()
    with contextlib.redirect_stdout(sortie):
        pilote._recadencer_apports()
    return [ligne for ligne in sortie.getvalue().splitlines()
            if "pointe" in ligne]


def test_une_condition_non_calee_rabotee_est_un_avertissement(tmp_path):
    lignes = _journal(tmp_path, [filet.bloc("AMONT", ECLAIR_15, "15MIN")], 0.1)

    assert len(lignes) == 1
    ligne = lignes[0]
    assert "AVERTISSEMENT" in ligne and "« AMONT »" in ligne
    assert "15 min" in ligne and "6 min" in ligne
    # les deux pointes et l'ecart, en clair
    assert f"{max(ECLAIR_15):.2f}" in ligne
    assert "%" in ligne


def test_sous_le_seuil_l_ecart_est_dit_sans_avertissement(tmp_path):
    lignes = _journal(tmp_path, [filet.bloc("AMONT", LENTE_15, "15MIN")], 0.1)

    assert len(lignes) == 1
    assert "AVERTISSEMENT" not in lignes[0]
    assert "« AMONT »" in lignes[0] and "%" in lignes[0]


def test_un_pas_diviseur_ne_dit_rien(tmp_path):
    assert _journal(tmp_path, [filet.bloc("AMONT", ECLAIR_30, "30MIN")],
                    0.1) == []


def test_un_apport_cale_ne_dit_rien(tmp_path):
    """Le calage le reecrit en entier : son re-cadencage ne compte pas."""
    lignes = _journal(tmp_path, [filet.bloc("SUH01", ECLAIR_15, "15MIN")],
                      0.1, apports=["SUH01"])

    assert lignes == []


def test_seule_la_condition_non_calee_est_signalee(tmp_path):
    lignes = _journal(tmp_path, [filet.bloc("AMONT", ECLAIR_15, "15MIN"),
                                 filet.bloc("SUH01", ECLAIR_15, "15MIN")],
                      0.1, apports=["SUH01"])

    assert len(lignes) == 1 and "« AMONT »" in lignes[0]


def test_un_pas_de_travail_plus_grossier_est_signale(tmp_path):
    """Cible a 30 min, condition amont a 6 min : c'est le cas le plus severe."""
    fine = crue(8, 0.75, 6)
    lignes = _journal(tmp_path, [filet.bloc("AMONT", fine, "6MIN")], 0.5)

    assert len(lignes) == 1 and "AVERTISSEMENT" in lignes[0]


def test_le_seuil_est_un_pour_cent_de_la_pointe():
    assert ph.SEUIL_ECART_RECADENCAGE == 0.01


# --- debits ecrits avec tous les chiffres que le champ tient (audit, P6) -----
#
# _table_debits ecrivait chaque debit en .2f : 0,0537 devenait 0,05 et 0,004
# devenait 0, et le controle apres ecriture (pas et nombre de valeurs) disait
# « conforme ». Un champ fait 8 caracteres sans separateur : on y ecrit le plus
# de chiffres significatifs qui tiennent, et la serie RELUE du fichier est
# comparee a la serie demandee.

PETITS = [0.0, 0.004, 0.0537, 0.1249, 0.3333, 1.23456, 12.3456, 0.0537,
          0.004, 0.0]


def _relire(ligne):
    return [float(ligne[i:i + 8]) for i in range(0, len(ligne), 8)]


def test_un_petit_debit_garde_ses_chiffres():
    ligne = ph._table_debits(PETITS)[0]

    assert len(ligne) == 80
    assert _relire(ligne) == pytest.approx(PETITS, rel=1e-6, abs=1e-7)


@pytest.mark.parametrize("valeur", [
    0.0001234, 0.987654321, 9.87654321, 98.7654321, 987.654321, 98765.4321,
    9876543.21, 98765432.1, -0.0537, -1234.5678])
def test_chaque_debit_tient_dans_son_champ_au_plus_pres(valeur):
    champ = ph._table_debits([valeur])[0]

    assert len(champ) == 8
    # Pire cas : « -1234.57 », 1,8e-6 relatif ; le champ ne tient pas mieux.
    assert float(champ) == pytest.approx(valeur, rel=5e-6, abs=1e-6)


# Comme HEC-RAS : un entier sans point (« 68000 »), seulement les decimales
# utiles. Deux champs ne se collent que lorsqu'il le faut.
@pytest.mark.parametrize("valeur, champ", [
    (5.0, "       5"), (0.0537, "   .0537"), (12.5, "    12.5"),
    (1 / 3, ".3333333"), (0.0, "       0"), (-0.0537, "  -.0537"),
    (68000.0, "   68000"), (0.004, "    .004"), (100000.0, "  100000")])
def test_un_debit_s_ecrit_sans_zero_inutile(valeur, champ):
    assert ph._table_debits([valeur]) == [champ]


def test_un_debit_trop_grand_pour_le_champ_est_refuse():
    with pytest.raises(ValueError):
        ph._table_debits([123456789.0])


def test_un_petit_apport_recadence_relu_vaut_le_demande(tmp_path):
    u = tmp_path / "ESSAI.u02"
    # Ecrits a cinq decimales : la fabrique du filet ecrit en .2f.
    u.write_bytes(filet.unsteady(filet.bloc(
        "A1", [f"{v:8.5f}" for v in PETITS], "1HOUR")))

    ph.imposer_intervalle_apport(u, "A1", filet.ZONE, intervalle="6MIN")

    info = ph.cartographier_hydrogrammes(u, filet.ZONE)["A1"]
    relues = ph.lire_hydrogramme_unsteady(u, info["debut"], info["fin"])
    assert relues[::10] == pytest.approx(PETITS, rel=1e-6, abs=1e-7), (
        "les valeurs d'origine ne sont pas retrouvees a leurs instants")


def test_une_ecriture_qui_perd_des_chiffres_est_refusee_et_defaite(
        tmp_path, monkeypatch):
    u = tmp_path / "ESSAI.u02"
    u.write_bytes(filet.unsteady(filet.bloc("A1", PETITS, "1HOUR")))
    avant = u.read_bytes()
    monkeypatch.setattr(ph, "_table_debits", lambda valeurs: [
        "".join(f"{v:8.2f}" for v in valeurs[i:i + 10])
        for i in range(0, len(valeurs), 10)])

    with pytest.raises(ValueError) as erreur:
        ph.imposer_intervalle_apport(u, "A1", filet.ZONE, intervalle="6MIN")

    assert "A1" in str(erreur.value) and "relu" in str(erreur.value)
    assert u.read_bytes() == avant, "le fichier n'a pas ete remis en l'etat"


# --- l'apport de chaque essai garde ses chiffres (appliquer_facteur) ---------
#
# appliquer_facteur ecrivait par RasUnsteady.write_table_to_file, dont le
# formateur (ras-commander 0.124.0) arrondit a deux decimales : 0,0537 devenait
# « 0.05 », 0,004 « 0.00 », a chaque essai. Il ecrit maintenant par
# _table_debits, et relit ce qu'il a ecrit.

ESSAI = [0.0, 0.004, 0.0537, 0.31, 1.25, 7.5, 12.3456, 3.3333, 0.0537, 0.004,
         0.002]


def _pilote_d_essai(tmp_path, accent=False):
    nom = "Écluse" if accent else "A1"
    u = tmp_path / "ESSAI.u02"
    u.write_bytes(filet.unsteady(filet.bloc(nom, [1.0] * len(ESSAI), "1HOUR")))
    (tmp_path / "ESSAI.prj").write_bytes(b"Proj Title=Essai\r\nUnsteady File=u02\r\n")
    p = ph.PiloteHecRas(tmp_path, "ESSAI", "01")
    p.fichier_unsteady = u
    p.carte = ph.cartographier_hydrogrammes(u, filet.ZONE)
    p.originaux = {nom: np.array(ESSAI)}
    return p, nom


def _relu(p, nom):
    info = ph.cartographier_hydrogrammes(p.fichier_unsteady, filet.ZONE)[nom]
    return ph.lire_hydrogramme_unsteady(p.fichier_unsteady, info["debut"],
                                        info["fin"])


def test_l_apport_d_un_essai_garde_ses_petites_valeurs(tmp_path):
    p, nom = _pilote_d_essai(tmp_path)

    p.appliquer_facteur(nom, 1.0)

    assert _relu(p, nom) == pytest.approx(ESSAI, rel=1e-6, abs=1e-7)


def test_l_ancienne_et_la_nouvelle_ecriture_s_accordent_a_0_005_pres(tmp_path):
    from ras_commander import RasUnsteady
    formater = getattr(RasUnsteady, "_format_fixed_width_value", None)
    if formater is None:
        pytest.skip("formateur de ras-commander absent de cette version")
    p, nom = _pilote_d_essai(tmp_path)

    p.appliquer_facteur(nom, 2.0)

    ancienne = np.array([float(formater(2.0 * v)) for v in ESSAI])
    nouvelle = _relu(p, nom)
    assert np.max(np.abs(nouvelle - ancienne)) <= 0.005
    assert nouvelle == pytest.approx(2.0 * np.array(ESSAI), rel=1e-6, abs=1e-7)


def test_l_apport_d_un_essai_garde_l_accent_et_l_encodage(tmp_path):
    p, nom = _pilote_d_essai(tmp_path, accent=True)
    avant = p.fichier_unsteady.read_bytes()

    p.appliquer_facteur(nom, 1.0)

    apres = p.fichier_unsteady.read_bytes()
    assert "Écluse".encode("cp1252") in apres and b"\r\n" in apres
    assert apres.count(b"\r\n") == avant.count(b"\r\n")


# --- la forme tenue au-dela de la cible est dite (26/12/2026, n° 26) ------------

def test_le_dernier_debit_tenu_au_dela_de_la_cible_est_dit_une_fois(
        tmp_path, capsys):
    p, _ = _pilote_d_essai(tmp_path)
    p.originaux["A1"] = np.zeros(25)
    fin = 24.0                                             # au pas horaire
    capsys.readouterr()

    p.definir_forme("A1", [0, fin], [0, 48])               # couvre tout
    p.definir_forme("A1", [0, fin / 2, fin * 0.75], [0, 100, 0])   # retombee
    assert capsys.readouterr().out == ""

    for _ in range(2):                                     # a chaque essai
        p.definir_forme("A1", [0, fin / 4, fin / 2], [0, 100, 48])
    dit = capsys.readouterr().out
    assert dit.count("garde son dernier debit (48.00 m3/s)") == 1
    # LA FORME, ELLE, NE CHANGE PAS.
    assert p.originaux["A1"][-1] == pytest.approx(48.0)
