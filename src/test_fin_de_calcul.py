"""
Ce que la chaine fait quand un calcul HEC-RAS s'arrete. Audit du 24/12/2026 :
C3, un calcul inacheve n'est pas un essai ; C4, seuls les HEC-RAS lances par le
calage sont fermes. Fichiers de resultats fabriques, aucun processus reel.

    python -m pytest src/test_fin_de_calcul.py -q
"""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calage as cg  # noqa: E402
import pilote_hecras as ph  # noqa: E402

REUSSI = "Unsteady Finished Successfully"      # releve sur deux modeles 6.5
INSTABLE = "Unsteady Went Unstable"


def _resultats(chemin, fin_h, solution, pas_h=0.1):
    """Un .pXX.hdf reduit : l'heure des sorties, et l'issue ecrite par HEC-RAS."""
    h5py = pytest.importorskip("h5py")
    with h5py.File(chemin, "w") as h:
        series = h.create_group(ph.CHEMIN_SERIES_HDF)
        series["Time"] = np.arange(0, fin_h + 1e-9, pas_h) / 24.0      # jours
        if solution is not None:
            h.create_group("Results/Unsteady/Summary").attrs["Solution"] = (
                np.bytes_(solution))
    return chemin


# --- C3 : un calcul inacheve ------------------------------------------------

@pytest.mark.parametrize("fin_h, solution, attendu", [
    (36.0, REUSSI, None),
    (9.3, INSTABLE, "Went Unstable"),
    (36.0, INSTABLE, "Went Unstable"),
    (9.3, None, "9.3 h sur 36 h"),        # interrompu : HEC-RAS n'a rien conclu
    (36.0, None, None),
])
def test_l_issue_du_calcul(tmp_path, fin_h, solution, attendu):
    dit = ph._calcul_inacheve(
        _resultats(tmp_path / "E.p01.hdf", fin_h, solution), 36.0)
    assert (dit == "") if attendu is None else (attendu in dit), dit


def test_la_derniere_sortie_precede_la_fin_d_un_pas_au_plus(tmp_path):
    """26 h 24 simulees, sorties a l'heure : la derniere est a 26 h."""
    hdf = _resultats(tmp_path / "E.p01.hdf", 26.0, None, pas_h=1.0)
    assert ph._calcul_inacheve(hdf, 26.4) == ""
    assert "26.0 h sur 28 h" in ph._calcul_inacheve(hdf, 28.0)


def test_un_calcul_inacheve_est_refuse_avec_son_heure_d_arret(monkeypatch,
                                                              tmp_path):
    """Toute la chaine : calculer() rend un echec, et l'essai est rejete."""
    hdf = tmp_path / "E.p01.hdf"
    (tmp_path / "E.p01").write_text(
        "Plan Title=x\nSimulation Date=01JAN2024,0000,02JAN2024,1200\n",
        encoding="utf-8")
    p = _pilote(monkeypatch, tmp_path,
                lambda: _resultats(hdf, 9.3, INSTABLE))
    calcul = p.calculer()
    assert not calcul.reussi
    assert "INACHEVE" in calcul.message and "9.3 h sur 36 h" in calcul.message
    assert not cg.qualite_acceptable(calcul, cg.Configuration())[0]


def _pilote(monkeypatch, dossier, compute_plan):
    """Un PiloteHecRas dont HEC-RAS est remplace par « compute_plan »."""
    def calculer(*_, **__):
        compute_plan()
        return True

    faux = SimpleNamespace(
        HdfResultsPlan=SimpleNamespace(get_volume_accounting=lambda h: None),
        RasCmdr=SimpleNamespace(compute_plan=calculer),
        RasPlan=SimpleNamespace())
    monkeypatch.setitem(sys.modules, "ras_commander", faux)
    monkeypatch.setitem(sys.modules, "ras_commander.RasBco",
                        SimpleNamespace(BcoMonitor=SimpleNamespace()))
    p = ph.PiloteHecRas(dossier, "E", "p01", version="6.6")
    p.plan_travail, p.hdf_resultats = "01", dossier / "E.p01.hdf"
    for nom, valeur in (("_manques_avant_calcul", list),
                        ("_surveiller_geometrie", lambda m: None),
                        ("_par_ras_commander", lambda *a, **k: None)):
        monkeypatch.setattr(p, nom, valeur)
    monkeypatch.setattr(ph, "pids_hecras", dict)
    return p


# --- C4 : a qui sont les HEC-RAS apparus pendant le calcul ? ----------------
# Lignes de commande de la forme relevee sur poste le 24/12/2026 (HEC-RAS 7.0.2).

RAS = '"C:\\Program Files (x86)\\HEC\\HEC-RAS\\7.0.2\\Ras.exe"'
MOTEUR = '"C:\\Program Files (x86)\\HEC\\HEC-RAS\\7.0.2\\x64\\RasUnsteady.exe"'
PROJET = "D:\\Etudes\\Riviere\\Riviere"
DEPART = 1_000_000.0


@pytest.mark.parametrize("cas, commande, ne, a_nous", [
    ("notre calcul", f'{RAS} -c "{PROJET}.prj" "{PROJET}.p12"', 1, True),
    ("son moteur, encore la une heure apres",
     f'{MOTEUR} "{PROJET}.p12.tmp.hdf" x01', 3600, True),
    ("casse et barres differentes",
     f'{RAS} -c "d:/etudes/RIVIERE/riviere.prj" "d:/etudes/RIVIERE/riviere.p12"', 1, True),
    ("notre calcul par COM", f"{RAS} -Embedding", 2, True),
    ("un HEC-RAS lance par COM plus tard, par un autre outil",
     f"{RAS} -Embedding", 1800, False),
    ("une session de l'ingenieur", RAS, 600, False),
    ("une session ouverte dans la minute du lancement", RAS, 5, False),
    ("une session ouverte sur CE projet", f'{RAS} "{PROJET}.prj"', 600, False),
    ("RAS Mapper sur ce projet",
     f'"C:\\HEC\\RasMapper.exe" "{PROJET}.rasmap"', 600, False),
    ("le calcul d'une autre etude",
     f'{RAS} -c "D:\\Etudes\\Autre\\Autre.prj" "D:\\x.p01"', 1, False),
    ("un projet voisin, au nom plus long",
     f'{RAS} -c "{PROJET}_bis.prj" "{PROJET}_bis.p01"', 1, False),
    ("un autre programme dont le nom commence par ras",
     '"C:\\uv\\ras-commander-mcp.exe"', 1, False),
    ("ligne de commande refusee par Windows", "", 1, False),
])
def test_a_qui_est_ce_processus(cas, commande, ne, a_nous):
    retenus = ph.processus_du_calcul(
        {7: "Ras.exe"}, {7: (commande, DEPART + ne)}, [PROJET], DEPART)
    assert bool(retenus) is a_nous, cas


def test_details_illisibles_rien_n_est_ferme():
    assert ph.processus_du_calcul({7: "Ras.exe"}, None, [PROJET], DEPART) == {}


@pytest.mark.parametrize("sortie, attendu", [
    ('{"pid":7,"commande":"a -c b","ne":12.5}', {7: ("a -c b", 12.5)}),
    ('[{"pid":7,"commande":"a","ne":1},{"pid":8,"commande":"","ne":2}]',
     {7: ("a", 1.0), 8: ("", 2.0)}),
    ("", {}),
    ("Get-CimInstance : acces refuse", None),
])
def test_lecture_des_details(monkeypatch, sortie, attendu):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(
        stdout=sortie.encode("utf-8")))
    assert ph.details_processus({7: "Ras.exe", 8: "Ras.exe"}) == attendu


def test_powershell_absent_n_est_pas_une_erreur(monkeypatch):
    def absent(*_, **__):
        raise FileNotFoundError("powershell")
    monkeypatch.setattr(subprocess, "run", absent)
    assert ph.details_processus({7: "Ras.exe"}) is None


def test_la_session_ouverte_pendant_le_calcul_survit(monkeypatch, tmp_path,
                                                     capsys):
    """Un calcul d'une heure : l'ingenieur ouvre HEC-RAS sur une autre etude, et
    le calage laisse un moteur derriere lui. Seul le moteur est ferme."""
    hdf = tmp_path / "E.p01.hdf"
    (tmp_path / "E.p01").write_text(
        "Plan Title=x\nSimulation Date=01JAN2024,0000,02JAN2024,1200\n",
        encoding="utf-8")
    vivants = {1: "Ras.exe"}                           # ouvert avant le calcul

    def calcul():
        vivants.update({2: "Ras.exe", 3: "RasUnsteady.exe"})
        _resultats(hdf, 36.0, REUSSI)

    p = _pilote(monkeypatch, tmp_path, calcul)
    monkeypatch.setattr(ph, "pids_hecras", lambda: dict(vivants))
    commandes = {2: RAS, 3: f'{MOTEUR} "{tmp_path / "E"}.p01.tmp.hdf" x01'}
    monkeypatch.setattr(ph, "details_processus", lambda pids: {
        n: (commandes[n], ph.time.time()) for n in pids})
    fermes = []
    monkeypatch.setattr(ph, "fermer_processus",
                        lambda pids: fermes.extend(pids) or [])
    p.calculer()
    assert fermes == [3]
    dit = capsys.readouterr().out
    assert "AVERTISSEMENT : HEC-RAS ouvert pendant le calage" in dit
    assert "(PID 2)" in dit
    p.calculer()                                        # dit une seule fois
    assert "HEC-RAS ouvert pendant" not in capsys.readouterr().out


def test_la_commande_powershell_ne_porte_que_des_numeros(monkeypatch):
    vues = []
    monkeypatch.setattr(subprocess, "run", lambda cmd, **k: vues.append(cmd)
                        or SimpleNamespace(stdout=json.dumps([]).encode()))
    ph.details_processus({12: "Ras.exe", 34: "RasUnsteady.exe"})
    assert "'ProcessId=12 OR ProcessId=34'" in vues[0][-1]
