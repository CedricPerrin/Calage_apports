"""
L'etape Suivi pose la question du sens (16/12/2026) : ce qu'elle DOIT faire.

Decision de Cedric, mot pour mot : « Arreter et demander ». Apres le calcul de
reference, une section au debit surtout negatif arrete le calage, qui attend
dans le dossier de suivi (src/test_question_sens.py : la chaine, sans QGIS).
La page doit alors :

  - le dire dans la banniere, sections nommees ;
  - poser UNE question, deux boutons a l'infinitif, « Arreter » par defaut,
    a l'echappement et quand la boite se ferme sans choix ;
  - ecrire la reponse la ou la chaine l'attend, et ne pas reposer la question
    tant que la chaine ne l'a pas lue ;
  - ne rien demander pour un calage mort, termine, ou tant que la page n'est
    pas a l'ecran ;
  - refuser « Continuer » si HEC-RAS est ouvert : l'ingenieur vient peut-etre
    d'y regarder sa ligne, et un calcul lance HEC-RAS ouvert perd le calage.

Sous le Python de QGIS :

    QT_QPA_PLATFORM=offscreen python3 -m pytest src/test_question_sens_fenetre.py -q
"""
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC.parent))
sys.path.insert(0, str(SRC))

pytest.importorskip("qgis.core")

from calage_apports import noyau, page_suivi, socle  # noqa: E402
from test_alertes_suivi import atelier  # noqa: E402,F401  (fixture)
from test_peinture_suivi import qgis_app  # noqa: E402,F401  (fixture)

QUESTION = [{"nom": "S_A1", "min_m3s": -20.0, "max_m3s": 0.0}]


class _Ingenieur:
    """Ce que la boite a montre, et le bouton choisi. HEC-RAS : ferme."""

    def __init__(self, monkeypatch, continuer, hecras=False):
        self.continuer, self.boites, self.refus = continuer, [], []
        monkeypatch.setattr(page_suivi, "confirmer", self)
        monkeypatch.setattr(noyau, "hecras_ouvert", lambda: hecras)
        monkeypatch.setattr(page_suivi.QMessageBox, "warning",
                            lambda *a, **k: self.refus.append(a[1:]))

    def __call__(self, parent, titre, texte, oui, non):
        self.boites.append((titre, texte, oui, non))
        return self.continuer


def _calage_qui_attend(at):
    """La chaine a pose sa question et attend (suivi.Suivi.demander_sens)."""
    s = at.suivi(["A1", "A2"])
    s.question = {"sections": QUESTION}
    s._ecrire_etat()
    return s


def _reponse(at):
    chemin = at.dossier / noyau.REPONSE_SENS
    return chemin.read_text(encoding="utf-8") if chemin.exists() else None


def test_la_page_nomme_la_ligne_et_demande(atelier, monkeypatch):
    ingenieur = _Ingenieur(monkeypatch, continuer=True)
    _calage_qui_attend(atelier)

    atelier.page._peindre_suivi()

    (_titre, texte, oui, non), = ingenieur.boites
    assert "« S_A1 »" in texte and "calcul de référence" in texte
    assert (oui, non) == ("Continuer le calage", "Arrêter le calage")
    assert _reponse(atelier) == "continuer"
    # La page le dit aussi, pour qui revient apres la boite.
    banniere = atelier.page.label_suivi_banniere.text()
    assert "en attente" in banniere and "« S_A1 »" in banniere


def test_arreter_s_ecrit_sans_consulter_hecras(atelier, monkeypatch):
    ingenieur = _Ingenieur(monkeypatch, continuer=False, hecras=True)
    _calage_qui_attend(atelier)

    atelier.page._peindre_suivi()

    assert _reponse(atelier) == "arreter" and ingenieur.refus == []


def test_une_boite_fermee_sans_choix_vaut_arreter(atelier, monkeypatch):
    """La vraie boite : « Arreter » par defaut et a l'echappement, et aucun
    bouton clique vaut « Arreter »."""
    vues = []

    def fermer(boite):
        vues.append((boite.defaultButton().text(), boite.escapeButton().text(),
                     sorted(b.text() for b in boite.buttons())))
        return 0
    monkeypatch.setattr(socle.QMessageBox, "exec", fermer)
    _calage_qui_attend(atelier)

    atelier.page._peindre_suivi()

    assert vues == [("Arrêter le calage", "Arrêter le calage",
                     ["Arrêter le calage", "Continuer le calage"])]
    assert _reponse(atelier) == "arreter"


def test_la_question_n_est_pas_reposee_tant_que_la_chaine_n_a_pas_lu(
        atelier, monkeypatch):
    ingenieur = _Ingenieur(monkeypatch, continuer=True)
    _calage_qui_attend(atelier)

    atelier.page._peindre_suivi()
    atelier.page._peindre_suivi()

    assert len(ingenieur.boites) == 1


def test_la_question_ne_s_ouvre_pas_sur_elle_meme(atelier, monkeypatch):
    """Le minuteur du Suivi bat pendant que la boite est ouverte."""
    ingenieur = _Ingenieur(monkeypatch, continuer=True)
    _calage_qui_attend(atelier)
    choisir = ingenieur.__call__

    def minuteur_pendant_la_boite(*a, **k):
        atelier.page._peindre_suivi()
        return choisir(*a, **k)
    monkeypatch.setattr(page_suivi, "confirmer", minuteur_pendant_la_boite)

    atelier.page._peindre_suivi()

    assert len(ingenieur.boites) == 1


def test_continuer_est_refuse_tant_que_hecras_est_ouvert(atelier, monkeypatch):
    ingenieur = _Ingenieur(monkeypatch, continuer=True, hecras=True)
    _calage_qui_attend(atelier)

    atelier.page._peindre_suivi()

    assert _reponse(atelier) is None, "le calage reprendrait, HEC-RAS ouvert."
    (titre, message), = ingenieur.refus
    assert "HEC-RAS" in titre and "Fermer HEC-RAS" in message
    # La question reste posee : elle revient au tour suivant.
    atelier.page._peindre_suivi()
    assert len(ingenieur.boites) == 2


@pytest.mark.parametrize("cas", ["mort", "termine", "page cachee", "sans question"])
def test_pas_de_question_hors_de_propos(atelier, monkeypatch, cas):
    ingenieur = _Ingenieur(monkeypatch, continuer=True)
    s = _calage_qui_attend(atelier)
    if cas == "mort":
        monkeypatch.setattr(noyau, "processus_vivant", lambda pid: False)
    elif cas == "termine":
        s.conclure(False, "arret", 1)
    elif cas == "page cachee":
        atelier.page.hide()
    else:
        s.question = None
        s._ecrire_etat()

    atelier.page._peindre_suivi()

    assert ingenieur.boites == [] and _reponse(atelier) is None
    if cas == "mort":
        assert "Calage interrompu" in atelier.page.label_suivi_banniere.text()


def test_une_reponse_qui_ne_s_ecrit_pas_est_dite(atelier, monkeypatch):
    ingenieur = _Ingenieur(monkeypatch, continuer=True)
    _calage_qui_attend(atelier)
    erreurs = []
    monkeypatch.setattr(page_suivi.QMessageBox, "critical",
                        lambda *a, **k: erreurs.append(a[1:]))

    def partage_coupe(dossier, continuer):
        raise OSError("partage coupe")
    monkeypatch.setattr(noyau, "repondre_sens", partage_coupe)

    atelier.page._peindre_suivi()

    (_titre, message), = erreurs
    assert "partage coupe" in message and "attend" in message
    assert len(ingenieur.boites) == 1


# ---------------------------------------------------------------------------
# La question de fin : recalculer le plan final sur la duree d'origine ?
# (decision du 24/12/2026 ; la chaine : src/test_fenetre_pleine.py)
# ---------------------------------------------------------------------------

def _calage_termine_qui_demande(at):
    s = at.suivi(["A1", "A2"])
    s.question = {"type": "fenetre", "duree_h": 26.4, "pleine_h": 48.0}
    s._ecrire_etat()
    return s


@pytest.mark.parametrize("recalculer, mot", [(True, "recalculer"),
                                             (False, "garder")])
def test_la_question_de_fin_dit_les_deux_durees(atelier, monkeypatch,
                                                recalculer, mot):
    ingenieur = _Ingenieur(monkeypatch, continuer=recalculer)
    _calage_termine_qui_demande(atelier)

    atelier.page._peindre_suivi()

    (_titre, texte, oui, non), = ingenieur.boites
    texte = texte.replace("\u00a0", " ")
    assert "<b>26 h 24</b>, pour <b>48 h</b>" in texte
    assert (oui, non) == ("Recalculer le plan final", "Garder le plan final")
    assert _reponse(atelier) == mot
    banniere = atelier.page.label_suivi_banniere.text().replace("\u00a0", " ")
    assert "26 h 24, pour 48 h" in banniere
    assert "référence" not in banniere, "la banniere du sens, pas celle-ci"


def test_recalculer_est_refuse_tant_que_hecras_est_ouvert(atelier, monkeypatch):
    ingenieur = _Ingenieur(monkeypatch, continuer=True, hecras=True)
    _calage_termine_qui_demande(atelier)

    atelier.page._peindre_suivi()

    assert _reponse(atelier) is None and len(ingenieur.refus) == 1


def test_fermer_la_boite_de_fin_garde_le_plan_final(atelier, monkeypatch):
    defauts = []

    def fermer(boite):
        defauts.append((boite.defaultButton().text(),
                        boite.escapeButton().text()))
        return 0
    monkeypatch.setattr(socle.QMessageBox, "exec", fermer)
    _calage_termine_qui_demande(atelier)

    atelier.page._peindre_suivi()

    assert defauts == [("Garder le plan final", "Garder le plan final")]
    assert _reponse(atelier) == "garder"
