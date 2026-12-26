"""
Defauts mineurs releves pendant le remaniement du 10/11/2026 et corriges le
11/11/2026 : ce que le code DOIT faire dans chaque cas.

criteres.diagnostiquer
  - une alerte bloquante ne figure qu'UNE fois dans les alertes (celle du
    decalage qui excede la fenetre y figurait deux fois) ;
  - une forme non calculable parce que la serie porte des valeurs manquantes
    le DIT, au lieu d'annoncer une « serie constante » ;
  - un axe des temps qui n'est pas croissant est NOMME, au lieu de passer pour
    des fenetres qui « ne se recouvrent pas » ;
  - une serie vide, des longueurs qui ne s'accordent pas ou un pas de
    recalage nul levent une ValueError LISIBLE (c'etait IndexError, ou une
    erreur de numpy sans rapport avec la cause).
calage.caler
  - des listes d'apports, de sections et de cibles de longueurs differentes
    sont refusees AVANT tout calcul (elles etaient tronquees en silence).
pilote_hecras
  - un nom de reference line ecrit en cp1252 dans le .gNN.hdf est lu, au lieu
    de perdre son accent.
noyau.importer_hydrogrammes
  - un fichier qui n'est pas un Excel est refuse par une phrase, comme sa
    docstring le promet (c'etait zipfile.BadZipFile).
livrables.synthese
  - la note cite la version de ras-commander installee, pas « v0.99.1 ».
pilote_hecras.imposer_intervalle_apport, retarder_hydrogrammes
  - SANS nom de zone 2D, une condition limite presente dans PLUSIEURS zones
    est REFUSEE avant toute ecriture (decision de Cedric du 11/11/2026 : un
    refus, pas un avertissement). C'etait le bloc de la premiere zone
    rencontree qui etait reecrit, sans un mot.
criteres.diagnostiquer, encore
  - un manque de couverture plus court qu'un demi-pas de la cible n'est plus
    dit (il s'ecrivait « 0.0 h ne sont pas simulees (100 % de couverture) ») ;
    au-dela, la duree est dite en minutes sous six minutes et la part n'est
    jamais arrondie a « 100 % ».
pilote_hecras._recadencer_apports
  - un instant de plan mal forme est refuse AVANT toute ecriture (il l'etait
    apres la reecriture de toutes les conditions).
noyau.importer_hydrogrammes, encore
  - une source dont les formules n'ont jamais ete calculees par Excel est
    refusee par une phrase (ses colonnes passaient pour vides).
pont_hecras._appliquer_pentes
  - une pente saisie mais non retenue (0, hors plage, du texte) est DITE au
    journal, au lieu de ceder en silence a la pente du profil en long.
criteres.trapeze (audit du 26/12/2026, n° 4)
  - la chaine integre avec numpy 1 comme avec numpy 2 : le nom de la fonction
    de numpy ne se choisit qu'a un seul endroit.

    python -m pytest src/test_defauts_mineurs.py -q
"""
import sys
from pathlib import Path

import numpy as np
import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC.parent / "calage_apports"))

import calage  # noqa: E402
import criteres  # noqa: E402

T = np.arange(0.0, 24.01, 0.1)


def crue(t, pointe=100.0, montee=8.0):
    x = np.clip(t, 0.0, None) / montee
    return 5.0 + (pointe - 5.0) * x ** 3 * np.exp(3.0 * (1.0 - x))


Q = crue(T)


# --- criteres.diagnostiquer ---------------------------------------------------

def test_une_alerte_bloquante_ne_figure_qu_une_fois():
    """Un decalage de 11 h pour une fenetre jugee de 10,3 h : la crue de la
    cible culmine a 14 h, celle du calcul a 3 h."""
    t = np.linspace(0.0, 40.0, 401)

    def bosse(centre, largeur):
        return 5.0 + 95.0 / (1.0 + ((t - centre) / largeur) ** 2)

    d = criteres.diagnostiquer(t, bosse(14.0, 2.5), t, bosse(3.0, 1.0),
                               fenetre=(0.0, 10.3), decalage_fenetre_h=-11.0)

    decalage = [a for a in d.alertes if "excede la fenetre jugee" in a]
    assert len(decalage) == 1, d.alertes
    assert decalage[0] in d.alertes_bloquantes
    assert len(d.alertes) == len(set(d.alertes)), "une alerte est en double"
    # les bloquantes restent en queue des alertes
    assert d.alertes[-len(d.alertes_bloquantes):] == d.alertes_bloquantes


@pytest.mark.parametrize("trou_dans, attendu", [
    ("calcul", "valeurs manquantes dans le calcul"),
    ("cible", "valeurs manquantes dans la cible"),
])
def test_des_valeurs_manquantes_ne_passent_pas_pour_une_serie_constante(
        trou_dans, attendu):
    troue = Q.copy()
    troue[50] = np.nan
    cible, calcul = (troue, Q) if trou_dans == "cible" else (Q, troue)

    d = criteres.diagnostiquer(T, cible, T, calcul)

    forme = [a for a in d.alertes if a.startswith("forme non calculable")]
    assert forme == [f"forme non calculable ({attendu})"], d.alertes
    assert not d.converge


def test_une_serie_vraiment_constante_garde_son_message():
    d = criteres.diagnostiquer(T, Q, T, np.full_like(T, 7.0))

    assert "forme non calculable (serie constante)" in d.alertes


@pytest.mark.parametrize("serie, nom", [("cible", "de la cible"),
                                        ("calcul", "du calcul")])
def test_un_axe_des_temps_decroissant_est_nomme(serie, nom):
    a_l_envers = (T[::-1], Q[::-1])
    cible, calcul = ((a_l_envers, (T, Q)) if serie == "cible"
                     else ((T, Q), a_l_envers))

    d = criteres.diagnostiquer(*cible, *calcul)

    assert not d.converge
    dites = [a for a in d.alertes_bloquantes if "croissant" in a]
    assert len(dites) == 1 and nom in dites[0], d.alertes
    assert not any("ne se recouvrent" in a for a in d.alertes), (
        "le motif annonce n'est pas le bon : les fenetres se recouvrent")


@pytest.mark.parametrize("cas, arguments, mots", [
    ("cible vide", ([], [], T, Q), ("cible", "vide")),
    ("calcul vide", (T, Q, [], []), ("calcul", "vide")),
    ("cible : instants et debits", (T, Q[:-3], T, Q), ("cible", "241", "238")),
    ("calcul : instants et debits", (T, Q, T[:-1], Q), ("calcul", "240", "241")),
])
def test_une_entree_inexploitable_est_refusee_par_une_phrase(cas, arguments,
                                                             mots):
    with pytest.raises(ValueError) as erreur:
        criteres.diagnostiquer(*arguments)

    for mot in mots:
        assert mot in str(erreur.value), (cas, str(erreur.value))


@pytest.mark.parametrize("pas", [0, 0.0, -0.1, float("nan")])
def test_un_pas_de_recalage_nul_ou_negatif_est_refuse(pas):
    with pytest.raises(ValueError) as erreur:
        criteres.diagnostiquer(T, Q, T, Q, pas_h=pas)

    assert "pas de recalage" in str(erreur.value)


# --- calage.caler --------------------------------------------------------------

@pytest.mark.parametrize("apports, sections, nb_cibles", [
    (["A1", "A2"], ["S1"], 2),
    (["A1"], ["S1", "S2"], 2),
    (["A1", "A2"], ["S1", "S2"], 1),
])
def test_des_listes_de_longueurs_differentes_sont_refusees_avant_tout_calcul(
        apports, sections, nb_cibles):
    modele = calage.ModeleFictif(["A1", "A2"], ["S1", "S2"], T, [Q, 0.5 * Q])
    cibles = [(T, Q)] * nb_cibles

    with pytest.raises(ValueError) as erreur:
        calage.caler(modele, apports, sections, cibles,
                     journal=lambda *a, **k: None)

    texte = str(erreur.value)
    assert str(len(apports)) in texte and str(len(sections)) in texte
    assert str(nb_cibles) in texte
    assert modele.nb_calculs == 0, "un calcul a ete lance avant le refus"


# --- pilote_hecras ------------------------------------------------------------

@pytest.mark.parametrize("encodage", ["cp1252", "utf-8"])
def test_un_nom_de_reference_line_accentue_est_lu_sans_perdre_son_accent(
        tmp_path, encodage):
    h5py = pytest.importorskip("h5py")
    import pilote_hecras

    geometrie = tmp_path / "Essai.g01"
    geometrie.write_text("Geom Title=Essai\n", encoding="cp1252")
    noms = ["Pont de Béhobie", "S_Aval"]
    with h5py.File(str(geometrie) + ".hdf", "w") as h:
        groupe = h.create_group("Geometry/Reference Lines")
        attributs = np.array([(n.encode(encodage),) for n in noms],
                             dtype=[("Name", "S40")])
        groupe.create_dataset("Attributes", data=attributs)
        # Aucun point : toutes les lignes sont « sans trace », donc nommees.
        groupe.create_dataset("Polyline Info",
                              data=np.zeros((2, 4), dtype="i4"))
        groupe.create_dataset("Polyline Points",
                              data=np.zeros((0, 2), dtype="f8"))

    assert pilote_hecras.lignes_reference_sans_trace(geometrie) == noms


# --- livrables.synthese -------------------------------------------------------

def _note(monkeypatch, version):
    import livrables

    monkeypatch.setattr(livrables, "_version_ras_commander", lambda: version)
    diagnostic = criteres.diagnostiquer(T, Q, T, Q)
    return livrables.synthese("Essai", ["S1"], [diagnostic])


def test_la_note_cite_la_version_de_ras_commander_qui_a_tourne(monkeypatch):
    note = _note(monkeypatch, "0.117.0")

    assert "**ras-commander v0.117.0**" in note
    assert "0.99.1" not in note, "l'ancienne version en dur est restee"


def test_sans_version_connue_la_note_ne_l_invente_pas(monkeypatch):
    note = _note(monkeypatch, None)

    assert "**ras-commander**" in note
    assert "ras-commander v" not in note


def test_la_version_citee_est_celle_de_l_interpreteur():
    import livrables
    from importlib import metadata

    try:
        attendue = metadata.version("ras-commander")
    except metadata.PackageNotFoundError:
        attendue = None

    assert livrables._version_ras_commander() == attendue


# --- noyau.importer_hydrogrammes ----------------------------------------------

def _excel_des_objectifs(chemin):
    import openpyxl

    classeur = openpyxl.Workbook()
    feuille = classeur.active
    feuille.title = "Correspondance"
    feuille.append(["Nom_Apport (BC line)", "Nom_Section (reference line)",
                    "Pente_m_par_m"])
    feuille.append(["A1", "S1", None])
    feuille = classeur.create_sheet("Cibles")
    feuille.append(["Temps_h", "Cible_S1"])
    for t, q in ((0.0, 1.0), (1.0, 2.0)):
        feuille.append([t, q])
    classeur.save(chemin)
    return chemin


@pytest.mark.parametrize("contenu", [
    b"Temps_h;Cible_S1\n0;1\n1;2\n",                   # un .csv renomme
    b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 64,  # un .xls renomme
    b"",                                               # un fichier vide
])
def test_un_fichier_qui_n_est_pas_un_excel_est_refuse_par_une_phrase(
        tmp_path, contenu):
    pytest.importorskip("openpyxl")
    import noyau

    cible = _excel_des_objectifs(tmp_path / "donnees_calage.xlsx")
    avant = cible.read_bytes()
    source = tmp_path / "precedent.xlsx"
    source.write_bytes(contenu)

    with pytest.raises(ValueError) as erreur:
        noyau.importer_hydrogrammes(source, cible)

    assert "precedent.xlsx" in str(erreur.value)
    assert "Excel" in str(erreur.value)
    assert cible.read_bytes() == avant, "l'Excel du calcul a ete touche"
    assert not list(tmp_path.glob("*.precedent.xlsx"))


# --- pont_hecras._appliquer_pentes --------------------------------------------

class _Pilote:
    def __init__(self):
        self.pentes = {}


def _classeur_avec_pentes(chemin, pentes):
    import openpyxl

    classeur = openpyxl.Workbook()
    feuille = classeur.active
    feuille.title = "Correspondance"
    feuille.append(["Ordre", "Nom_Apport (BC line)",
                    "Nom_Section (reference line)", "Nom_Cible",
                    "Pente_m_par_m"])
    for i, (nom, pente) in enumerate(pentes.items(), start=1):
        feuille.append([i, nom, f"S{i}", f"Cible_S{i}", pente])
    classeur.save(chemin)
    return chemin


def test_une_pente_saisie_mais_non_retenue_est_dite_au_journal(
        tmp_path, monkeypatch, capsys):
    pytest.importorskip("openpyxl")
    import pont_hecras

    saisies = {"A1": 0.004, "A2": 0, "A3": "x", "A4": 2.5, "A5": None,
               "A6": "0,002", "A7": "  "}
    classeur = _classeur_avec_pentes(tmp_path / "donnees.xlsx", saisies)
    monkeypatch.setattr(pont_hecras, "_pentes_deduites",
                        lambda *a, **k: {nom: 0.01 for nom in saisies})
    pilote = _Pilote()

    pont_hecras._appliquer_pentes(pilote, classeur, list(saisies))

    # LES VALEURS APPLIQUEES NE CHANGENT PAS : seule la parole est ajoutee.
    assert pilote.pentes == {"A1": 0.004, "A2": 0.01, "A3": 0.01, "A4": 0.01,
                             "A5": 0.01, "A6": 0.002, "A7": 0.01}
    journal = capsys.readouterr().out
    for nom, saisie in (("A2", "0"), ("A3", "'x'"), ("A4", "2.5")):
        ligne = next(l for l in journal.splitlines()
                     if f"« {nom} »" in l and "pas retenue" in l)
        assert saisie in ligne
    for nom in ("A1", "A5", "A6", "A7"):
        assert not any(f"« {nom} »" in l and "pas retenue" in l
                       for l in journal.splitlines()), nom


# --- pilote_hecras : sans nom de zone 2D, pas de pari sur l'ordre du fichier ---

HORAIRE = [1.0, 2.0, 4.0, 8.0, 4.0, 2.0, 1.0, 1.0, 1.0, 1.0, 1.0]


def _unsteady_deux_zones(tmp_path):
    """« A1 » declare dans deux zones 2D, « A2 » dans une seule."""
    pytest.importorskip("ras_commander")
    import test_pilote_recadence as filet

    u = tmp_path / "ESSAI.u02"
    u.write_bytes(filet.unsteady(
        filet.bloc("A1", HORAIRE, "1HOUR", zone="Zone ancienne"),
        filet.bloc("A1", [10 * v for v in HORAIRE], "1HOUR", zone="Zone 2D"),
        filet.bloc("A2", HORAIRE, "1HOUR", zone="Zone 2D")))
    return u


def test_recadencer_sans_zone_un_nom_present_dans_deux_zones_est_refuse(
        tmp_path):
    import pilote_hecras

    u = _unsteady_deux_zones(tmp_path)
    avant = u.read_bytes()

    with pytest.raises(ValueError) as erreur:
        pilote_hecras.imposer_intervalle_apport(u, "A1", None,
                                                intervalle="6MIN")

    texte = str(erreur.value)
    assert "A1" in texte and "Zone ancienne" in texte and "Zone 2D" in texte
    assert "Nom_zone_2D" in texte
    assert u.read_bytes() == avant, "le fichier a ete modifie avant le refus"


def test_recadencer_avec_le_nom_de_la_zone_ecrit_dans_cette_zone(tmp_path):
    import pilote_hecras

    u = _unsteady_deux_zones(tmp_path)

    compte_rendu = pilote_hecras.imposer_intervalle_apport(
        u, "A1", "Zone 2D", intervalle="6MIN")

    assert compte_rendu["pic_avant"] == pytest.approx(80.0)
    ancienne = pilote_hecras.cartographier_hydrogrammes(u, "Zone ancienne")
    assert ancienne["A1"]["intervalle_h"] == pytest.approx(1.0), (
        "le bloc de l'autre zone a ete touche")
    assert pilote_hecras.cartographier_hydrogrammes(
        u, "Zone 2D")["A1"]["intervalle_h"] == pytest.approx(0.1)


def test_recadencer_sans_zone_un_nom_unique_passe_comme_avant(tmp_path):
    import pilote_hecras

    u = _unsteady_deux_zones(tmp_path)

    compte_rendu = pilote_hecras.imposer_intervalle_apport(
        u, "A2", None, intervalle="6MIN")

    assert compte_rendu["nb_apres"] == 101


def test_retarder_sans_zone_un_nom_present_dans_deux_zones_est_refuse(
        tmp_path):
    import pilote_hecras

    u = _unsteady_deux_zones(tmp_path)
    avant = u.read_bytes()

    with pytest.raises(ValueError) as erreur:
        pilote_hecras.retarder_hydrogrammes(u, 10, ["A2"])

    assert "A1" in str(erreur.value) and "Nom_zone_2D" in str(erreur.value)
    assert u.read_bytes() == avant, "le fichier a ete modifie avant le refus"


def test_retarder_avec_le_nom_de_la_zone_passe(tmp_path):
    import pilote_hecras

    u = _unsteady_deux_zones(tmp_path)

    # Le bloc de l'autre zone est retarde lui aussi (CAL-03, 16/12/2026).
    assert pilote_hecras.retarder_hydrogrammes(
        u, 10, ["A2"], "Zone 2D") == ["A1", "A1 (zone Zone ancienne)"]


# --- pilote_hecras : le retard de l'axe porte sur TOUTES les entrees de debit --
#
# CAL-03 (audit du 16/12/2026). retarder_hydrogrammes ne retardait que les
# hydrogrammes de la zone 2D nommee : ceux d'une autre zone 2D et ceux d'un bief
# 1D (sans nom de BC line) gardaient leurs heures, sans un mot. Leur crue
# arrivait alors trop tot par rapport aux autres entrees, ou HEC-RAS refusait
# une serie trop courte pour la fin de simulation repoussee.

BIEF_1D = ("Boundary Location=Riviere         ,Bief            ,1000    ,"
           "        ,                ,                ,                ,"
           "                                ,")


def _unsteady_zones_et_bief(tmp_path, intervalle_b="1HOUR"):
    pytest.importorskip("ras_commander")
    import test_pilote_recadence as filet

    u = tmp_path / "ESSAI.u02"
    bief = [BIEF_1D, "Interval=1HOUR", f"Flow Hydrograph= {len(HORAIRE)} "]
    bief += filet._tableau(HORAIRE) + ["DSS Path=", "Use DSS=False"]
    u.write_bytes(filet.unsteady(
        filet.bloc("A2", HORAIRE, "1HOUR", zone="Zone 2D"),
        filet.bloc("B", [3 * v for v in HORAIRE], intervalle_b, zone="Zone B"),
        bief))
    return u


def test_retarder_decale_aussi_les_autres_zones_et_les_biefs_1d(tmp_path):
    import pilote_hecras

    u = _unsteady_zones_et_bief(tmp_path)

    retardes = pilote_hecras.retarder_hydrogrammes(u, 10, ["A2"], "Zone 2D")

    from ras_commander import RasUnsteady
    a2, b, bief = (pilote_hecras.lire_hydrogramme_unsteady(u, debut, fin)
                   for _, debut, fin in RasUnsteady.identify_tables(
                       pilote_hecras._lire_lignes(u)))
    assert list(a2) == HORAIRE + [HORAIRE[-1]] * 10      # apport : prolonge
    assert list(b) == [3.0] * 10 + [3 * v for v in HORAIRE], (
        "l'hydrogramme de l'autre zone 2D n'a pas ete retarde")
    assert list(bief) == [1.0] * 10 + HORAIRE, (
        "l'hydrogramme du bief 1D n'a pas ete retarde")
    assert retardes == ["B (zone Zone B)", "Riviere Bief 1000"]


def test_retarder_refuse_un_pas_different_dans_une_autre_zone(tmp_path):
    import pilote_hecras
    import test_pilote_recadence as filet

    u = _unsteady_zones_et_bief(tmp_path, intervalle_b="15MIN")
    (tmp_path / "ESSAI.p01").write_bytes(filet.plan())
    p = pilote_hecras.PiloteHecRas(tmp_path, "ESSAI", "01",
                                   nom_zone_2d="Zone 2D")
    p.plan_travail, p.fichier_unsteady = "01", u
    p.carte = pilote_hecras.cartographier_hydrogrammes(u, "Zone 2D")
    avant = u.read_bytes()

    with pytest.raises(ValueError) as erreur:
        p.retarder(1.0, ["A2"])

    assert "heterogenes" in str(erreur.value)
    assert u.read_bytes() == avant, "le fichier a ete modifie avant le refus"


# --- calage : une grandeur NaN n'est jamais « dans les clous » (CAL-04) --------
#
# max(0.0, nan) rend 0.0, et nan / x ne depasse jamais 1 : une forme ou une
# pointe non calculable passait pour parfaite dans ecarts_normalises, donc
# admissible, et son rang (False, nan) ne pouvait plus etre deloge par un essai
# sain. concordance(), elle, restait juste.

NAN = float("nan")


@pytest.mark.parametrize("volume, pic, r", [
    (1.01, 1.00, NAN), (1.01, NAN, 0.99), (NAN, 1.00, 0.99)])
def test_une_grandeur_nan_n_est_pas_admissible(volume, pic, r):
    from types import SimpleNamespace
    config = calage.Configuration()
    diag = SimpleNamespace(rapport_volume=volume, rapport_pic=pic, r=r)

    assert not calage.admissible(diag, config)
    assert calage.ecart_combine(diag, config) == float("inf")


def test_un_essai_sain_deloge_un_essai_nan():
    from types import SimpleNamespace
    config = calage.Configuration()
    nan = SimpleNamespace(rapport_volume=1.01, rapport_pic=NAN, r=0.99)
    sain = SimpleNamespace(rapport_volume=1.06, rapport_pic=1.00, r=0.99)

    assert calage.rang_essai(sain, config) < calage.rang_essai(nan, config)


def test_un_essai_fini_garde_ses_ecarts():
    from types import SimpleNamespace
    config = calage.Configuration()
    diag = SimpleNamespace(rapport_volume=1.01, rapport_pic=0.99, r=0.99)

    assert calage.admissible(diag, config)
    assert calage.ecarts_normalises(diag, config)[2] == 0.0


# --- criteres : l'alerte de couverture ne dit plus « 0.0 h (100 %) » -----------

def _alertes_de_couverture(fin_du_calcul):
    """La cible va jusqu'a 24 h au pas de 6 min ; le calcul s'arrete avant."""
    t_calcul = np.append(T[T < fin_du_calcul - 1e-9], fin_du_calcul)
    diagnostic = criteres.diagnostiquer(T, Q, t_calcul, crue(t_calcul))
    return [a for a in diagnostic.alertes if "pas simulees" in a]


def test_un_manque_plus_court_qu_un_demi_pas_n_est_pas_une_alerte():
    # 1,2 min de moins que la cible, pour un pas de 6 min.
    assert _alertes_de_couverture(23.98) == []


def test_un_manque_de_quelques_minutes_est_dit_en_minutes():
    alertes = _alertes_de_couverture(23.93)      # 4,2 min de moins

    assert len(alertes) == 1
    assert alertes[0].startswith("4 min de la fenetre jugee")
    assert "0.0 h" not in alertes[0] and "(100 %" not in alertes[0]
    assert "(99.7 % de couverture)" in alertes[0]


def test_un_manque_d_une_heure_se_dit_comme_avant():
    alertes = _alertes_de_couverture(23.0)

    assert len(alertes) == 1
    assert alertes[0].startswith("1.0 h de la fenetre jugee ne sont pas "
                                 "simulees (96 % de couverture)")


@pytest.mark.parametrize("heures, attendu", [
    (1.25, "1.2 h"), (0.1, "0.1 h"), (0.07, "4 min"), (1 / 60, "1 min"),
    (0.005, "18 s"), (1e-7, "1 s")])
def test_une_duree_ne_se_dit_jamais_zero(heures, attendu):
    assert criteres._duree_dite(heures) == attendu


@pytest.mark.parametrize("part, attendu", [
    (0.93, "93 %"), (0.994, "99 %"), (0.997, "99.7 %"),
    (0.99999, "plus de 99.9 %")])
def test_une_couverture_incomplete_ne_se_dit_jamais_cent_pour_cent(
        part, attendu):
    assert criteres._part_dite(part) == attendu


# --- pilote_hecras : un instant de plan invalide, refuse avant d'ecrire --------

def test_un_instant_de_plan_invalide_est_refuse_avant_toute_ecriture(tmp_path):
    pytest.importorskip("ras_commander")
    pytest.importorskip("h5py")
    import test_pilote_recadence as filet

    rendu = filet.jouer_recadence("plan_a_l_instant_invalide", tmp_path)

    assert rendu["exception"].startswith("ValueError: instant « 99XYZ2024")
    assert rendu["inchange"], "le fichier a ete reecrit avant le refus"
    assert rendu["journal"] == []


# --- noyau.importer_hydrogrammes : des formules jamais calculees ---------------

@pytest.mark.parametrize("colonne", ["Temps_h", "Cible_S1"])
def test_une_source_aux_formules_jamais_calculees_est_refusee(
        tmp_path, colonne):
    pytest.importorskip("openpyxl")
    import openpyxl

    import noyau

    cible = _excel_des_objectifs(tmp_path / "donnees_calage.xlsx")
    avant = cible.read_bytes()
    source = _excel_des_objectifs(tmp_path / "precedent.xlsx")
    classeur = openpyxl.load_workbook(source)
    feuille = classeur["Cibles"]
    rang = 1 if colonne == "Temps_h" else 2
    feuille.cell(row=3, column=rang, value="=A2+1")   # jamais calculee
    classeur.save(source)

    with pytest.raises(ValueError) as erreur:
        noyau.importer_hydrogrammes(source, cible)

    texte = str(erreur.value)
    assert "formules" in texte and colonne in texte and "ligne 3" in texte
    assert "Excel" in texte
    assert cible.read_bytes() == avant, "l'Excel du calcul a ete touche"
    assert not list(tmp_path.glob("*.precedent.xlsx"))


def test_une_source_sans_formule_s_importe_comme_avant(tmp_path):
    pytest.importorskip("openpyxl")
    import noyau

    cible = _excel_des_objectifs(tmp_path / "donnees_calage.xlsx")
    source = _excel_des_objectifs(tmp_path / "precedent.xlsx")

    assert noyau.importer_hydrogrammes(source, cible)["importees"] == [
        "Cible_S1"]


# --- elaguer_projet.derives_orphelins : un listage du dossier -----------------
#
# Transposition C, point 18 (16/12/2026) : un listage du dossier par gabarit
# (treize) et un « exists » par fichier derive. Sur un partage, chaque appel
# coute quelques millisecondes. La reponse doit rester celle de l'ancien code,
# recopie ci-dessous.

import re  # noqa: E402
import runpy  # noqa: E402

import elaguer_projet  # noqa: E402


def _orphelins_avant(dossier, projet):
    """L'ancien elaguer_projet.derives_orphelins (jusqu'a 71366c6)."""
    orphelins = []
    for gabarit in elaguer_projet.DERIVES_PLAN:
        if gabarit == ".p{n}":
            continue
        motif = re.escape(gabarit).replace(r"\{n\}", r"(\d\d)")
        for chemin in sorted(dossier.glob(f"{projet}.*")):
            trouve = re.fullmatch(re.escape(projet) + motif, chemin.name)
            if trouve and not (dossier / f"{projet}.p{trouve.group(1)}").exists():
                orphelins.append(chemin)
    for chemin in sorted(dossier.glob("_compute_p[0-9][0-9].log")):
        numero = chemin.stem[len("_compute_p"):]
        if not (dossier / f"{projet}.p{numero}").exists():
            orphelins.append(chemin)
    return sorted(set(orphelins))


def test_derives_orphelins_liste_le_dossier_une_fois(tmp_path, monkeypatch):
    for n in range(1, 13):
        for suffixe in (".p{n}", ".p{n}.hdf", ".b{n}", ".x{n}", ".O{n}",
                        ".ic.o{n}", ".p{n}.computeMsgs.txt"):
            (tmp_path / f"Essai{suffixe.format(n=f'{n:02d}')}").write_text("")
        (tmp_path / f"_compute_p{n:02d}.log").write_text("")
    for n in (2, 5, 11):                       # plans retires
        (tmp_path / f"Essai.p{n:02d}").unlink()
    (tmp_path / "Essai.p20.snapshot.hdf").write_text("")   # plan jamais vu
    (tmp_path / "Autre.p05.hdf").write_text("")            # autre projet
    (tmp_path / "Essai.p07.hdf.bak").write_text("")        # hors gabarit
    attendu = _orphelins_avant(tmp_path, "Essai")
    assert len(attendu) == 3 * 6 + 1 + 3

    appels = {"glob": 0, "exists": 0}
    glob, exists = Path.glob, Path.exists

    def compter(nom, vrai):
        def appel(self, *a, **k):
            appels[nom] += 1
            return vrai(self, *a, **k)
        return appel
    monkeypatch.setattr(Path, "glob", compter("glob", glob))
    monkeypatch.setattr(Path, "exists", compter("exists", exists))
    obtenu = elaguer_projet.derives_orphelins(tmp_path, "Essai")
    monkeypatch.undo()

    assert obtenu == attendu
    assert appels == {"glob": 2, "exists": 0}


@pytest.mark.parametrize("present, absent", [("trapz", "trapezoid"),
                                             ("trapezoid", "trapz")])
def test_la_chaine_integre_avec_numpy_1_comme_avec_numpy_2(
        monkeypatch, present, absent):
    fonction = getattr(np, "trapezoid", None) or np.trapz
    monkeypatch.delattr(np, absent, raising=False)
    monkeypatch.setattr(np, present, fonction, raising=False)
    neuf = runpy.run_path(criteres.__file__)
    assert neuf["volume"]([0, 1, 2], [0, 10, 0], 0, 2) == pytest.approx(10)


def test_aucun_module_ne_choisit_lui_meme_l_integrale_de_numpy():
    fautifs = [f.name for f in sorted(SRC.rglob("*.py"))
               if f != Path(criteres.__file__) and f != Path(__file__)
               and re.search(r"np\.trap", f.read_text(encoding="utf-8"))]
    assert not fautifs
