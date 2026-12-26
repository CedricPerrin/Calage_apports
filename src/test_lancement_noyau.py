"""
Le lancement, avant le sous-processus, SANS QGIS.

Etape B2 de la frontiere fenetre / noyau (11/11/2026) : ce qui s'ecrit dans le
classeur au lancement, dans quel ordre, et ce qui fait refuser le calage
vivaient dans plugin._lancer_calage, que seul le banc sous QGIS pouvait
eprouver. C'est maintenant noyau.preparer_lancement.

Le raccord de la fenetre est eprouve sous QGIS par
src/test_lancement_fenetre.py, fige sur le code d'avant.

    python -m pytest src/test_lancement_noyau.py -q
"""
import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC.parent / "calage_apports"))

import noyau  # noqa: E402

REGLAGES = dict(premier_apport="A2", prefixe_scenario="R-Q100",
                tolerance_volume_pct=5.0, tolerance_pic_pct=2.0,
                bilan_masse_max_pct=5.0, nb_max_iterations=6,
                degrader_objectif=True, coeurs_par_calcul=0, elaguer_etapes=False,
                remplacer_plan_source=False)

ECRITS = [("Premier_apport", "A2"), ("Prefixe_scenario", "R-Q100"),
          ("Tolerance_volume_pct", 5.0), ("Tolerance_pic_pct", 2.0),
          ("Bilan_masse_max_pct", 5.0), ("Nb_max_iterations_par_apport", 6),
          ("Degrader_objectif", "oui"), ("Coeurs_par_calcul", 0), ("Elaguer_plans_etape", "non"),
          ("Remplacer_plan_source", "non")]


class _Poste:
    """Doublures des quatre portes de noyau ; « journal » : ce qui s'y joue."""

    def __init__(self, monkeypatch, manquantes=(), hecras=False, echec=None,
                 au_rang=1):
        self.journal, self.echec, self.au_rang = [], echec, au_rang
        self.etat = {"total": 3, "manquantes": list(manquantes)}
        self.hecras = hecras
        for nom in ("etat_cibles", "ecrire_parametre", "hecras_ouvert"):
            monkeypatch.setattr(noyau, nom, getattr(self, nom))

    def _jouer(self, nom, detail=None):
        self.journal.append(nom if detail is None else (nom, *detail))
        rang = sum(1 for j in self.journal
                   if (j if isinstance(j, str) else j[0]) == nom)
        if self.echec == nom and rang >= self.au_rang:
            raise OSError(f"echec de {nom}")

    def etat_cibles(self, classeur):
        self._jouer("etat_cibles")
        return self.etat

    def ecrire_parametre(self, classeur, cle, valeur):
        self._jouer("ecrire_parametre", (cle, valeur))

    def hecras_ouvert(self):
        self._jouer("hecras_ouvert")
        return self.hecras

    @property
    def ecrits(self):
        return [j[1:] for j in self.journal if not isinstance(j, str)]


# --- ce qui s'ecrit, et dans quel ordre ----------------------------------------

def test_un_lancement_possible_ecrit_les_dix_reglages_et_ne_refuse_rien(
        monkeypatch):
    poste = _Poste(monkeypatch)

    assert noyau.preparer_lancement("donnees.xlsx", REGLAGES) is None

    assert poste.journal[0] == "etat_cibles"
    assert poste.ecrits == ECRITS
    assert poste.journal[-1] == "hecras_ouvert"


@pytest.mark.parametrize("coche, ecrit", [(True, "oui"), (False, "non")])
def test_une_case_cochee_s_ecrit_oui(monkeypatch, coche, ecrit):
    poste = _Poste(monkeypatch)

    noyau.ecrire_reglages_de_lancement("donnees.xlsx", dict(
        REGLAGES, elaguer_etapes=coche, remplacer_plan_source=coche,
        degrader_objectif=coche))

    assert dict(poste.ecrits)["Degrader_objectif"] == ecrit
    assert dict(poste.ecrits)["Elaguer_plans_etape"] == ecrit
    assert dict(poste.ecrits)["Remplacer_plan_source"] == ecrit


def test_les_reglages_peuvent_etre_lus_au_dernier_moment(monkeypatch):
    """La fenetre passe une fonction : elle n'est appelee qu'APRES la lecture
    de l'etat des cibles."""
    poste = _Poste(monkeypatch)
    lus = []

    def lire():
        lus.append(list(poste.journal))
        return REGLAGES

    noyau.preparer_lancement("donnees.xlsx", lire)

    assert lus == [["etat_cibles"]]
    assert poste.ecrits == ECRITS


def test_les_reglages_s_ecrivent_pour_de_vrai_dans_le_json_voisin(tmp_path):
    classeur = tmp_path / "donnees_calage.xlsx"
    classeur.with_suffix(".json").write_text(
        json.dumps({"Nom_projet": "Essai", "Premier_apport": ""}),
        encoding="utf-8")

    noyau.ecrire_reglages_de_lancement(classeur, dict(
        REGLAGES, elaguer_etapes=True))

    ecrit = json.loads(classeur.with_suffix(".json").read_text(
        encoding="utf-8"))
    assert ecrit["Nom_projet"] == "Essai", "un parametre a ete perdu"
    assert {c: ecrit[c] for c, _ in ECRITS} == dict(
        ECRITS, Elaguer_plans_etape="oui")


# --- ce qui fait refuser -------------------------------------------------------

def test_un_etat_des_cibles_illisible_est_une_panne_et_rien_n_est_ecrit(
        monkeypatch):
    poste = _Poste(monkeypatch, echec="etat_cibles")

    with pytest.raises(noyau.LancementRefuse) as refus:
        noyau.preparer_lancement("donnees.xlsx", REGLAGES)

    r = refus.value
    assert (r.nature, r.titre, r.message) == (
        "etat", "Calage", "echec de etat_cibles")
    assert r.contexte == "État des cibles avant lancement"
    assert isinstance(r.__cause__, OSError)
    assert poste.journal == ["etat_cibles"]


def test_une_ecriture_en_echec_est_une_panne_qui_dit_pourquoi_on_s_arrete(
        monkeypatch):
    poste = _Poste(monkeypatch, echec="ecrire_parametre", au_rang=3)

    with pytest.raises(noyau.LancementRefuse) as refus:
        noyau.preparer_lancement("donnees.xlsx", REGLAGES)

    r = refus.value
    assert (r.nature, r.titre) == ("reglages", "Réglages de lancement")
    assert r.message == (
        "Les réglages de lancement n'ont pas pu être écrits dans le "
        "classeur : echec de ecrire_parametre\n\nLe calage n'est pas lancé "
        "— il serait parti sur un réglage autre que celui affiché.")
    assert r.contexte == "Écriture des paramètres de lancement"
    assert len(poste.ecrits) == 3 and "hecras_ouvert" not in poste.journal


def test_une_lecture_des_reglages_en_echec_est_la_meme_panne(monkeypatch):
    _Poste(monkeypatch)

    def lire():
        raise RuntimeError("widget detruit")

    with pytest.raises(noyau.LancementRefuse) as refus:
        noyau.preparer_lancement("donnees.xlsx", lire)

    assert refus.value.nature == "reglages"
    assert "widget detruit" in refus.value.message


@pytest.mark.parametrize("manquantes, debut", [
    (["S2"], "1 section sur 3 sans hydrogramme cible exploitable : S2."),
    (["S2", "S3"],
     "2 sections sur 3 sans hydrogramme cible exploitable : S2, S3."),
])
def test_une_cible_manquante_est_un_refus_apres_l_ecriture_des_reglages(
        monkeypatch, manquantes, debut):
    poste = _Poste(monkeypatch, manquantes=manquantes)

    with pytest.raises(noyau.LancementRefuse) as refus:
        noyau.preparer_lancement("donnees.xlsx", REGLAGES)

    r = refus.value
    assert (r.nature, r.titre) == ("cibles", "Hydrogrammes cibles incomplets")
    assert r.message == (
        debut + "\n\nLe calage n'est pas lancé : la chaîne refuse un "
        "classeur incomplet, elle n'ignore pas les apports concernés. "
        "Compléter la feuille « Cibles » — une colonne « Temps_h » et au "
        "moins deux instants en face des débits — puis relancer.")
    assert r.contexte is None and r.__cause__ is None
    # LE CLASSEUR PORTE LES REGLAGES DE L'ECRAN, meme refuse.
    assert poste.ecrits == ECRITS
    assert "hecras_ouvert" not in poste.journal


def test_hecras_ouvert_est_un_refus(monkeypatch):
    _Poste(monkeypatch, hecras=True)

    with pytest.raises(noyau.LancementRefuse) as refus:
        noyau.preparer_lancement("donnees.xlsx", REGLAGES)

    r = refus.value
    assert (r.nature, r.titre, r.contexte) == (
        "hecras", "HEC-RAS est ouvert", None)
    assert r.message == (
        "HEC-RAS est ouvert sur ce poste. Ce n'est pas permis par le "
        "plugin. Fermer HEC-RAS et relancer le calage.")


@pytest.mark.parametrize("reponse", [None, False])
def test_ne_pas_savoir_si_hecras_est_ouvert_n_arrete_rien(
        monkeypatch, reponse):
    """Hors de Windows, ou sans tasklist : refuser sur une ignorance
    bloquerait un lancement valide."""
    _Poste(monkeypatch, hecras=reponse)

    assert noyau.preparer_lancement("donnees.xlsx", REGLAGES) is None


# --- ce qui se dit quand le calage est parti ------------------------------------

def test_le_message_de_lancement_nomme_le_processus_et_le_journal():
    assert noyau.dire_calage_lance(
        {"pid": 4242, "journal": "D:/sortie/calage_1.log"}) == (
        "Calage lancé en arrière-plan (processus 4242).\n"
        "Suivre l'avancement à l'étape « 4. Suivi », qui se rafraîchit "
        "toute seule quand elle est affichée.\n"
        "Journal de lancement : D:/sortie/calage_1.log")


# --- processus_vivant sans tasklist (CAL-A1, 16/12/2026) ------------------------
#
# Le Suivi demande toutes les deux secondes, sur le fil graphique, si le calage
# vit encore. « tasklist » coutait environ 0,5 s par appel : QGIS restait fige un
# quart du temps. La reponse vient maintenant de l'API Windows. Elle doit rester
# celle de tasklist : la reference ci-dessous est l'ancien code, mot pour mot.

import os  # noqa: E402
import subprocess  # noqa: E402

windows = pytest.mark.skipif(os.name != "nt", reason="API Windows")


def _vivant_par_tasklist(pid):
    """L'ancien noyau.processus_vivant (jusqu'a 71366c6), reference."""
    if not pid:
        return None
    try:
        sortie = subprocess.run(
            ["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"],
            capture_output=True, text=True, errors="replace", timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return str(pid) in (sortie.stdout or "")


def _fils(*code):
    return subprocess.Popen([sys.executable, "-I", "-c", *code])


@windows
def test_processus_vivant_ne_lance_plus_tasklist(monkeypatch):
    def interdit(*a, **k):
        raise AssertionError("sous-processus lance par processus_vivant")
    monkeypatch.setattr(noyau.subprocess, "run", interdit)

    assert noyau.processus_vivant(os.getpid()) is True


@pytest.mark.parametrize("pid", [None, 0, "", "abc"])
def test_processus_vivant_ne_sait_pas_dire_sans_pid_lisible(pid):
    assert noyau.processus_vivant(pid) is _vivant_par_tasklist(pid) is None


@windows
def test_processus_vivant_repond_comme_tasklist():
    # Vivant : ce processus, et un autre (un PID repris par un autre
    # processus ne se distingue pas d'un PID vivant, ni avant ni apres).
    fils = _fils("import time; time.sleep(60)")
    try:
        for pid in (os.getpid(), fils.pid, str(fils.pid)):
            assert noyau.processus_vivant(pid) is _vivant_par_tasklist(pid) is True
    finally:
        fils.kill()
        fils.wait()
    # Mort, poignee encore tenue par Popen, puis lachee.
    assert noyau.processus_vivant(fils.pid) is _vivant_par_tasklist(fils.pid) is False
    pid = fils.pid
    fils._handle.Close()
    assert noyau.processus_vivant(pid) is _vivant_par_tasklist(pid) is False
    mort = _fils("pass")
    mort.wait()
    assert noyau.processus_vivant(mort.pid) is _vivant_par_tasklist(mort.pid) is False


@windows
def test_processus_vivant_dit_vivant_un_processus_qu_il_ne_peut_ouvrir():
    """Acces refuse : le processus existe, tasklist le liste."""
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    sortie = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True,
                            text=True, errors="replace", timeout=30)
    refuse = None
    for ligne in sortie.stdout.splitlines():
        champs = ligne.split('","')
        if len(champs) < 2 or not champs[1].isdigit() or champs[1] == "0":
            continue
        pid = int(champs[1])
        h = k.OpenProcess(0x1000, False, pid)
        if h:
            k.CloseHandle(ctypes.c_void_p(h))
        elif ctypes.get_last_error() == 5:
            refuse = pid
            break
    if refuse is None:
        pytest.skip("aucun processus refuse sur ce poste")
    assert noyau.processus_vivant(refuse) is _vivant_par_tasklist(refuse) is True


# --- le journal de lancement est refermé dans QGIS (CAL-05, 16/12/2026) --------
#
# lancer_calage ouvrait calage_<horodatage>.log et ne le refermait jamais : tant
# que QGIS restait ouvert, Windows refusait de deplacer ou de supprimer ce
# fichier et le dossier du classeur. Le calage garde sa propre copie.

class _PopenRetenu:
    def __init__(self, commande, stdout=None, **_):
        self.stdout_recu, self.pid = stdout, 4242
        _PopenRetenu.dernier = self


def _lancer_sans_calage(monkeypatch, tmp_path, popen):
    monkeypatch.setattr(noyau, "trouver_chaine", lambda: tmp_path)
    monkeypatch.setattr(noyau, "interpreteur_hecras",
                        lambda: str(tmp_path / "python.exe"))
    monkeypatch.setattr(noyau, "verifier_interpreteur", lambda i: (True, ""))
    monkeypatch.setattr(noyau.subprocess, "Popen", popen)
    return noyau.lancer_calage(tmp_path / "donnees.xlsx")


def test_le_journal_de_lancement_est_referme(monkeypatch, tmp_path):
    rendu = _lancer_sans_calage(monkeypatch, tmp_path, _PopenRetenu)

    assert rendu["pid"] == 4242
    journal = _PopenRetenu.dernier.stdout_recu
    assert journal.name == rendu["journal"]
    assert journal.closed


def test_le_journal_est_referme_si_le_lancement_echoue(monkeypatch, tmp_path):
    ouverts = []

    def echoue(commande, stdout=None, **_):
        ouverts.append(stdout)
        raise OSError("interpreteur introuvable")

    with pytest.raises(OSError):
        _lancer_sans_calage(monkeypatch, tmp_path, echoue)
    assert ouverts and ouverts[0].closed


# --- des cibles renseignees mais fausses (24/12/2026, audit m1) -----------------

T = [0, 1, 2, 3, 4, 5]
Q = [5, 20, 60, 100, 40, 10]


def _classeur(dossier, temps, s1, s2=None):
    import pandas as pd

    chemin = dossier / "donnees.xlsx"
    with pd.ExcelWriter(chemin, engine="openpyxl") as w:
        pd.DataFrame({"Ordre": [1, 2], "Nom_Apport (BC line)": ["A1", "A2"],
                      "Nom_Section": ["S1", "S2"],
                      "Nom_Cible": ["Cible_S1", "Cible_S2"]}).to_excel(
            w, sheet_name="Correspondance", index=False)
        pd.DataFrame({"Temps_h": temps, "Cible_S1": s1,
                      "Cible_S2": s2 or Q}).to_excel(
            w, sheet_name="Cibles", index=False)
    return chemin


def _refus(monkeypatch, chemin):
    """Le refus de la fenetre, le classeur lu pour de vrai ; None si le calage
    peut partir."""
    monkeypatch.setattr(noyau, "ecrire_parametre", lambda *_: None)
    monkeypatch.setattr(noyau, "hecras_ouvert", lambda: False)
    try:
        noyau.preparer_lancement(chemin, REGLAGES)
    except noyau.LancementRefuse as refus:
        return refus
    return None


def _refus_du_pont(chemin):
    """Le meme refus, en ligne de commande."""
    sys.path.insert(0, str(SRC))
    import parametres
    import pont_hecras

    try:
        pont_hecras._cibles_depuis_classeur(chemin)
    except ValueError as e:
        return str(e)
    return pont_hecras._refus_cibles_coupees(chemin, parametres.lire(chemin))


@pytest.mark.parametrize("temps, s1, s2, dits", [
    # deux lignes interverties au pic : pointe lue 98,1 pour 100
    ([0, 1, 3, 2, 4, 5], Q, None, ["ligne 5 : 2 h après 3 h (ligne 4)"]),
    ([0, 1, 1, 2.5, 4, 5], Q, None, ["ligne 4 : 1 h après 1 h (ligne 3)"]),
    (T, [5, 20, 60, 100, -0.5, -2], None,
     ["S1 : 2 débits négatifs, ligne 6 (-0,5 m³/s)"]),
    ([0, 1, 3, 2, 4, 5], Q, [5, 20, 60, 100, 40, -1],
     ["ligne 5 : 2 h après 3 h", "S2 : 1 débit négatif, ligne 7 (-1 m³/s)"]),
])
def test_une_cible_fausse_est_refusee_et_sa_ligne_nommee(
        monkeypatch, tmp_path, temps, s1, s2, dits):
    chemin = _classeur(tmp_path, temps, s1, s2)

    refus = _refus(monkeypatch, chemin)

    assert (refus.nature, refus.titre, refus.contexte) == (
        "cibles", "Hydrogrammes cibles à corriger", None)
    for dit in dits:
        assert dit in refus.message
    # La chaine refuse aussi, si on la lance sans la fenetre.
    assert _refus_du_pont(chemin)


@pytest.mark.parametrize("temps, s1", [
    (T, Q),
    (T, [0, 20, 60, 100, 40, 0]),                   # un debit nul est permis
    ([0, 1, 2, 3, "fin", 5], [5, 20, 60, 100, None, 10]),  # rien en face
    ([0, 1, 2, 3, 4, " "], [5, 20, 60, 100, 40, "note"]),  # rien en face
    ([0, 1, 2, 3, 4, 5], [5, 20, "60", 100, 40, " "]),     # lu, puis vide
    ([0, 1, 2, 3, 4, 2], [5, 20, 60, 100, 40, None]),  # rien en face
])
def test_une_cible_juste_part(monkeypatch, tmp_path, temps, s1):
    s2 = [q if isinstance(v, int) else None for v, q in zip(s1, Q)]
    chemin = _classeur(tmp_path, temps, s1, s2)

    assert _refus(monkeypatch, chemin) is None
    assert _refus_du_pont(chemin) is None


def test_le_desordre_se_dit_une_fois_et_cinq_lignes_au_plus(
        monkeypatch, tmp_path):
    chemin = _classeur(tmp_path, list(range(16, 0, -1)), list(range(16)),
                       list(range(16)))

    message = _refus(monkeypatch, chemin).message

    assert message.count("Temps_h n'augmente pas") == 1
    assert message.count("(ligne ") == 5 and "et 10 autres" in message


# --- une cellule en texte n'est pas ecartee sans un mot (26/12/2026, n° 20) ------

@pytest.mark.parametrize("temps, s1, dits", [
    # « 0,5 » colle quand Windows est au point decimal : Excel garde du texte
    ([0, "0,5", 1, "1,5", 2, 2.5], Q,
     ["feuille Cibles, colonne « Temps_h », ligne 3 : « 0,5 » n'est pas un "
      "nombre pour Excel (2 cellules de cette colonne dans ce cas)"]),
    (T, [5, 20, 60, "1 050,2", 40, 10],
     ["feuille Cibles, colonne « Cible_S1 », ligne 5 : « 1 050,2 » n'est pas "
      "un nombre pour Excel"]),
    (T, [5, 20, 60, "1\u00a0050", 40, 10], ["ligne 5 : « 1\u00a0050 »"]),
    # « 1.5 » tape dans un Excel a la virgule devient une date
    (T, [5, 20, datetime(2026, 5, 1), 100, 40, 10], ["ligne 4 : « 2026-05-01"]),
    ([0, 1, 2, 3, "fin", 5], Q, ["colonne « Temps_h », ligne 6 : « fin »"]),
    # plus rien de lisible : la cible est dite manquante, et pourquoi
    ([str(t) + ",0" for t in T], Q, ["Temps_h », ligne 2 : « 0,0 »"]),
])
def test_une_cellule_en_texte_est_refusee_et_nommee(
        monkeypatch, tmp_path, temps, s1, dits):
    chemin = _classeur(tmp_path, temps, s1)

    refus = _refus(monkeypatch, chemin)

    # LES MEMES MOTS DES DEUX COTES : la fenetre et la chaine.
    for dit in dits:
        assert dit in refus.message
        assert dit in _refus_du_pont(chemin)


def _coller(chemin, feuille, entete, valeurs):
    """« valeurs » sous l'en-tete, telles qu'Excel les garde."""
    import openpyxl

    classeur = openpyxl.load_workbook(chemin)
    colonne = next(c.column for c in classeur[feuille][1] if c.value == entete)
    for ligne, valeur in enumerate(valeurs, 2):
        classeur[feuille].cell(row=ligne, column=colonne).value = valeur
    classeur.save(chemin)


# « dit » : ce que pandas rend de la premiere valeur change avec sa version
# (26:30, ou 1900-01-01 02:30:00). Le refus, lui, ne change pas.
@pytest.mark.parametrize("entete, valeurs, dit", [
    # Une colonne ENTIERE en dates ou en durees se lit en entiers, pas en vide.
    ("Cible_S1", [datetime(2026, 5, j) for j in range(1, 7)], "2026-05-01"),
    # le format [h]:mm d'Excel
    ("Temps_h", [timedelta(hours=h) for h in T], "0:00"),
    ("Cible_S1", [timedelta(hours=26, minutes=30)] * 6, ":30"),
])
def test_une_colonne_entiere_en_dates_ou_en_durees_est_refusee(
        monkeypatch, tmp_path, entete, valeurs, dit):
    chemin = _classeur(tmp_path, T, Q)
    _coller(chemin, "Cibles", entete, valeurs)

    refus = _refus(monkeypatch, chemin)

    ou = f"feuille Cibles, colonne « {entete} », ligne 2 : « "
    for message in (refus.message, _refus_du_pont(chemin)):
        assert ou in message and dit in message.split(ou)[1].split("»")[0]
        assert "(6 cellules de cette colonne" in message
        # Rien d'autre : ni « Temps_h n'augmente pas », ni debit negatif.
        assert "n'augmente pas" not in message and "négatif" not in message


@pytest.mark.parametrize("temps, s1", [
    ([0, 1, 2, None, 4, 5], Q),                      # au droit de la pointe
    ([None, 1, 2, 3, 4, 5], Q),
])
def test_un_temps_vide_en_face_d_un_debit_est_refuse(
        monkeypatch, tmp_path, temps, s1):
    chemin = _classeur(tmp_path, temps, s1)
    dit = (f"colonne « Temps_h », ligne {temps.index(None) + 2} : vide en face "
           f"d'un débit")

    assert dit in _refus(monkeypatch, chemin).message
    assert dit in _refus_du_pont(chemin)


@pytest.mark.parametrize("temps, s1", [
    ([0, 1, None, 3, 4, 5], [5, 20, None, 100, 40, 10]),   # ligne vide
    ([0, 1, None, 3, 4, 5], [5, 20, "note", 100, 40, 10]),
    ([0, 1, 2, 3, 4, None], [5, 20, 60, 100, 40, 12]),     # sous la derniere
    ([0, 1, 2, 3, None, "fin"], [5, 20, 60, 100, 40, None]),
])
def test_une_note_ou_une_ligne_vide_ne_gene_pas(
        monkeypatch, tmp_path, temps, s1):
    s2 = [q if isinstance(t, int) else None for t, q in zip(temps, Q)]
    chemin = _classeur(tmp_path, temps, s1, s2)

    assert _refus(monkeypatch, chemin) is None
    assert _refus_du_pont(chemin) is None


@pytest.mark.parametrize("vide", ["Ordre", "Nom_Apport (BC line)"])
@pytest.mark.parametrize("s2", [
    [5, "1,5", 60, 100, 40, 10], [5, 20, 100, None, None, None]])
def test_une_section_que_le_calage_ne_lit_pas_n_arrete_rien(
        monkeypatch, tmp_path, vide, s2):
    """Ligne sans ordre ou sans apport : la chaine l'ecarte, et sa cible avec."""
    chemin = _classeur(tmp_path, T, Q, s2)
    _coller(chemin, "Correspondance", vide, [
        1 if vide == "Ordre" else "A1", None])

    assert _refus(monkeypatch, chemin) is None
    assert _refus_du_pont(chemin) is None


def test_prolonger_ne_remplace_pas_des_debits_en_texte_par_des_zeros(tmp_path):
    chemin = _classeur(tmp_path, T, [10, 250, 180, "95,5", "60,2", "31,7"])
    avant = chemin.read_bytes()

    with pytest.raises(ValueError, match="ligne 5 : « 95,5 »"):
        noyau.prolonger_cibles(chemin, 7.0)
    assert chemin.read_bytes() == avant


# --- une cible arretee en pleine crue (26/12/2026, n° 26) ------------------------

H = list(range(37))                                       # 0 a 36 h
CRUE = [round(100 * (h / 6) ** 2.5 * math.exp(2.5 * (1 - h / 6)), 2) for h in H]


def _cible(fin, crue=CRUE):
    return [q if h <= fin else None for h, q in zip(H, crue)]


def _parametres(chemin, fin_plan=None, **valeurs):
    """Le JSON voisin, et le plan de reference simulant 0 h -> fin_plan."""
    import parametres

    if fin_plan:
        (chemin.parent / "ESSAI.p01").write_text(
            f"Plan Title=ref\nSimulation Date=01JAN2024,0000,{fin_plan}\n")
    parametres.ecrire(chemin, {
        "Dossier_projet_HECRAS": str(chemin.parent), "Nom_projet": "ESSAI",
        "Plan_reference": "p01", **valeurs})


@pytest.mark.parametrize("fins, fin_plan, dits", [
    # l'une finit avant l'autre, sans plan lisible
    ((12, 36), None, ["colonne « Cible_S1 » : l'hydrogramme s'arrête à 12 h "
                      "(ligne 14), encore à 46 % de sa pointe, alors que "
                      "« Cible_S2 » va jusqu'à 36 h"]),
    # les deux finissent ensemble : seule la duree simulee le montre
    ((12, 12), "02JAN2024,1200", ["Cible_S1", "Cible_S2",
                                  "la simulation dure 36 h",
                                  "compléter la colonne jusqu'à 36 h, ou "
                                  "raccourcir la simulation"]),
    ((18, 18), "02JAN2024,1200", ["Cible_S1", "Cible_S2"]),
])
def test_une_cible_coupee_en_pleine_crue_est_refusee(
        monkeypatch, tmp_path, fins, fin_plan, dits):
    chemin = _classeur(tmp_path, H, _cible(fins[0]), _cible(fins[1]))
    _parametres(chemin, fin_plan)

    refus = _refus(monkeypatch, chemin)

    assert refus.titre == "Hydrogrammes cibles à corriger"
    for dit in dits:
        assert dit in refus.message
        assert dit in _refus_du_pont(chemin)


@pytest.mark.parametrize("fins, fin_plan, valeurs", [
    ((36, 36), "02JAN2024,1200", {}),
    ((24, 36), None, {}),                      # retombee : 2 % de la pointe
    ((36, 36), "03JAN2024,0000", {}),          # simulation plus longue de 12 h
    ((12, 12), "01JAN2024,1200", {}),          # crue coupee, simulation aussi
    ((12, 12), "02JAN2024,1200", {             # fenetre imposee : elle prime
        "Simulation_debut": "01JAN2024,00:00",
        "Simulation_fin": "01JAN2024,12:00"}),
    ((12, 12), None, {}),                      # plan illisible : rien a dire
])
def test_une_cible_retombee_ou_qui_couvre_la_simulation_part(
        monkeypatch, tmp_path, fins, fin_plan, valeurs):
    chemin = _classeur(tmp_path, H, _cible(fins[0]), _cible(fins[1]))
    _parametres(chemin, fin_plan, **valeurs)

    assert _refus(monkeypatch, chemin) is None
    assert _refus_du_pont(chemin) is None


@pytest.mark.parametrize("crue, fin", [
    ([max(q, 5) for q in CRUE], 36), ([10 + q for q in CRUE], 36),
    ([15 + q for q in CRUE], 30), ([8] * 37, 12)])
def test_un_debit_de_base_tenu_jusqu_au_bout_part(
        monkeypatch, tmp_path, crue, fin):
    """Retombee a son debit de base, la crue est finie : le tenir jusqu'au
    bout de 48 h ajoute de l'eau de base, pas de la crue."""
    chemin = _classeur(tmp_path, H, _cible(fin, crue), _cible(fin, crue))
    _parametres(chemin, "03JAN2024,0000")

    assert _refus(monkeypatch, chemin) is None
    assert _refus_du_pont(chemin) is None


def test_la_cible_coupee_reste_refusee_sur_un_debit_de_base(
        monkeypatch, tmp_path):
    crue = [10 + q for q in CRUE]
    chemin = _classeur(tmp_path, H, _cible(12, crue), _cible(36, crue))
    _parametres(chemin, "03JAN2024,0000")

    message = _refus(monkeypatch, chemin).message
    assert "Cible_S1" in message and "Cible_S2" not in message


def test_prolonger_par_des_zeros_refuse_une_cible_coupee(monkeypatch, tmp_path):
    """Des zeros apres un hydrogramme coupe a mi-pointe ne completent pas la
    crue : ils levaient le refus du lancement, et l'apport etait cale a -20 %."""
    chemin = _classeur(tmp_path, H, _cible(12), _cible(36))
    _parametres(chemin, "03JAN2024,0000")
    avant = chemin.read_bytes()

    with pytest.raises(ValueError) as refus:
        noyau.prolonger_cibles(chemin, 48.0)

    assert str(refus.value) in _refus(monkeypatch, chemin).message
    assert chemin.read_bytes() == avant


def test_prolonger_par_des_zeros_complete_une_crue_retombee(tmp_path):
    chemin = _classeur(tmp_path, H, _cible(30), _cible(36))
    assert noyau.prolonger_cibles(chemin, 48.0)["colonnes"] == [
        "Cible_S1", "Cible_S2"]


def test_douze_cibles_coupees_se_disent_en_un_message_court(tmp_path):
    import controle_donnees as cd
    import pandas as pd

    cibles = pd.DataFrame({"Temps_h": H, **{
        f"Cible_S{i}": _cible(12) for i in range(1, 13)}})

    phrases = cd.cibles_coupees(cibles, list(cibles.columns[1:]), 36.0)

    assert len(phrases) == 6
    assert "Cible_S5" in phrases[4]
    assert phrases[5] == "et 7 autres cibles dans ce cas"
    assert len(" ; ".join(phrases)) < 1000
    # Ce qu'il faut faire ne se dit qu'une fois.
    assert " ; ".join(phrases).count("compléter") == 1
