"""Gestionnaire QgsTask réel et cycle du dialogue, sans pip ni modèle métier."""
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qgis.core import QgsApplication
from qgis.PyQt.QtCore import QSettings, QTimer
from qgis.PyQt.QtTest import QTest
from qgis.PyQt.QtWidgets import QMainWindow
from calage_apports import installation, plugin


@pytest.fixture(scope="module")
def qgis_app(tmp_path_factory):
    if os.environ.get("QGIS_PREFIX_PATH"):
        QgsApplication.setPrefixPath(os.environ["QGIS_PREFIX_PATH"], True)
    app = QgsApplication.instance() or QgsApplication([], True)
    app.initQgis()
    app.setOrganizationName("ISL-UX-tests")
    app.setApplicationName("calage-test")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                      str(tmp_path_factory.mktemp("settings")))
    yield app
    app.processEvents()
    app.exitQgis()


def attendre(app, condition, secondes=5):
    limite = time.monotonic() + secondes
    while not condition() and time.monotonic() < limite:
        app.processEvents()
        QTest.qWait(10)
    assert condition(), "La tâche ou l'interface n'a pas répondu dans le délai."


@pytest.mark.parametrize("issue", ["succes", "echec", "exception"])
def test_gestionnaire_reste_reactif_et_ne_publie_que_le_succes(
        qgis_app, monkeypatch, tmp_path, issue):
    demarre, terminer = threading.Event(), threading.Event()
    python = tmp_path / "python"
    cle = "installation-test/" + issue
    QSettings().setValue(cle, "precedent")
    publications, resultats, battements = [], [], []

    def installer(base, journal, *, cible):
        assert threading.current_thread() is not threading.main_thread()
        assert cible == tmp_path
        journal("pip simulé, tâche QGIS réelle")
        demarre.set()
        if not terminer.wait(8):
            raise TimeoutError("Le test n'a pas libéré la tâche")
        if issue == "exception":
            raise RuntimeError("incident simulé")
        return (python, "vérifié") if issue == "succes" else (None, "pip inaccessible")

    def publier(chemin):
        assert threading.current_thread() is threading.main_thread()
        publications.append(chemin)

    monkeypatch.setattr(installation.noyau, "installer_interpreteur", installer)
    monkeypatch.setattr(installation.noyau, "restaurer_interpreteur", publier)
    tache = installation.TacheInstallation("python_base", tmp_path, cle)
    tache.resultat.connect(lambda *r: resultats.append(r))
    minuteur = QTimer()
    minuteur.timeout.connect(lambda: battements.append(True))
    minuteur.start(10)
    QgsApplication.taskManager().addTask(tache)
    try:
        attendre(qgis_app, lambda: demarre.is_set() and len(battements) >= 3)
        assert installation.installation_en_cours() is tache
        assert QSettings().value(cle) == "precedent"
        assert publications == []
    finally:
        terminer.set()
        attendre(qgis_app, lambda: len(resultats) == 1)
        minuteur.stop()
    assert publications == ([python] if issue == "succes" else [])
    assert QSettings().value(cle) == (str(python) if issue == "succes" else "precedent")
    assert resultats[0][0] == (python if issue == "succes" else None)
    assert "pip simulé" in resultats[0][2]
    attendre(qgis_app, lambda: installation.installation_en_cours() is None)


def test_fermeture_reouverture_et_dechargement_pendant_installation(
        qgis_app, monkeypatch, tmp_path):
    terminer, demarre = threading.Event(), threading.Event()
    appels, resultats = [], []

    def installer(base, journal, *, cible):
        appels.append(cible)
        journal("Attente du téléchargement simulé")
        demarre.set()
        if not terminer.wait(12):
            raise TimeoutError("test interrompu")
        return None, "réseau indisponible"

    monkeypatch.setattr(installation.noyau, "installer_interpreteur", installer)
    principale = QMainWindow()
    iface = SimpleNamespace(mainWindow=lambda: principale)
    premier = plugin.DialogueParametrage(iface)
    premier.show()
    tache = installation.TacheInstallation("python_base", tmp_path, "cycle-test")
    tache.resultat.connect(lambda *r: resultats.append(r))
    premier._suivre_installation(tache)
    QgsApplication.taskManager().addTask(tache)
    second = None
    try:
        attendre(qgis_app, demarre.is_set)
        assert all(not bouton.isEnabled() for bouton in premier._commandes_poste)
        premier.close()
        premier.show()
        premier._reprendre_installation()
        assert premier._tache_installation is tache
        # Un second clic ne demande aucun chemin et ne lance pas de second worker.
        premier._installer_interpreteur()
        assert len(appels) == 1
        greffon = plugin.PluginCalage(iface)
        greffon.fenetre = premier
        greffon.unload()
        assert premier._tache_installation is None
        assert installation.installation_en_cours() is tache
        second = plugin.DialogueParametrage(iface)
        attendre(qgis_app, lambda: second._tache_installation is tache)
        assert all(not bouton.isEnabled() for bouton in second._commandes_poste)
        second.close()  # finir sans réouvrir de boîte modale ou de fenêtre
    finally:
        terminer.set()
        attendre(qgis_app, lambda: len(resultats) == 1)
        if second is not None:
            attendre(qgis_app, lambda: second._tache_installation is None)
            assert all(bouton.isEnabled() for bouton in second._commandes_poste)
            assert not second.isVisible()
            assert not hasattr(second, "_erreur_installation")
            second.deleteLater()
        # unload() detruit deja la fenetre du greffon (CAL-06, 16/12/2026).
        from qgis.PyQt import sip
        if not sip.isdeleted(premier):
            premier.deleteLater()
        principale.deleteLater()
        qgis_app.processEvents()


def test_recherche_hors_gui_reprise_apres_fermeture_sans_installation_implicite(
        qgis_app, monkeypatch, tmp_path):
    demarre, terminer = threading.Event(), threading.Event()
    battements, choix, installations = [], [], []
    candidats = [{"chemin": tmp_path / "python", "version": (3, 12, 1),
                  "origine": "independant"}]

    def rechercher(journal, annule):
        assert threading.current_thread() is not threading.main_thread()
        journal("Vérification lente simulée")
        demarre.set()
        assert terminer.wait(8)
        return candidats

    monkeypatch.setattr(installation.noyau, "pythons_candidats", rechercher)
    monkeypatch.setattr(installation.noyau, "emplacement_venv_hecras", lambda: tmp_path)
    monkeypatch.setattr(plugin, "confirmer", lambda *a, **k: True)
    monkeypatch.setattr(installation.noyau, "installer_interpreteur",
                        lambda *a, **k: installations.append(True))
    principale = QMainWindow()
    fenetre = plugin.DialogueParametrage(SimpleNamespace(mainWindow=lambda: principale))

    def proposer(cible, trouves):
        assert threading.current_thread() is threading.main_thread()
        choix.append((cible, trouves))

    monkeypatch.setattr(fenetre, "_proposer_python", proposer)
    fenetre.show()
    minuteur = QTimer()
    minuteur.timeout.connect(lambda: battements.append(True))
    minuteur.start(10)
    fenetre._installer_interpreteur()
    tache = fenetre._tache_installation
    try:
        attendre(qgis_app, lambda: demarre.is_set() and len(battements) >= 3)
        fenetre._installer_interpreteur()
        assert fenetre._tache_installation is tache
        assert not choix and not installations
        fenetre.close()
        # La destination ne doit pas suivre un changement du paramétrage du poste.
        monkeypatch.setattr(installation.noyau, "emplacement_venv_hecras",
                            lambda: tmp_path / "autre")
    finally:
        terminer.set()
        attendre(qgis_app, lambda: fenetre._tache_installation is None)
        minuteur.stop()
    assert not fenetre.isVisible() and not choix and not installations
    assert fenetre._python_en_attente == (tmp_path, candidats)
    fenetre.show()
    attendre(qgis_app, lambda: len(choix) == 1)
    fenetre._choisir_python_recherche()
    assert choix == [(tmp_path, candidats)] and not installations
    fenetre.close()
    fenetre.deleteLater()
    principale.deleteLater()


@pytest.mark.parametrize("issue", ["annulation", "exception"])
def test_recherche_interrompue_ne_propose_aucune_installation(
        qgis_app, monkeypatch, tmp_path, issue):
    demarre, terminer = threading.Event(), threading.Event()
    resultats = []

    def rechercher(journal, annule):
        demarre.set()
        assert terminer.wait(8)
        if issue == "exception":
            raise RuntimeError("incident de recherche simulé")
        assert annule()
        return []

    monkeypatch.setattr(installation.noyau, "pythons_candidats", rechercher)
    tache = installation.TacheRecherchePython(tmp_path)
    tache.resultat.connect(lambda *r: resultats.append(r))
    QgsApplication.taskManager().addTask(tache)
    try:
        attendre(qgis_app, demarre.is_set)
        if issue == "annulation":
            tache.cancel()
    finally:
        terminer.set()
        attendre(qgis_app, lambda: bool(resultats))
    assert resultats[0][0] is None
    assert ("annulée" if issue == "annulation" else "incident") in resultats[0][1]


# --- sous quelle clé l'interpréteur et la chaîne sont mémorisés ---------------
# Aucun test ne le vérifiait (constat du 10/11/2026) : les tests ci-dessus
# emploient des clés d'essai. Écrire sous une clé et relire sous une autre
# ferait perdre l'interpréteur à chaque ouverture de QGIS, sans erreur.

def test_la_page_ecrit_sous_les_cles_que_le_plugin_relit(qgis_app):
    principale = QMainWindow()
    fenetre = plugin.DialogueParametrage(SimpleNamespace(mainWindow=lambda: principale))
    try:
        page = fenetre.page_aide
        assert page._cle_interpreteur == plugin.PluginCalage.CLE_INTERPRETEUR
        assert page._cle_chaine == plugin.PluginCalage.CLE_CHAINE
        # RENOMMER UNE CLE, C'EST OUBLIER LE REGLAGE DE CHAQUE POSTE.
        assert plugin.PluginCalage.CLE_INTERPRETEUR == "calage_apports/interpreteur"
        assert plugin.PluginCalage.CLE_CHAINE == "calage_apports/dossier_chaine"
    finally:
        fenetre.deleteLater()
        principale.deleteLater()
        qgis_app.processEvents()


def test_l_ouverture_relit_ce_que_l_installation_a_memorise(
        qgis_app, monkeypatch, tmp_path):
    python = tmp_path / "venv" / "python.exe"
    chaine = tmp_path / "chaine"
    reglages = QSettings()
    reglages.setValue(plugin.PluginCalage.CLE_INTERPRETEUR, str(python))
    reglages.setValue(plugin.PluginCalage.CLE_CHAINE, str(chaine))
    retablis = {}
    monkeypatch.setattr(plugin.noyau, "interpreteur_hecras", lambda: None)
    monkeypatch.setattr(plugin.noyau, "definir_chaine",
                        lambda dossier: retablis.update(chaine=dossier))
    monkeypatch.setattr(plugin.noyau, "restaurer_interpreteur",
                        lambda chemin: retablis.update(interpreteur=chemin))
    try:
        plugin.PluginCalage._restaurer_chaine(
            object.__new__(plugin.PluginCalage))
    finally:
        reglages.remove(plugin.PluginCalage.CLE_INTERPRETEUR)
        reglages.remove(plugin.PluginCalage.CLE_CHAINE)

    assert retablis == {"chaine": str(chaine), "interpreteur": str(python)}


def test_dechargement_detruit_la_fenetre(qgis_app, monkeypatch):
    """CAL-06 (16/12/2026) : apres unload, la fenetre fermee survivait, cachee,
    et ses listes de couches appelaient encore son code a chaque couche retiree
    du projet — celui d'un module decharge apres une mise a jour."""
    from qgis.core import QgsProject, QgsVectorLayer
    from qgis.PyQt import sip
    from qgis.PyQt.QtCore import QCoreApplication, QEvent

    appels = []
    monkeypatch.setattr(plugin.DialogueParametrage, "_maj_resume",
                        lambda self, *_: appels.append(self))
    principale = QMainWindow()
    iface = SimpleNamespace(mainWindow=lambda: principale)
    greffon = plugin.PluginCalage(iface)
    greffon.fenetre = fenetre = plugin.DialogueParametrage(iface)
    fenetre.show()
    axe = QgsVectorLayer("LineString?crs=EPSG:2154", "axe essai", "memory")
    QgsProject.instance().addMapLayer(axe)
    ident = axe.id()
    try:
        fenetre.combo_axe.setLayer(axe)
        assert appels, "la liste de l'axe doit appeler _maj_resume"
        greffon.unload()
        detruire = QEvent.Type.DeferredDelete      # entier sous Qt 5, enum sous Qt 6
        QCoreApplication.sendPostedEvents(None, getattr(detruire, "value", detruire))
        qgis_app.processEvents()
        appels.clear()
        QgsProject.instance().removeMapLayer(ident)
        qgis_app.processEvents()
        assert appels == []
        assert sip.isdeleted(fenetre)
    finally:
        if ident in QgsProject.instance().mapLayers():
            QgsProject.instance().removeMapLayer(ident)
        principale.deleteLater()
