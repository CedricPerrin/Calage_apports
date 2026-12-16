"""
Debit surtout negatif a une section, au calcul de reference : ARRETER ET
DEMANDER. Ce que le code DOIT faire.

LA DECISION (Cedric, 16/12/2026 au soir, mot pour mot : « Arreter et
demander »). Le plugin n'oriente plus aucune serie de debit (meme jour,
« Sens de trace de la ligne ») : une reference line tracee a l'envers rend un
debit negatif, et le calage echouait apres des heures d'essais. Mais un remous
rend aussi un debit negatif sur une ligne bien tracee : le calcul ne sait pas
lequel, l'ingenieur si. Apres le calcul de reference, donc :

  - le calage s'arrete avant le premier essai et nomme les sections ;
  - « continuer » reprend le calage SANS refaire le calcul de reference ;
  - « arreter » ne lance aucun essai ;
  - une section au debit positif ne pose aucune question.

LE MONTAGE. La chaine attend, dans le dossier de suivi, la reponse que le
plugin y ecrit (noyau.repondre_sens) : les deux bouts sont joues ensemble, sans
QGIS ni HEC-RAS. Le raccord de la page Suivi est eprouve sous QGIS par
src/test_question_sens_fenetre.py.

    python -m pytest src/test_question_sens.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC.parent / "calage_apports"))

import calage as cg  # noqa: E402
import noyau  # noqa: E402
import suivi as sv  # noqa: E402
from pont_hecras import _sens_du_debit  # noqa: E402

TEMPS = np.linspace(0.01, 36, 400)
APPORTS, SECTIONS = ["A1", "A2"], ["S1", "S2"]


def _hydro(pic, t_pic, forme):
    t = np.maximum(TEMPS, 1e-3)
    return pic * (t / t_pic) ** forme * np.exp(forme * (1 - t / t_pic))


CIBLES = [(TEMPS, _hydro(100.0, 10.0, 4.0)),
          (TEMPS, _hydro(100.0, 10.0, 4.0) + _hydro(40.0, 9.0, 4.0))]
# Sans les apports : un debit non cale qui traverse les deux sections, ou un
# remous qui les remonte.
DEBIT_NON_CALE, REMOUS = _hydro(20.0, 12.0, 3.0), -_hydro(2.0, 8.0, 3.0)


class _Modele(cg.ModeleFictif):
    """Les sections « retournees » sont lues a l'envers du courant, comme une
    reference line tracee dans l'autre sens. Sauf « retardable », le modele
    ne sait pas retarder son axe temporel : le retard demande, lui, un second
    calcul de reference, que la question ne doit pas masquer ni provoquer."""

    def __init__(self, debit_base, retournees=(), retardable=False):
        super().__init__(APPORTS, SECTIONS, TEMPS, [_hydro(10.0, 6.0, 2.5)] * 2,
                         debit_base=debit_base, retard_h=0.0)
        self.retournees, self.retardable = retournees, retardable
        self.calculs = []              # l'etape de chaque calcul, dans l'ordre

    def calculer(self):
        self.calculs.append(self.etapes[-1])
        return super().calculer()

    def retarder(self, heures, apports):
        return super().retarder(heures, apports) if self.retardable else None

    def lire_section(self, nom_section):
        t, q = super().lire_section(nom_section)
        return (t, -q) if nom_section in self.retournees else (t, q)


class _Ingenieur:
    """Du suivi, la seule question : ce qu'on lui demande, quand, et sa
    reponse. Le reste du suivi ne fait rien."""

    def __init__(self, modele, reponse):
        self.modele, self.reponse, self.questions = modele, reponse, []

    def demander_sens(self, sections):
        self.questions.append((self.modele.nb_calculs, sections))
        return self.reponse

    def __getattr__(self, nom):
        return lambda *a, **k: None


def _caler(modele, suivi):
    journal = []
    resultat = cg.caler(modele, APPORTS, SECTIONS, CIBLES,
                        cg.Configuration(nb_max_essais=6, fenetre_active=False),
                        suivi=suivi, journal=journal.append)
    return resultat, "\n".join(journal)


# ---------------------------------------------------------------------------
# La boucle : arret apres la reference, puis la reponse
# ---------------------------------------------------------------------------

def test_la_question_est_posee_apres_la_reference_et_nomme_la_ligne():
    modele = _Modele(DEBIT_NON_CALE, retournees=("S1",))
    ingenieur = _Ingenieur(modele, reponse=False)

    _, journal = _caler(modele, ingenieur)

    # Un seul calcul a tourne quand la question arrive : celui de reference.
    (nb_calculs, sections), = ingenieur.questions
    assert nb_calculs == 1
    # S1 seule : S2, bien tracee, recoit un debit positif.
    assert [s["nom"] for s in sections] == ["S1"]
    assert sections[0]["min_m3s"] == pytest.approx(-20.0, abs=0.1)
    assert sections[0]["max_m3s"] == pytest.approx(0.0, abs=0.1)
    assert "QUESTION" in journal and "« S1 »" in journal
    # Sans le plugin, le journal dit ou repondre.
    assert sv.REPONSE_SENS in journal


def test_arreter_ne_lance_aucun_essai():
    modele = _Modele(DEBIT_NON_CALE, retournees=("S1",))

    resultat, journal = _caler(modele, _Ingenieur(modele, reponse=False))

    assert modele.calculs == [cg.ETAPE_SANS_APPORT] and resultat.nb_calculs == 1
    assert modele.etapes == [cg.ETAPE_SANS_APPORT]
    assert resultat.apports == [] and not resultat.conforme
    assert "« S1 »" in resultat.motif and "retracer" in resultat.motif
    assert "ARRET" in journal


def test_continuer_ne_refait_pas_le_calcul_de_reference():
    modele = _Modele(REMOUS)
    ingenieur = _Ingenieur(modele, reponse=True)

    resultat, _ = _caler(modele, ingenieur)

    # Les deux sections remontees par le remous, en une seule question.
    (nb_calculs, sections), = ingenieur.questions
    assert nb_calculs == 1 and [s["nom"] for s in sections] == SECTIONS
    # La reference n'a ete jalonnee et calculee qu'une fois ; tous les
    # calculs d'apres sont ceux des apports.
    assert modele.etapes.count(cg.ETAPE_SANS_APPORT) == 1
    assert modele.calculs[0] == cg.ETAPE_SANS_APPORT
    assert set(modele.calculs[1:]) == {cg.etape_apport("A1"),
                                       cg.etape_apport("A2")}
    assert [a.valide for a in resultat.apports] == [True, True]


def test_la_question_n_est_posee_qu_une_fois_meme_si_l_axe_est_retarde():
    """Le retard de l'axe temporel refait le calcul de reference, comme
    avant. La question, elle, est posee apres le PREMIER et pas apres le
    second : une ligne a l'envers ne coute pas ce second calcul."""
    modele = _Modele(REMOUS, retardable=True)
    ingenieur = _Ingenieur(modele, reponse=True)

    resultat, _ = _caler(modele, ingenieur)

    assert resultat.retard_axe_h > 0
    assert modele.calculs[:2] == [cg.ETAPE_SANS_APPORT] * 2
    (nb_calculs, _sections), = ingenieur.questions
    assert nb_calculs == 1


def test_un_debit_positif_ne_pose_aucune_question():
    modele = _Modele(DEBIT_NON_CALE)
    ingenieur = _Ingenieur(modele, reponse=False)

    resultat, journal = _caler(modele, ingenieur)

    assert ingenieur.questions == [] and "QUESTION" not in journal
    assert [a.valide for a in resultat.apports] == [True, True]


def test_sans_personne_a_qui_demander_le_calage_s_arrete():
    """caler() sans suivi (bancs, scripts) : l'issue sure, et le motif le dit."""
    modele = _Modele(DEBIT_NON_CALE, retournees=("S2",))

    resultat, _ = _caler(modele, None)

    assert modele.calculs == [cg.ETAPE_SANS_APPORT] and resultat.apports == []
    assert "« S2 »" in resultat.motif and "personne" in resultat.motif


def test_une_question_qui_ne_peut_pas_etre_posee_arrete_le_calage():
    modele = _Modele(DEBIT_NON_CALE, retournees=("S1",))
    ingenieur = _Ingenieur(modele, reponse=True)

    def en_panne(sections):
        raise OSError("partage coupe")
    ingenieur.demander_sens = en_panne

    resultat, _ = _caler(modele, ingenieur)

    assert modele.calculs == [cg.ETAPE_SANS_APPORT]
    assert "partage coupe" in resultat.motif


@pytest.mark.parametrize("debit", [
    [-275.0, -120.0, 0.0],            # ligne tracee a l'envers
    [-5.0, -3.0, 2.0],                # surtout negatif
    [5.0, 3.0, -2.0],                 # surtout positif
    [0.0, 0.0, 0.0],
    [-1.0, 1.0],                      # egalite : pas « surtout » negatif
    [float("nan"), -4.0, 1.0],
    [float("nan"), 4.0, -1.0],
])
def test_la_regle_est_celle_de_la_lecture_du_hdf(debit):
    """« Surtout negatif » se dit deux fois, dans calage.py et dans
    pont_hecras.py : les deux doivent juger pareil."""
    debit = np.array(debit)
    assert cg._surtout_negatif(debit) == _sens_du_debit(debit)[0]


# ---------------------------------------------------------------------------
# Le dossier de suivi : la chaine attend, le plugin repond
# ---------------------------------------------------------------------------

@pytest.fixture()
def suivi(tmp_path):
    s = sv.Suivi(tmp_path, APPORTS, SECTIONS)
    # L'ETAT MACHINE SEUL : figures et classeurs ne jouent pas ici.
    s._produire = lambda series=None: s._ecrire_etat()
    return s


def _repondre_pendant_l_attente(monkeypatch, dossier, *gestes):
    """Chaque attente de la chaine joue le geste suivant du plugin. Rend les
    etats que le plugin lisait a ces instants."""
    etats, restants = [], list(gestes)

    def attendre(_secondes):
        etats.append(noyau.lire_avancement(dossier))
        restants.pop(0)()
    monkeypatch.setattr(sv.time, "sleep", attendre)
    return etats


QUESTION = [{"nom": "S1", "min_m3s": -20.0, "max_m3s": 0.0}]


def test_la_chaine_attend_puis_lit_la_reponse_du_plugin(suivi, tmp_path,
                                                        monkeypatch):
    etats = _repondre_pendant_l_attente(
        monkeypatch, tmp_path,
        lambda: None,                                   # personne encore
        lambda: noyau.repondre_sens(tmp_path, True))

    assert suivi.demander_sens(QUESTION) is True

    # Pendant l'attente, le plugin lit la question ; apres, plus rien.
    assert [e["question"] for e in etats] == [{"sections": QUESTION}] * 2
    assert not etats[0]["termine"]
    assert "question" not in noyau.lire_avancement(tmp_path)
    assert not (tmp_path / sv.REPONSE_SENS).exists()


def test_arreter_se_lit_aussi(suivi, tmp_path, monkeypatch):
    _repondre_pendant_l_attente(
        monkeypatch, tmp_path, lambda: noyau.repondre_sens(tmp_path, False))

    assert suivi.demander_sens(QUESTION) is False


def test_une_reponse_d_avant_la_question_ne_vaut_pas(suivi, tmp_path,
                                                     monkeypatch):
    """La reponse d'un calage precedent, restee dans le dossier, ne doit pas
    faire continuer celui-ci sans que personne n'ait rien lu."""
    noyau.repondre_sens(tmp_path, True)
    etats = _repondre_pendant_l_attente(
        monkeypatch, tmp_path, lambda: noyau.repondre_sens(tmp_path, False))

    assert suivi.demander_sens(QUESTION) is False
    assert len(etats) == 1


def test_un_fichier_qui_ne_dit_ni_l_un_ni_l_autre_n_est_pas_une_reponse(
        suivi, tmp_path, monkeypatch):
    """Fichier vide ou en cours d'ecriture : la chaine attend encore."""
    reponse = tmp_path / sv.REPONSE_SENS
    etats = _repondre_pendant_l_attente(
        monkeypatch, tmp_path,
        lambda: reponse.write_text("", encoding="utf-8"),
        lambda: reponse.write_text("contin", encoding="utf-8"),
        lambda: noyau.repondre_sens(tmp_path, True))

    assert suivi.demander_sens(QUESTION) is True
    assert len(etats) == 3


@pytest.mark.parametrize("encodage, texte, attendu", [
    ("utf-16", "continuer\r\n", True),     # « echo continuer > … », PowerShell
    ("utf-8-sig", "Arreter \n", False),     # bloc-notes
    ("cp1252", "continuer\r\n", True),     # « echo continuer> … », cmd
])
def test_une_reponse_ecrite_a_la_main_se_lit(suivi, tmp_path, monkeypatch,
                                             encodage, texte, attendu):
    """Sans le plugin, le journal dit d'ecrire la reponse dans le fichier :
    l'encodage de la console ne doit pas couter le calcul de reference."""
    reponse = tmp_path / sv.REPONSE_SENS
    _repondre_pendant_l_attente(
        monkeypatch, tmp_path,
        lambda: reponse.write_bytes(texte.encode(encodage)))

    assert suivi.demander_sens(QUESTION) is attendu


def test_le_plugin_et_la_chaine_nomment_le_meme_fichier():
    """Jumeaux : le Python de QGIS ne peut pas importer suivi.py."""
    assert noyau.REPONSE_SENS == sv.REPONSE_SENS


def test_de_bout_en_bout_continuer_reprend_le_calage(suivi, tmp_path,
                                                     monkeypatch):
    modele = _Modele(REMOUS)
    _repondre_pendant_l_attente(
        monkeypatch, tmp_path, lambda: noyau.repondre_sens(tmp_path, True))

    resultat, journal = _caler(modele, suivi)

    assert modele.calculs.count(cg.ETAPE_SANS_APPORT) == 1
    assert [a.valide for a in resultat.apports] == [True, True]
    assert "reponse : continuer" in journal
    etat = json.loads((tmp_path / sv.ETAT_COURANT).read_text(encoding="utf-8"))
    assert "question" not in etat


# ---------------------------------------------------------------------------
# Ce que la fenetre demande
# ---------------------------------------------------------------------------

def test_la_question_nomme_les_lignes_et_les_deux_issues():
    texte = noyau.dire_question_sens({"sections": [
        {"nom": "S1", "min_m3s": -275.0, "max_m3s": 0.0},
        {"nom": "Pont <aval>", "min_m3s": -3.2, "max_m3s": 0.4}]})

    assert "« S1 »" in texte and "de -275 à 0 m³/s" in texte
    # Un nom de ligne est une saisie : il ne doit pas se lire comme du HTML.
    assert "« Pont &lt;aval&gt; »" in texte and "de -3,2 à 0,4 m³/s" in texte
    # Ce qui est garde, et ce que fait chaque choix.
    assert "calcul de référence" in texte
    assert "<b>Continuer</b>" in texte and "<b>Arrêter</b>" in texte
    assert "Remous" in texte and "RAS Mapper" in texte
