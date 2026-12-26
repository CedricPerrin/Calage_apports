"""
Des apports justes, ou un arret qui le dit. Audit du 24/12/2026 : M2 (duree
simulee trop courte), M3 (alerte bloquante ignoree par la boucle), M7 (pointe
cible du profil en long), M9 (prolonger par des zeros), M10 (pente au droit
d'un apport), m2 (pointe d'une cible au quart d'heure), m5 (parametre
illisible), m6 (bilan de masse du tableau de bord), m12 (outil de secours).

Aucun HEC-RAS : une riviere lineaire, aux apports connus d'avance.

    python -m pytest src/test_apports_justes.py -q
"""
import json
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC.parent / "calage_apports"))

import calage as cg  # noqa: E402
import criteres  # noqa: E402
import noyau  # noqa: E402
import pont_hecras as pont  # noqa: E402

T = np.round(np.arange(0.0, 60.0 + 1e-9, 0.1), 10)
APPORTS, SECTIONS = ["A1", "A2", "A3", "A4"], ["S1", "S2", "S3", "S4"]
VRAIS = dict(zip(APPORTS, (100.0, 30.0, 40.0, 50.0)))      # pointes, m3/s
TRANSFERT = (2.0, 8.0, 18.0, 30.0)                         # h, dans les cibles


def _retarder(q, heures):
    return np.interp(T - heures, T, q, left=q[0])


def _crue(pointe):
    x = np.clip((T - 2.0) / 4.0, 0.0, None)
    return pointe * np.where(x > 0, x ** 3 * np.exp(3 * (1 - x)), 0.0)


class Riviere(cg.Modele):
    """
    Quatre apports, quatre sections, propagation pure. amont : pointe de la
    crue d'une entree non calee, en plus de 2 m3/s de base.
    """

    def __init__(self, transfert=TRANSFERT, arrets=None, amont=0.0):
        self.transfert, self.arrets = transfert, arrets or {}
        self.amont = 2.0 + _crue(amont)
        self.formes = {a: np.zeros_like(T) for a in APPORTS}
        self.facteurs = dict.fromkeys(APPORTS, 0.0)
        self.duree = 60.0
        self.calculs = []

    def preparer(self): pass
    def jalonner(self, etape): return None
    def conclure(self, etape): return None
    def retarder(self, heures, apports): return None

    def limiter_duree(self, heures):
        voulue = min(float(heures), 60.0)
        if abs(voulue - self.duree) < 1e-9:
            return None
        self.duree = voulue
        return voulue

    def appliquer_facteur(self, nom, facteur):
        self.facteurs[nom] = float(facteur)

    def definir_forme(self, nom, temps, debits):
        self.formes[nom] = np.interp(T, temps, debits)

    def forme_apport(self, nom):
        return T, self.formes[nom]

    def calculer(self):
        fin = min(self.duree, self.arrets.get(len(self.calculs), 60.0))
        self.calculs.append(fin)
        self.sorties = {}
        for k, section in enumerate(SECTIONS):
            q = _retarder(self.amont, self.transfert[k])
            for j, a in enumerate(APPORTS[:k + 1]):
                q = q + self.facteurs[a] * _retarder(
                    self.formes[a], self.transfert[k] - self.transfert[j])
            self.sorties[section] = (T[T <= fin + 1e-9], q[T <= fin + 1e-9])
        return cg.ResultatCalcul(reussi=True, bilan_masse_pct=0.02)

    def lire_section(self, section):
        return self.sorties[section]


def _entrees(transfert):
    """Les apports vrais, a l'heure ou l'onde de l'amont passe devant eux."""
    return {a: _retarder(_crue(VRAIS[a]), transfert[k])
            for k, a in enumerate(APPORTS)}


def _cibles(**reglages):
    vrai = Riviere(**reglages)
    for a, forme in _entrees(TRANSFERT).items():
        vrai.formes[a], vrai.facteurs[a] = forme, 1.0
    vrai.calculer()
    return [vrai.lire_section(s) for s in SECTIONS]


@pytest.fixture(scope="module")
def cibles():
    return _cibles()


def _caler(modele, cibles, **reglages):
    journal = []
    resultat = cg.caler(modele, APPORTS, SECTIONS, cibles,
                        cg.Configuration(**reglages), journal=journal.append)
    return resultat, "\n".join(journal)


def _volume(q):
    return float(criteres.trapeze(q, T))


# --- M2 : la duree simulee --------------------------------------------------

@pytest.mark.parametrize("lenteur_h", [0.0, 1.5, 2.5, 4.0])
def test_un_modele_plus_lent_que_les_cibles_garde_ses_volumes(cibles,
                                                              lenteur_h):
    """A 2,5 h de retard par troncon, A4 perdait 10 % de volume ; a 4 h, 57 %."""
    transfert = [t + lenteur_h * k for k, t in enumerate(TRANSFERT)]
    modele = Riviere(transfert)
    resultat, _ = _caler(modele, cibles)

    assert resultat.conforme, resultat.motif
    for a in APPORTS:
        assert _volume(modele.formes[a]) == pytest.approx(
            _volume(_crue(VRAIS[a])), rel=0.02), a


def test_la_marge_suffit_quand_le_modele_suit_les_cibles(cibles):
    """Rien d'allonge ni de refait : les durees d'avant, cinq calculs."""
    modele = Riviere()
    _caler(modele, cibles)
    assert modele.calculs == pytest.approx([60.0, 26.4, 36.4, 48.4, 48.4],
                                           abs=0.11)


def test_un_residuel_coupe_est_refait_plus_long(cibles):
    """Le retard ne se voit qu'une fois A1 cale : son calcul est refait."""
    transfert = [t + 6.0 * (k > 0) for k, t in enumerate(TRANSFERT)]
    modele = Riviere(transfert)
    resultat, journal = _caler(modele, cibles)

    assert "memes apports" in journal
    assert resultat.conforme, resultat.motif
    assert resultat.nb_calculs == len(modele.calculs)
    assert _volume(modele.formes["A2"]) == pytest.approx(
        _volume(_crue(VRAIS["A2"])), rel=0.02)


# --- M3 : une fenetre non simulee arrete la recherche -----------------------

def test_un_essai_couvert_a_moitie_n_est_pas_retenu(cibles):
    """Arrete a 12 h pour une fenetre jugee jusqu'a 18,4 h : 100 / 100 / 100,
    « concordance atteinte », et l'apport suivant a 149 m3/s au lieu de 50."""
    modele = Riviere(arrets={1: 12.0})
    resultat, journal = _caler(modele, cibles)

    assert [a.nom_apport for a in resultat.apports] == ["A1"]
    assert not resultat.apports[0].valide
    assert "allonger la simulation" in resultat.motif
    assert "concordance atteinte" not in journal
    assert len(modele.calculs) == 2


# --- M7, m6 : les livrables -------------------------------------------------

def test_la_cible_du_profil_se_lit_a_son_heure(monkeypatch, tmp_path):
    """Cibles en avance de 6 h : la figure lisait la cible apres sa pointe."""
    import livrables

    avance = [(t, np.interp(t + 6.0, t, q)) for t, q in _cibles(amont=100.0)]
    resultat, _ = _caler(Riviere(amont=100.0), avance)
    assert resultat.apports[0].decalage_fenetre_h == pytest.approx(6.0, abs=.2)
    recu = {}
    monkeypatch.setattr(livrables, "figure_profil_en_long",
                        lambda *a, **k: recu.update(k) or "profil.png")
    cg._profil_en_long_final([], resultat, SECTIONS, APPORTS, tmp_path,
                             None, [0, 1, 2, 3], None)
    assert recu["pics_cible"] == pytest.approx(
        [float(np.max(q)) for _, q in avance])


def test_le_tableau_de_bord_porte_le_bilan_de_masse(cibles, tmp_path):
    pd = pytest.importorskip("pandas")
    modele = Riviere()
    resultat, _ = _caler(modele, cibles)
    cg.produire_livrables_finaux(resultat, modele, tmp_path)
    tableau = pd.read_excel(tmp_path / "tableaux_calage.xlsx")
    assert list(tableau["Bilan masse (%)"]) == [0.02] * 4


def test_l_outil_de_secours_exige_un_dt_par_apport(tmp_path):
    """m12 : il les lisait au journal, puis jugeait sans eux."""
    import inspect

    import reconstruire_livrables as secours

    journal = tmp_path / "calage.log"
    journal.write_text("(decalage retenu -7.20 h)\n    hydrogramme principal "
                       "3.10 h -> 18.40 h\n", encoding="utf-8")
    assert secours.fenetres_et_decalages_du_journal(journal) == (
        [(3.1, 18.4)], [-7.2])
    assert inspect.getsource(secours.main).count(
        "decalage_fenetre_h=decalages[i]") == 2


# --- m2, m5 : ce qui est lu dans le classeur --------------------------------

@pytest.mark.parametrize("minutes, attendu", [
    (10, 5), (15, 5), (20, 5), (30, 6), (60, 6), (6, 6), (3, 3)])
def test_la_pointe_saisie_reste_sur_la_grille(minutes, attendu):
    t = np.arange(0, 48 + 1e-9, minutes / 60)
    for pointe in range(len(t) // 3, len(t) // 3 + 5):
        q = 100.0 * np.exp(-((t - t[pointe]) / 0.5) ** 2)
        lu_t, lu_q, _ = criteres.normaliser_entree(t, q)
        assert lu_q.max() == pytest.approx(100.0)
        assert 60 * criteres.pas_serie_h(lu_t) == pytest.approx(attendu)


@pytest.mark.parametrize("saisi, lu, dit", [
    ("2,5", 2.5, False), ("2.5", 2.5, False), (3, 3.0, False),
    ("", 5.0, False), (None, 5.0, False), ("1 %", 5.0, True),
    ("30h", 5.0, True)])
def test_un_parametre_illisible_se_dit(saisi, lu, dit, capsys):
    assert pont._nombre_parametre({"X": saisi}, "X", 5.0) == lu
    assert ("AVERTISSEMENT" in capsys.readouterr().out) is dit


# --- M9 : prolonger par des zeros -------------------------------------------

def test_les_zeros_partent_de_la_fin_de_chaque_colonne(tmp_path):
    """S1 finit a 2 h, S2 a 3 h : le trou de S1 devenait une rampe."""
    chemin = tmp_path / "donnees.xlsx"
    classeur = openpyxl.Workbook()
    feuille = classeur.active
    feuille.title = "Cibles"
    feuille.append(["Temps_h", "Cible_S1", "Cible_S2", "Cible_S3"])
    for h in range(4):
        feuille.append([h, 10.0 if h <= 2 else None, 20.0, None])
    classeur.save(chemin)

    bilan = noyau.prolonger_cibles(chemin, 5.0)

    lignes = list(openpyxl.load_workbook(chemin)["Cibles"].iter_rows(
        min_row=2, max_col=4, values_only=True))
    assert [l[0] for l in lignes] == [0, 1, 2, 3, 4, 5]
    assert [l[1] for l in lignes] == [10, 10, 10, 0, 0, 0]
    assert [l[2] for l in lignes] == [20, 20, 20, 20, 0, 0]
    # Une colonne jamais saisie le reste : des zeros la diraient remplie.
    assert [l[3] for l in lignes] == [None] * 6
    assert bilan["colonnes"] == ["Cible_S1", "Cible_S2"]
    assert noyau.prolonger_cibles(chemin, 5.0)["colonnes"] == []


# --- M10 : la pente au droit d'un apport ------------------------------------

@pytest.mark.parametrize("sens, origine", [
    ("amont_aval", 0.0), ("aval_amont", 0.0), ("amont_aval", 5000.0),
    ("amont_aval", -3000.0), ("aval_amont", 1200.0)])
def test_la_pente_ne_depend_ni_du_trace_ni_de_l_origine(
        tmp_path, capsys, sens, origine):
    """Riviere de 10 km : 2 % sur les 3 premiers, 0,1 % ensuite."""
    h5py = pytest.importorskip("h5py")
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import LineString

    import geometrie as geo

    x, y = np.meshgrid(np.arange(-100, 10101, 20.0), np.arange(-60, 61, 20.0))
    x, y = x.ravel(), y.ravel()
    with h5py.File(tmp_path / "M.g01.hdf", "w") as h:
        g = h.require_group("Geometry/2D Flow Areas/Zone")
        g["Cells Minimum Elevation"] = np.where(
            x < 3000, 100 - 0.02 * x, 40 - 0.001 * (x - 3000))
        g["Cells Center Coordinate"] = np.column_stack([x, y])
        g["Perimeter"] = np.array([[-110, -70], [10110, -70], [10110, 70],
                                   [-110, 70]], float)
    axe = LineString([(0, 0), (10000, 0)][::1 if sens == "amont_aval" else -1])
    gpd.GeoDataFrame({"nom": ["axe"]}, geometry=[axe], crs=2154).to_file(
        tmp_path / "axe.shp")
    lignes = gpd.GeoDataFrame(
        {"nom": ["A1", "A2"]}, crs=2154,
        geometry=[LineString([(m, -30), (m, 30)]) for m in (1000, 8000)])
    pk = geo.calculer_pk(lignes, axe, pk_origine=origine, sens=sens)

    pont.main(["pentes", "--geometrie", str(tmp_path / "M.g01.hdf"),
               "--axe", str(tmp_path / "axe.shp"), "--zone", "Zone",
               "--sens", sens, f"--pk-origine={origine}", "--pk-apports",
               json.dumps(dict(zip(pk["nom"], pk["pk_m"])))])

    reponse = json.loads([l for l in capsys.readouterr().out.splitlines()
                          if l.startswith("{")][-1])
    # Majoree de 20 % (geometrie.MAJORATION_PENTE).
    assert reponse["pentes"] == pytest.approx({"A1": 0.024, "A2": 0.0012},
                                              rel=0.02)


def test_la_fenetre_transmet_sa_convention_de_pk(monkeypatch, tmp_path):
    (tmp_path / "E.g01.hdf").touch()
    recu = []
    monkeypatch.setattr(noyau, "appeler_pont",
                        lambda *a: recu.extend(a) or {"pentes": {}})
    noyau.pentes_locales_apports(tmp_path, "E", "g01", "axe.shp", "Zone",
                                 {"A1": 5.0}, sens="aval_amont",
                                 pk_origine=-3000.0)
    assert recu[recu.index("--sens") + 1] == "aval_amont"
    assert "--pk-origine=-3000.0" in recu


# --- M5 dit au controle, avant tout lancement --------------------------------

def test_le_controle_refuse_un_apport_au_debit_multiplie(tmp_path, monkeypatch):
    pytest.importorskip("ras_commander")
    import pandas as pd

    import pilote_hecras as ph

    flux = tmp_path / "E.u01"
    flux.write_text("\n".join(
        [ph.ligne_localisation("A1", "Zone"), "Interval=1HOUR",
         "Flow Hydrograph= 3 ", "       1       2       1",
         "Flow Hydrograph QMult= 1.5 ", "Use DSS=False"]) + "\n",
        encoding="cp1252")
    chemin = tmp_path / "donnees.xlsx"
    pd.DataFrame({"Nom_Apport": ["A1"]}).to_excel(
        chemin, sheet_name="Correspondance", index=False)
    monkeypatch.setattr(pont.parametres, "lire", lambda _: {
        "Dossier_projet_HECRAS": str(tmp_path), "Nom_projet": "E",
        "Nom_zone_2D": "Zone"})
    monkeypatch.setattr(pont, "_unsteady_effectif",
                        lambda *a: (flux, "l'essai"))
    niveau, texte = pont._controler_apports_dans_unsteady(chemin)[0]
    assert niveau == "ERREUR" and "multiplicateur de 1.5" in texte


def test_les_options_neutres_ne_disent_rien(tmp_path):
    pytest.importorskip("ras_commander")
    import pilote_hecras as ph

    flux = tmp_path / "E.u01"
    flux.write_text("\n".join(
        [ph.ligne_localisation("A1", "Zone"), "Interval=1HOUR",
         "Flow Hydrograph= 3 ", "       1       2       1",
         "Flow Hydrograph QMult= 1 ", "Flow Hydrograph QMin= 0 ",
         "Use DSS=False", "Use Fixed Start Time=False",
         ph.ligne_localisation("A2", "Zone"), "Use DSS=True"]) + "\n",
        encoding="cp1252")
    assert ph.options_du_debit(flux, {"debut": 3}) == []
