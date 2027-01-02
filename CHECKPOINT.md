# CHECKPOINT — Calage des apports (ISL Ingénierie)

## 2 janvier 2027 (le motif d'un calage arrêté en rouge, même branche)

Audit du jour : 99 mots, et « le modèle répond de façon trop non linéaire » sur une rivière linéaire.

- Trois phrases : ce qui manque (volume, pointe, forme de l'essai retenu), ce qui a été essayé, le
  geste en dernier. `calage._motiver_essais_epuises`, `_retenir_apport`, `GESTE_DECALAGE`.
- Le geste ne nomme une cause que si elle est mesurée : le volume déjà là sans l'apport, ou la pointe
  qui montait encore (et qu'un nombre d'essais raisonnable y suffirait). Sinon : « À vérifier d'abord :
  Δt ». Un calcul rejeté garde sa cause seule.
- Les alertes du diagnostic ne sont plus recopiées dans le motif : `avancement.md` les porte.
- Ni le calcul, ni le nombre d'essais, ni le verdict ne changent : seuls 27 textes de
  `reference_journal_caler.json` et 2 de `reference_livrables_chaine.json` sont retouchés.
- À refaire à la fusion : la note méthodologique (`contenu.py` est à jour, pas le .docx).

## 2 janvier 2027 (un second décalage en dernier recours, branche `second-decalage-en-repli`)

Demande de Cédric : « Peux-tu coder le Delta T en valise de repli ? ». Ni fusionné, ni version, ni
archive, ni HEC-RAS réel.

- **Quand.** Recherche arrêtée sur l'objectif (arrêts 3, 4 et 5 du § 2.4 de STATUT) et objectif
  dégradé non tenu. Jamais après un calcul rejeté, une section illisible ou une section déjà trop
  forte. `calage._essayer_second_decalage`, appelée par `caler()` juste avant le verdict.
- **Quoi.** `second_decalage` : à ±12 h du premier Δt, celui qui donne l'apport le moins heurté,
  parmi ceux où la crue reste dans la simulation et où la section ne reçoit pas déjà trop.
  `transit_mesure` : le trajet de l'apport à la section, lu sur le premier essai ; la correction est
  avancée d'autant (`_avancer`). Au plus `nb_max_essais` essais de plus.
- **Ce qui ne change pas.** 46 scénarios figés sur 55 sont identiques au bit près, les neuf autres
  le sont jusqu'à la ligne « Dernière tentative ». Sur 1 780 calages inventés (rivière linéaire de
  Hayami et rivière 1D inertielle, cibles jumelles, décalées ou d'un autre modèle), les 1 384 qui
  aboutissaient gardent les mêmes apports et le même nombre de calculs.
- **Ce que ça rattrape.** 396 s'arrêtaient ; 275 vont au bout, 239 conformes, pour 2,0 à 5,2 calculs
  de plus par calage arrêté. Un seul des deux leviers fait nettement moins bien (sur 307 arrêts :
  138 avec le seul Δt, 76 avec le seul trajet, 208 avec les deux, 185 avec Δt = 0 et le trajet).
- **Références retouchées, pas refigées** : neuf scénarios de `reference_journal_caler.json`, le cas
  `calage/apport_echoue` de `reference_livrables_chaine.json`.
- L'alerte « apport plus fort que la cible » tient compte du trajet : sinon elle sortait à chaque
  repli, l'apport partant avant la cible.

Relecture indépendante le même jour, corrigée avec ses tests :

- pas de dernière tentative quand la section dépasse déjà la pointe cible sans l'apport : il ne sait
  qu'ajouter du débit (106 calculs perdus sur 148 dans 1 500 tirages du relecteur) ;
- pas non plus après un recalcul rejeté de l'essai orange ;
- une panne pendant la tentative rend l'état d'avant, et le motif donne sa cause ;
- cible au pas irrégulier : les deux mesures se font au pas médian ;
- `reconstruire_livrables` lit une fenêtre et un Δt par apport, même après une tentative ;
- les trois tests « ne le cherche pas » ne pouvaient pas échouer.

Limites connues : au premier essai de la tentative, la règle écrite en A3 de `iterations.xlsx` ne
s'applique pas (l'apport repart de zéro) ; après un échec, les courbes du Suivi restent celles du
dernier essai ; un trajet de plus de 6 h n'est pas mesuré.

À faire : l'essayer sur un vrai calage en rouge ; à la fusion, dire le dernier recours au § 1.5 de la
note méthodologique (`.docx`), qui ne le connaît pas.

## 26 décembre 2026 (sept majeurs d'un second audit, branche `correctifs-majeurs-2026-12-26`)

Un commit par constat, chacun avec son test. Ni fusionné, ni version, ni archive. Un second lecteur a
relu la branche le même jour : ses constats sont corrigés dans des commits à part, repris ci-dessous.

- **n° 4, numpy 1.** `criteres.trapeze` choisit seul entre `np.trapezoid` et `np.trapz` ; toute la
  chaîne l'emploie.
- **n° 20, cellule en texte.** `controle_donnees.cellules_sans_nombre`, appelée par
  `noyau._fautes_des_cibles` et `pont_hecras._refuser_cibles_fausses`. Rien n'est converti.
  `noyau.prolonger_cibles` refuse aussi : des débits en texte devenaient des zéros. Refusés de même :
  une colonne entière en dates ou en durées (`nombres`), un `Temps_h` vide en face d'un débit avant
  le dernier temps saisi. Seules comptent les cibles que la chaîne cale (`cibles_a_caler`).
- **n° 19, section renommée.** `noyau._cibles_retirees`, `_reprendre_retiree` : feuille
  « Cibles_retirees », chaque cible avec son temps. Rendue si le nom revient et si `Temps_h` n'a
  pas changé dessous. Un cas de `reference_noyau_classeur.json` refait : la feuille s'ajoute. Toute
  colonne « Cible_… » non vide de cette feuille est gardée, en-tête corrigé à la main compris.
- **n° 23, fichiers non déclarés.** `PiloteHecRas._refuser_ecrasement`, dans `preparer()` puis à
  chaque étape. Seuls comptent les numéros que le calage prendra : les étapes sont déroulées
  d'avance (`etapes_prevues`), avec les fichiers que chacune libère (`_homonymes`). La géométrie ne
  compte qu'à la préparation. 400 projets tirés au hasard : le refus égale ce qui serait écrasé.
- **n° 24, géométrie de l'ingénieur.** `PiloteHecRas._cree_par_la_chaine`, au remplacement et à
  l'élagage. Vaut aussi pour le flux : le plan source remplacé laisse le sien. Celui d'un AUTRE
  plan au nom du plan final part, comme avant ; la question du lancement le nomme
  (`noyau.flux_remplaces`), l'avertissement de la ligne de commande non.
- **n° 25, section retracée.** `pont_hecras._reprendre_traces_du_texte`. Aucune référence refaite.
- **n° 26, cible coupée.** `controle_donnees.cibles_coupees` et `duree_simulee`, au lancement des
  deux côtés ; `PiloteHecRas.definir_forme` dit la prolongation. `reconstruire_livrables` n'est
  pas concerné. `noyau.prolonger_cibles` refuse les mêmes cibles.

Hypothèses à valider :

1. Une cellule en texte se refuse, elle ne se convertit pas, même « 0,5 ».
2. Cible coupée : seuil de 5 % du volume de la cible, tolérance de volume par défaut, pour la
   queue tenue au dernier débit, comptée au-dessus du plus bas débit de la cible. Un débit de base
   tenu passe. Une décrue seule, coupée à son plus bas débit, passe aussi : le journal la dit.
3. Sans les titres d'étape (pilote appelé hors du pont), la garde du n° 23 compte un numéro neuf
   par apport et peut refuser pour un numéro jamais pris.
4. Une géométrie dont le titre n'est pas `Nom_clone_geometrie` est à l'ingénieur ; sans ce nom
   (ligne de commande), les copies s'accumulent. Le flux du plan source reste toujours ; celui
   d'un autre plan remplacé part s'il porte le titre de ce plan, comme les copies de la chaîne.
5. Deux tracés à moins de 1 cm, dans le même sens, sont le même.
6. Un hydrogramme retiré deux fois sous le même nom : seul le dernier reste.

À essayer sur poste : une vraie relance, une section retracée puis rechargée, un `.prj` réécrit par
HEC-RAS. Vus, non corrigés : un objet supprimé du `.gXX` revient du `.gXX.hdf` au rechargement ; le
contrôle d'implantation (`controler_contre_modele`) lit encore les tracés du `.hdf` ; une cellule de
débit vide, « NA » ou en erreur d'Excel (« #N/A ») au droit du pic part au lancement, seul le compte
rendu du contrôle la dit ; les `.bak` de ras-commander restent dans le dossier du modèle.

Les fichiers de débits s'accumulent d'un recalage à l'autre quand le plan final remplace chaque fois
le plan source : le flux de ce plan reste toujours (hypothèse 4), un de plus par recalage. Laissé tel
quel : rien ne distingue le flux de l'ingénieur d'une copie du même nom.

## 24 décembre 2026 (défauts critiques de l'audit, sans montée de version ni archive)

Audit du 24/12/2026 : `0-PIO\Plugins QGIS\2026-12-24_Audits\Audit_Calage_apports.md`.
Consigne de Cédric du même jour : corriger directement sur `main`, rien de publié pour QGIS.

- **C1, reprise en « autre géométrie / autre flux ».** Le flux choisi à l'étape Modèle
  remplaçait celui de l'étape : l'amont calé revenait à zéro. `pont_hecras._construire_pilote`
  ne substitue plus rien en reprise.
- **C2, fenêtre raccourcie en reprise.** `PiloteHecRas._rendre_fenetre_pleine` écrit la fenêtre
  entière dans le plan de travail avant le calcul de référence, retard de l'axe compris
  (`_retard_de_l_etape`). La reprise calcule donc plus longtemps qu'avant à son premier calcul.
- **C3, calcul inachevé.** `pilote_hecras._calcul_inacheve`, appelé par `calculer()`.
- **C4, sessions HEC-RAS tuées.** `details_processus`, `est_interface`, `processus_du_calcul`,
  `PiloteHecRas._hecras_du_calcul`. Essayé sur poste en lecture seule (1,3 s, quatre calculs
  réels d'un autre projet) : chaque projet ne reconnaît que ses processus.
- **Décision « pas de plafond, une alerte »** (m3) : `calage._signaler_apport_fort`.
- **Décision « proposer un dernier calcul »** (M6) : `calage.dire_fenetre_raccourcie`,
  `calage.proposer_fenetre_pleine`, `Suivi.demander_fenetre`,
  `PiloteHecRas.recalculer_fenetre_pleine`, `noyau.dire_question_fenetre`, page Suivi.
- **Références retouchées, pas refigées** : quatre lignes d'alerte dans
  `reference_journal_caler.json` (trois scénarios) et deux textes de synthèse dans
  `reference_livrables_chaine.json`. Aucun nombre calculé ne change.
- **Tests** : `src/test_reprise.py`, `src/test_fin_de_calcul.py`, `src/test_fenetre_pleine.py`,
  et quatre cas de plus dans `src/test_question_sens_fenetre.py`, tous inscrits à la CI.
- **À essayer sur poste** : une reprise réelle ; un calcul rendu instable (libellé de
  « Solution », retour du contrôleur COM en 7.0.2) ; HEC-RAS ouvert pendant un calage ; la
  question de fin, puis « Recalculer le plan final ».

**Suite, le même jour.** Consigne : « Corrige tout ce qui ne nécessite pas mon arbitrage ».

- **Résultats.** M2 : `calage._corriger_calendrier`, `_prolonger_residuel`,
  `_fin_de_l_evenement`. M3 : `calage._fenetre_non_simulee` (couverture seule ; un décalage
  plus long que la fenêtre reste jugé à la fin, comme avant). M5 :
  `pilote_hecras.options_du_debit`, au contrôle et dans `preparer()`. M7 :
  `calage._fenetre_de_la_cible`. M9 : `noyau.prolonger_cibles`, colonne par colonne. M10 :
  `geometrie.profil_dans_le_sens`. m2 : `criteres._pas_de_densification`. m5 :
  `pont_hecras._nombre_parametre`. m6 : `ResultatCalage.bilan_masse_pct`. m12 :
  `reconstruire_livrables`.
- **Protections.** M1 : `plugin._lancement_sans_etat`. M4 : `psutil` dans `PAQUETS_HECRAS`. M8 :
  `PiloteHecRas._effacer_objet`, le `.hdf` d'abord. M11 : refus de composer HEC-RAS ouvert,
  `PiloteHecRas._exiger_sections`. m7 : `geometrie.ecrire_dans_geometrie` rend le fichier tel
  quel en cas d'échec. m8 : `plugin._lignes_nommees`. m9 : `elaguer_etapes`. m10 : message
  « Projection supposée ». m11 : `PYTHON_MINIMUM = (3, 10)`.
- **Entretien.** m13 : `reference_pilote_recadence.json` refigé (retard du changement de format
  des débits du 16/12 ; écart maximal 0,005 m³/s, seule différence) ; trois filets oubliés
  rejoignent la CI ; `terrain_de_geometrie` lit aussi le chemin hors de Windows. m14 :
  `noyau.chemins_du_classeur` retiré ; `_coherence_decalage` reste, le banc s'en sert.
- **Références** : là où l'ancien et le nouveau s'accordent à la tolérance du filet, l'ancien
  reste au bit près. Changent : la colonne du bilan de masse (tous les cas), les durées de
  `douze_apports…` (un calcul de plus), la figure du profil de `debit_de_base…` (écart de
  12,7 % à 0), les réglages illisibles dits au journal, les arguments `sens` et `pk_origine`.
- **Tests** : `src/test_apports_justes.py`, `src/test_protections.py`, trois cas de fenêtre.
- **m1, décidé le 24/12 au soir** : le lancement refuse une cible dont les temps n'augmentent
  pas, ou dont un débit est négatif (`noyau._fautes_des_cibles`,
  `pont_hecras._refuser_cibles_fausses`). Seules comptent les lignes lues : un temps en face
  d'un débit.
- **m4, décidé le 25/12** (« Je veux pas qu'on puisse fixer la fenêtre ») : `Fenetre_t0_h` et
  `Fenetre_tf_h` sont retirés (`Configuration`, `fenetre_injection`, modèle, aide). Un ancien
  fichier qui les porte tourne sans elles, avec un avertissement (`pont_hecras._configuration`).
  La fenêtre de *simulation* (`Simulation_debut`, `Simulation_fin`) n'est pas concernée.
  Références retouchées sans refiger : cinq cas de fenêtre imposée et les deux clés retirés,
  aucun nombre changé. Plus rien n'attend une décision dans l'audit.

## 16 décembre 2026 (correctifs de l'audit de code, sans montée de version, non poussés)

Audit `D:\1-Dev\2-Ressources\2.4-Veille\audit_code_plugins_2026-12-16\calage.md`.
Un commit par constat, sur `main`, à relire avant de pousser.

- **CAL-02, sens du débit d'une reference line : sens du tracé.** Décision de Cédric du
  16/12/2026, mot pour mot : « Sens de tracé de la ligne ». Le plugin n'oriente plus rien :
  `pont_hecras.lire_serie_hdf` rend le débit dans le sens du tracé (`_orienter` devient
  `_sens_du_debit`, qui dit sans retourner ; attribut `debit_surtout_negatif` au lieu de
  `orientation_inversee`). Changent : le calage (`PiloteHecRas.lire_section`), la
  reconstruction des livrables (`reconstruire_livrables`) et la commande `hydrogramme` du
  pont. Le contrôle des données ne lit pas les résultats : une ligne surtout négative est dite
  au journal dès le calcul de référence (AVERTISSEMENT, une fois par ligne : la retracer dans
  l'autre sens dans HEC-RAS) ; le calage n'est pas arrêté. L'alerte de `ad49a8c` (changement
  de sens entre deux lectures) est retirée : plus rien n'est retourné. Règle d'avant (« ramenée
  à une convention positive vers l'aval », `STATUT.txt` § 3) levée. Filet
  `reference_pont_lecture.json` refigé : 116 cas relus par script, seuls changent le nom de
  l'attribut et le signe des 10 séries autrefois retournées. Tests : `src/test_lecture_hdf.py`.
- **CAL-02, suite du soir : arrêter et demander.** Décision de Cédric du 16/12/2026 au soir,
  mot pour mot : « Arrêter et demander ». La phrase ci-dessus « le calage n'est pas arrêté »
  ne vaut plus pour le calcul de référence : une ligne tracée à l'envers faisait échouer le
  calage après des heures d'essais. Désormais, après le premier calcul de référence, si le
  débit d'une section est surtout négatif, le calage attend avant tout essai et l'étape Suivi
  demande : « Continuer le calage » (remous, ligne bien tracée) ou « Arrêter le calage » (ligne
  à retracer dans RAS Mapper ; bouton par défaut et d'échappement).
  - Chaîne : `calage._sens_accepte` (appelé par `_calculer_reference` avant le retard de
    l'axe, une seule fois) nomme les sections et appelle `suivi.Suivi.demander_sens`, qui
    publie la question dans `avancement.json` (clé `question`, absente le reste du temps) et
    attend `reponse_sens.txt` dans le dossier de suivi (« continuer » ou « arreter »),
    sans limite de durée. « Continuer » reprend sur les résiduels déjà lus : rien n'est
    recalculé pour la question. « Arrêter » : aucun essai, verdict non conforme, motif qui
    nomme les sections. Sans suivi, ou question impossible à publier : arrêt.
  - Plugin : `page_suivi._demander_sens` (bannière « Calage en attente d'une réponse », puis
    boîte `socle.confirmer`), texte dans `noyau.dire_question_sens`, réponse écrite par
    `noyau.repondre_sens`. La boîte ne s'ouvre que page Suivi à l'écran, calage vivant, une
    fois par question. « Continuer » est refusé tant que HEC-RAS est ouvert (garde ajoutée,
    non demandée : on va voir la ligne dans RAS Mapper pendant l'attente).
  - Aucun réglage nouveau. Personne devant l'écran : le calage attend ; rien ne tranche à la
    place de l'ingénieur. Sans le plugin, le journal dit dans quel fichier répondre.
  - L'AVERTISSEMENT de `PiloteHecRas.lire_section` reste : une ligne qui ne devient négative
    qu'à un essai n'arrête rien. Après « Continuer », le retard de l'axe temporel refait le
    calcul de référence comme avant, sans reposer la question.
  - Documents : aide du plugin (« Pièges à connaître », signe du débit), `STATUT.txt` § 2.8
    et § 3. Tests : `src/test_question_sens.py` (24, sans QGIS) et
    `src/test_question_sens_fenetre.py` (11, sous QGIS), inscrits à la CI. Filet de `caler()`
    figé localement sur `dcaf886` : aucun écart.
  - Non vérifié : aucun calcul HEC-RAS réel, aucune recette à l'écran. Limites : si la ligne
    est retracée pendant l'attente puis « Continuer » choisi, le calcul de référence gardé est
    celui de l'ancien tracé (le texte de la boîte dit d'arrêter d'abord) ; rien ne prévient
    l'ingénieur tant que l'étape Suivi n'est pas à l'écran ; la note méthodologique
    (`src/figures_note/contenu.py`) dit encore « convention positive vers l'aval ».
- **CAL-03, retard de l'axe temporel : toutes les entrées de débit.** `retarder_hydrogrammes`
  ne retardait que la zone 2D nommée ; une autre zone 2D et un bief 1D gardaient leurs heures,
  sans un mot. Il retarde maintenant tout tableau « Flow Hydrograph » du fichier (nouvelle
  `_tables_de_debit`), sauf un bloc orphelin par son nom ; les apports de la zone restent
  prolongés. `PiloteHecRas.retarder` juge l'homogénéité des pas sur toutes ces entrées : un
  pas différent dans une autre zone refuse le retard (le calage continue sans, cause au
  journal, comme avant). Un bloc d'une zone devenue orpheline est retardé lui aussi (sans
  effet : HEC-RAS l'ignore) et compte dans ce jugement. Tests : `src/test_defauts_mineurs.py`
  (deux ajoutés, un attendu étendu au bloc de l'autre zone).
- **CAL-04, une grandeur NaN n'est plus « dans les clous ».** `ecarts_normalises` rend une
  violation infinie pour un volume, une pointe ou une forme non finis : l'essai n'est plus
  admissible et un essai sain le déloge du rang de meilleur. `concordance()` ne change pas.
  Tests : `src/test_defauts_mineurs.py` (cinq cas). Filet de `caler()` (57 scénarios, figé
  localement sur `a4158cf`) : aucun écart.
- **Débits arrondis à deux décimales (transposition C, point 6).** `_table_debits` écrivait en
  `.2f` (0,0537 → 0,05 ; 0,004 → 0). `_champ_debit` écrit le plus de décimales qui tiennent
  dans le champ de 8 caractères, zéro de tête omis comme HEC-RAS (« .0537000 ») : au pire
  2·10⁻⁶ relatif (« -1234.57 »). `imposer_intervalle_apport` relit du fichier la table qu'il
  vient d'écrire et la compare à la série demandée (tolérance 1·10⁻⁴ relatif plus
  1·10⁻⁶ m³/s, `TOLERANCE_RELECTURE_*`) ; hors tolérance, le fichier reprend ses octets et
  l'erreur nomme l'écart. Tests : `src/test_recadencage_ecart.py` (quatorze cas). Le filet
  `reference_pilote_recadence.json` (figé sous Linux, ras-commander 0.99.2) passe en mode de
  repli, débits à 0,01 près ; il n'est pas refigé.
  Complément du même jour : comme HEC-RAS, les zéros de fin et le point d'un entier ne sont
  plus écrits (5.0 → « 5 », 0,0537 → « .0537 », 1/3 → « .3333333 ») ; deux champs ne se
  collent que lorsqu'il le faut. Précision inchangée.
  `appliquer_facteur` (chaque essai) écrivait par `RasUnsteady.write_table_to_file`, qui
  arrondit aussi à deux décimales (`max_decimals=2`, ras-commander 0.124.0) : corrigé le même
  jour, il écrit par `_table_debits` et `_ecrire_texte` (encodage, accents et fins de ligne
  gardés) puis `_controler_relecture`. Aucun autre écrivain de débits dans le dépôt ni dans le
  paquet livré. Tests : `src/test_recadencage_ecart.py` (trois cas ; l'ancienne et la
  nouvelle écriture s'accordent à 0,005 près).
- **CAL-01, objectif dégradé : chercher parmi tous les essais.** Décision de Cédric du
  16/12/2026, mot pour mot : « Chercher parmi tous les essais ». Le meilleur essai
  (`rang_essai`, norme des trois écarts) pouvait rater le cran, qui relâche volume et forme
  mais pas la pointe, alors qu'un autre essai le tenait : arrêt rouge à tort. Désormais
  `_degrader_objectif` cherche, parmi `etat.essais_diagnostiques` (chaque essai : hydrogramme,
  diagnostic, séries), le plus proche au sens de `rang_essai` qui tient le cran, le remet en
  place (`_remettre_essai`, partagé avec `_restituer_meilleur`), le recalcule s'il n'est pas le
  dernier, et le calage continue en orange. `rang_essai` ne change pas ; un seul cran,
  jugé après le nombre d'essais demandé ; case « Accepter un objectif dégradé » respectée (cran
  nul : rien n'est cherché). Règle inscrite au `STATUT.txt` § 2.4. Tests :
  `src/test_objectif_degrade.py` (cinq ajoutés). Filet de `caler()` : aucun écart. Le même
  jour, la ligne de l'étape Paramètres et l'aide sont mises d'accord : « Après N essais sans
  tenir l'objectif, il est relâché : […]. L'essai le plus proche qui le tient est retenu […].
  Aucun essai ne le tient : arrêt en rouge. » (contrôle ajouté à `src/test_plugin_qgis.py`).
- **CAL-A1, le Suivi ne lance plus `tasklist`.** `noyau.processus_vivant` (appelé toutes les
  deux secondes sur le fil graphique) répond par l'API Windows (`OpenProcess` en
  `PROCESS_QUERY_LIMITED_INFORMATION`, puis `GetExitCodeProcess`) : 572 ms → 0,1 ms par appel
  mesurées sur ce poste. Accès refusé = processus vivant, comme `tasklist` ; `tasklist` reste
  le repli quand l'API ne répond pas (hors de Windows : `None`, comme avant). Pas
  `os.kill(pid, 0)`, qui tue le processus sous Windows. Tests : `src/test_lancement_noyau.py`
  (comparaison à l'ancien code sur un PID vivant, mort, repris par un autre processus, refusé).
- **CAL-A2, pas de changement.** Le recalcul de `_degrader_objectif` ne part que si l'essai
  retenu n'est pas le dernier calculé. Or les trois arrêts qui y mènent (essais qui
  s'éloignent, essais épuisés, correction sans effet) suivent tous un calcul accepté et
  compté : les résultats en place sont alors toujours ceux du dernier essai, jamais ceux de
  l'essai retenu. Les éviter demanderait de garder une copie du `.pNN.hdf` de chaque essai
  (CAL-01 peut reprendre n'importe lequel), à éprouver sur un calcul HEC-RAS réel.
- **CAL-A3, pas de changement.** Réunir les quatre appels du pont en une commande touche le
  pont, la fenêtre et leurs réponses d'erreur, pour environ 2,5 s par clic : pas une petite
  correction.
- **`elaguer_projet.derives_orphelins` : un listage du dossier** (transposition C, point 18).
  14 listages et 85 `exists` → 2 listages et aucun `exists` sur le dossier d'essai, même
  réponse que l'ancien code (`os.path.normcase` : sous Windows, « .P01 » est le plan
  « .p01 », comme pour `exists`). Test : `src/test_defauts_mineurs.py`.
- **CAL-05, le journal de lancement est refermé dans QGIS.** `lancer_calage` ouvrait
  `calage_<horodatage>.log` sans le refermer : Windows refusait de déplacer ou de supprimer ce
  fichier et le dossier du classeur tant que QGIS tournait. `with` autour de `Popen` ; le
  calage garde sa propre copie. Aucun autre `open` sans `with` dans le dépôt. Tests :
  `src/test_lancement_noyau.py` (lancement réussi, lancement qui échoue).
- **JSON des paramètres écrit d'un bloc.** `parametres.ecrire` réécrivait `<classeur>.json` sur
  place : un échec en cours d'écriture le laissait tronqué. Il écrit `<classeur>.json.tmp`
  puis `os.replace`, comme `suivi.py` ; le provisoire est effacé en cas d'échec. Tests :
  `src/test_classeur_perdu.py` (échec à mi-écriture, réécriture d'une clé).
- **CAL-06, `unload` détruit la fenêtre.** Reproduit sous QGIS hors écran : après `unload`,
  retirer une couche du projet appelait encore `_maj_resume` de l'ancienne fenêtre, cachée
  mais vivante. `unload` appelle maintenant `deleteLater()` après `close()`. Test :
  `src/test_installation_qgis.py::test_dechargement_detruit_la_fenetre` (rouge avant) ; le
  test du déchargement pendant une installation ne détruit plus lui-même une fenêtre déjà
  détruite.
- **CAL-07, plus de nom de modèle d'affaire dans le code livré.** Trois commentaires
  (`calage_apports/materiel.py`, `calage_apports/noyau.py`, `src/pilote_hecras.py`) disent
  « un modèle réel », avec date, cellules, cœurs et version d'origine. La liste locale
  `.affaires` (non suivie) reçoit les deux formes de la sonde `noms_affaires.py` et la forme
  longue relevée dans le dépôt de Contrôle HEC-RAS (`674cb97`) ; la forme de trois lettres
  n'y entre pas : la recherche porte sur le texte, et elle est contenue dans des mots
  ordinaires. Ainsi complétée, la liste trouve 3 occurrences dans l'archive 0.9.40 commitée
  (0 avant) ; l'archive n'est pas refaite. Contrôles de `faire_zip.py` joués sur `main` dans
  un dossier jetable, sans toucher à l'archive du dépôt.

## 21 novembre 2026 (correctifs, sans montée de version) : bilan de masse non lu, PK d'une section qui coupe l'axe plusieurs fois

Décisions de Cédric du 21/11/2026, appliquées en son absence (week-end, branche
`claude/eager-davinci-vu7lcq`, poussée, non fusionnée) :
- **D3, « Accepter, mais le dire »** : quand la lecture du bilan de masse échoue (exception),
  l'essai reste accepté comme avant ; `ResultatCalcul.bilan_non_lu` porte la cause, le journal
  et le suivi (clé `non_lu` de `bilan_masse`, ligne rouge de la page de suivi) disent « bilan de
  masse non lu : essai non contrôlé » avec elle. Rien ne change pour un NaN sans erreur ni pour
  un bilan lu. Test : `src/test_bilan_non_lu.py`. Non vérifié : la page de suivi à l'écran.
- **C2 avec D4, « PK du croisement central, avec alerte »** : une section qui coupe l'axe
  plusieurs fois prend le PK du croisement le plus proche de son milieu (`geometrie.calculer_pk`,
  colonnes `nb_croisements` et `pk_croisements`) ; le contrôle des données dit « la section X
  coupe l'axe N fois » avec les PK possibles (`controle_donnees._signaler_croisements`,
  AVERTISSEMENT : le calage n'est pas bloqué). Test : `src/test_pk_croisements.py`. Non vérifié :
  `controler_geometrie` de bout en bout (geopandas absent), le sens `aval_amont` sur un modèle réel.
- Hypothèses de mise en œuvre, **validées par Cédric le 21/11/2026, une par une** : l'alerte des
  croisements est un AVERTISSEMENT (la
  décision dit que le calage n'est pas bloqué) ; quand la lecture du bilan échoue, l'état « non lu »
  remplace le bilan précédent du suivi, et une lecture réussie le rétablit ; `calculer_pk` gagne
  deux colonnes (`nb_croisements`, `pk_croisements`), qui peuvent apparaître dans la couche
  d'affichage des PK ; deux croisements à égale distance du milieu (à moins d'un millimètre du
  plus proche) : le plus petit PK, pour que le PK ne dépende pas du sens de dessin de la section
  (relecture du 21/11 ; une tolérance, pas un arrondi).

## 18 novembre 2026 (version) : 0.9.40, l'objectif dégradé dit à l'écran et refusable

Deux retours de lsso dans `M:\ISL-SO\13-PIO\3 - Outils\Retour`, tous deux sur la 0.9.32 :
- 12/11, « modification du % de précision recherché sur le coefficient de forme après 2 ou
  3 essais » : refusé par Cédric le 18/11, le cran reste jugé après le nombre d'essais
  demandé (arrêt anticipé compris). Inscrit dans `STATUT.txt` § 2.4 (`ab5287d`).
- 16/11, préfixe identique « non autorisé » : la 0.9.32 l'autorisait déjà, mais l'alerte
  rouge se lisait comme un refus ; corrigé par la 0.9.39. Les postes de lsso (ISL0186,
  ISLCALCW06) sont encore en 0.9.32.

Demande de Cédric du 18/11 : dire à l'étape Paramètres que l'objectif sera dégradé, de
combien, et pouvoir le refuser. Fait : case « Accepter un objectif dégradé » (cochée par
défaut) sous « Maximum d'essais par apport », ligne qui suit le nombre d'essais et les deux
écarts, clé `Degrader_objectif` écrite au lancement, lue par `pont_hecras._configuration`
et `reconstruire_livrables`. Essais : `test_lancement_noyau`, deux cas de `test_pont_caler`
(références refigées par ajout seulement), `reference_noyau_classeur` (clé ajoutée),
quatre contrôles de `test_plugin_qgis`. Non vérifié : la fenêtre à l'écran, un calage réel.

## 16 novembre 2026 (version) : 0.9.39, objectif dégradé, plan de référence remplacé dès que tout est calé

Deux demandes de Cédric du 16/11. Décisions prises le même jour, une question à la fois :
1. **Objectif dégradé.** Quand la recherche d'un apport s'arrête sur l'objectif, son essai
   retenu est rejugé avec le volume à tolérance + 5 points et la forme à 97 − 5 = 92 %, pointe
   inchangée. Tenu : apport retenu, orange, le calage continue. Sinon : arrêt en rouge (un seul
   cran, « Arrêt, en rouge »).
2. **Plan de référence qui garde son nom.** Constat de Cédric : « plan non remplacé ». Le code
   ne le remplaçait que sur un calage conforme. Décision : remplacé dès que tous les apports
   sont retenus, verts ou orange ; un arrêt sur un apport le laisse intact.

**Ce qui a motivé le cran** : `[SUH]Q100`, douze apports, arrêté sur le douzième après
43 heures (09-12/11), sans plan final. **Ce qui a motivé le remplacement** : les journaux ne
montrent aucun essai sous le nom du plan de référence ; l'ingénieur calait sous un préfixe
provisoire (« [ARD]Q100V2 »), puis renommait à la main (p26 « [ARD]Q100 », le 16/11 à 09 h 39).
La page d'aide disait encore « le lancement est refusé », et la mention sous le préfixe était
une alerte rouge.

**Dans les sources** : `src/calage.py` (`degradation_objectif`, `concordance_degradee`,
`_degrader_objectif` avec un recalcul si l'essai retenu n'est pas le dernier calculé, trois
verdicts à la vérification finale, `_conclure` pour tout calage mené au bout), `src/suivi.py`
(clé `degrade`, le statut reste « validé »), `src/pont_hecras.py` (`objectif_degrade`,
`apports_degrades`, messages), fenêtre (`STATUT_DEGRADE`, `ISL_ORANGE`, bannière orange, motif
en infobulle, mention du préfixe, question du lancement, aide, infobulle du volume).

**Essais.** `src/test_objectif_degrade.py` (23) et `src/test_suivi_degrade.py` (6, QGIS hors
écran), ajoutés à la CI. Suite hors QGIS et tests QGIS un fichier à la fois, sous Windows :
voir le commit. Banc QGIS : 487 contrôles, aucun échec. Références : `reference_journal_caler`
et `reference_pont_caler` refigées sous Windows et relues par nom de champ contre une base
refigée sur le code d'origine du même poste (un scénario sur 57, sept cas sur 98, tous du plan
source) ; `reference_peinture_suivi` non refaite, 165 lignes reportées par script. Le filet de
la peinture du Suivi passe aussi sous Windows (58 échecs avant, séparateur de chemin).

**Limites.** Aucun calage HEC-RAS réel n'a encore joué le cran ni le remplacement. L'élagage
et le ménage restent réservés au calage conforme. Les livrables disent « NON VALIDÉ » pour une
section orange. La relecture des références par nom de champ est un script jetable, pas
`tools/comparer_references.py`, qui compte un champ ajouté comme autant de nombres changés.

**Pour reprendre.** Faire tourner un calage réel sous le nom du plan de référence. Décider si
un apport orange doit se lire autrement que « NON VALIDÉ » dans les livrables.

## 16 novembre 2026 (suite) : deux points à traiter, inscrits au `STATUT.txt` § 6

Demandés par Cédric, après relecture de `main` (0.9.38) et des PR ouvertes (PR 30 seule :
bilan de masse refait quand un débit aberrant apparaît à une condition limite, non fusionnée).

1. **Les filets sous Windows : résolu le même jour, sans refiger.** 212 échecs mesurés (cinq
   filets). Les filets ramènent le séparateur à `/` avant de masquer le dossier temporaire,
   comme `src/test_composition_fenetre.py`. Le cas « fichier verrouillé » lançait son verrou
   en `python -I`, qui ne voyait pas le h5py de l'utilisateur : lancé en `-P`, il refuse de
   continuer sans verrou. Après : 1002 réussis, 0 échec sous Windows. Aucune référence
   changée.
2. **Défaut de HEC-RAS 7.0.2 ou du contrôleur COM ?** Deux cas du 13/11, tous deux en 7.0.2
   par le contrôleur : reference lines vidées (SUHI_ARAN, contourné par la 0.9.38) et débit
   aberrant en fin de calcul (Ard_aval ARD07, PR 30). **Essai du même jour sur le premier
   cas**, copies de CETTE_TEST1 (`2.2-Cas_test`) : date du terrain changée, tables 2D
   refaites, et les reference lines gardent leurs points en 7.0.2 par le contrôleur, en
   7.0.2 par `Ras.exe -c` et en 7.0.1. Le 27/10, le défaut était déjà apparu avant le
   contrôleur, en 7.0.1. Ni l'un ni l'autre n'en est donc la cause suffisante ; la 0.9.38
   le répare quelle qu'en soit la cause. Le second cas n'est pas essayé :
   `2.2-Cas_test\ARD_Aval` est vide.

## 16 novembre 2026 (version) : 0.9.38, reference lines vidées du .hdf en cours de calage (poussée directement sur `main`)

Demandée par Cédric (« tu peux push », directement sur `main`). Cas réel du 13/11/2026 :
SUHI_ARAN sous HEC-RAS 7.0.2, terrain réécrit pendant le calage, tables 2D refaites à l'étape
SUH05, `.g01.hdf` réécrit sans aucun point de reference line, étape SUH06 arrêtée sur « not a
valid polyline ». Le `.g01` texte était intact.

**Ce que change la 0.9.38.** Avant et après chaque calcul (et au lancement), un `.gXX.hdf` qui
nomme des reference lines sans point, que le texte porte, est réparé en remettant la date du
`.gXX` à maintenant : HEC-RAS refait le prétraitement depuis le texte. Le contenu n'est jamais
touché, et une ligne absente du texte n'est pas « réparée ». Un terrain réécrit pendant le
calage est signalé au journal. Les « not a valid polyline » sont regroupées en une ligne qui
les nomme toutes. Aucun résultat numérique ne change.

**Essai.** Sous Windows, sur le modèle réel (copie installée de la 0.9.32 corrigée) : calage
repris à SUH06, `.hdf` régénéré avec ses 66 points, SUH06 calé à l'essai 1. Suite pytest sous
Windows hors tests QGIS : mêmes 213 échecs avant et après (références figées avec des chemins
`<TMP>/`), 5 nouveaux tests passent. **Archive construite sur un poste sans `.affaires`.**

**Pour reprendre.** Refiger les références sous Windows (séparateur de chemin). Trancher si le
défaut vient de HEC-RAS 7.0.2 ou du contrôleur COM.

## 11 novembre 2026 (version) : 0.9.37, pour que l'essai porte sur le code actuel (branche `claude/version-0.9.37`)

Demandée par Cédric (« Oui ») : la 0.9.36 ne contenait ni les cinq derniers points (PR 22) ni
la frontière fenêtre / noyau (PR 23 à 25).

**Version 0.9.37, non publiée.** `metadata.txt`, `LISEZMOI.md` et `README.md` la portent, et
`calage_apports_0.9.37.zip` est à la racine ; elle remplace la 0.9.36. **L'archive est
construite sur un poste sans `.affaires`** : avant de publier dans le dépôt PIO, rejouer
`python src/faire_zip.py` sur le poste qui le porte.

**Essai de l'archive.** Dépaquetée à part, chargée sous QGIS 3.44 hors écran : la fenêtre se
construit, une fenêtre vide rend le refus de `noyau.py`, et la chaîne **embarquée** compose
pour de vrai un paquet depuis des couches fabriquées (appariement, classeur écrit, contrôle),
écrit puis relit les réglages de lancement. `faire_zip.py` a d'abord refusé l'archive : un
« % » dans l'entrée du journal des versions rendait `metadata.txt` illisible par QGIS —
corrigé, le garde-fou a fait son travail.

**Ce qu'elle change pour l'utilisateur** : cinq corrections de messages et de refus (alerte de
couverture, trou au début d'une cible, Excel illisible au lancement, instant de plan mal
formé, import d'un Excel aux formules jamais calculées). Aucun résultat numérique ne change.
Le reste est une réorganisation sans changement de comportement.

**Pour reprendre.** C'est cette version qu'il faut essayer sous Windows, dans le QGIS du
poste, sur un calcul HEC-RAS réel : rien de tout cela n'a encore été fait. Puis refiger les
références des filets sur ce poste, et relire le refigeage avec
`python tools/comparer_references.py`.

## 11 novembre 2026 (conception, décision 4) : les références ne sont pas allégées ; l'outil qui relit un refigeage entre au dépôt (branche `claude/relire-references`)

Dernière des quatre décisions de conception.

**Mesuré avant de décider.**

| | Poids |
|---|---:|
| Les douze références (`src/reference_*.json`), en texte | 4,5 Mo |
| Les mêmes, compressées — ce que git garde | 0,34 Mo |
| Le dépôt entier | 5,25 Mo |

**Elles ne sont pas allégées.** Les réduire (des empreintes à la place des contenus, des
fichiers compressés) ferait gagner peu et perdre l'essentiel : un filet qui dit *ce qui* a
changé. Ce qui coûte dans une référence n'est pas son poids, c'est de **relire son diff**
après un refigeage — et l'outil qui le relisait, toute cette journée, vivait hors du dépôt.

**`tools/comparer_references.py` entre au dépôt.** Pour chaque référence : les cas qui
diffèrent de `HEAD` (ou de `--base main`), ce qui y a été retiré, ajouté ou modifié, trois
exemples par cas, et **si des nombres ont changé** — nombres, flottants figés en texte,
empreintes de tableaux. `--strict` sort en code 1 sur un nombre modifié. **À lancer avant de
committer une référence refigée.** L'outil est lui-même éprouvé
(`src/test_comparer_references.py`, 11 tests ; une faute injectée, attrapée) et essayé sur les
refigeages réels de la journée.

**Plus aucune décision de conception n'est en attente.** Bilan des quatre :

| Décision | Issue |
|---|---|
| Objet d'état partagé du dialogue | pas d'objet ; une frontière fenêtre / noyau, en place pour la composition et le lancement (PR 23, 24, 25) |
| Convertir les bancs en pytest | exposés à pytest, pas réécrits ; le banc du pilote entre dans la CI (PR 26) |
| Sort de `masque_fenetre` | retirée, elle n'avait plus d'appelant (PR 27) |
| Alléger les références | non ; l'outil de relecture entre au dépôt |

**Toujours non essayé** : Windows, un QGIS de bureau, un calcul HEC-RAS réel. **Pas de montée
de version** depuis la 0.9.36 ; son archive ne contient ni les derniers correctifs (PR 22) ni
ce remaniement.

## 11 novembre 2026 (conception, décision 3) : `masque_fenetre` est retirée (branche `claude/masque-fenetre`)

Troisième des quatre décisions de conception. `calage.masque_fenetre` (cinq lignes) était
restée dans le module quand le banc en est sorti : **plus aucun appelant dans la chaîne**, seul
un contrôle du banc l'employait, et la chaîne masque sa fenêtre autrement, sur place.

**Retirée, avec son contrôle.** Une fonction que seul un test appelle fait croire qu'un chemin
est couvert alors qu'il n'existe pas — un piège pour qui découvre le code. Le banc de
`calage.py` compte désormais 141 contrôles (142 avant) ; `src/test_bancs.py` l'attend ainsi.
Aucun autre fichier ne la nommait. Banc complet conforme.

## 11 novembre 2026 (conception, décision 2) : les bancs embarqués exposés à `pytest`, pas réécrits (branche `claude/bancs-pytest`)

Deuxième des quatre décisions de conception, prise avec la même vue « long terme, partagé »
(Cédric : « idem pour la suite : fusion PR et décision suivante »).

**La décision.** Les bancs (`src/bancs/banc_*.py`, celui du noyau du plugin, l'autotest du
pont) ne sont **pas réécrits** : 6 700 lignes de scénarios qui se suivent et partagent leur
état, 660 contrôles. Les réécrire coûterait cher, pour un risque réel et aucun contrôle de
plus. Ils sont **exposés à `pytest`** : celui qui arrive sur le dépôt lance `pytest src` et
voit tout.

**`src/test_bancs.py`.** Un test par banc. Il le lance comme la CI le lançait, compte ses
`[OK]` et ses `[ECHEC]`, nomme ceux qui échouent, exige le code de sortie 0 et **au moins**
le nombre de contrôles relevé ce jour — un banc arrêté en chemin fait moins de contrôles, pas
des contrôles faux. Un banc dont les dépendances manquent est sauté, et le dit.

| Banc | Contrôles | Demande |
|---|---:|---|
| criteres, calage, controle_donnees, suivi, livrables, parametres, style_classeur | 87, 142, 6, 55, 16, 12, 13 | rien de plus |
| noyau du plugin | 57 | rien de plus |
| geometrie, pont (autotest) | 33, 27 | h5py, ras-commander |
| pilote_hecras | 209 | h5py, ras-commander |

Essais adverses : trois fautes injectées dans un banc (un contrôle rendu faux, un arrêt en
chemin avec code 0, un code de sortie non nul sans `[ECHEC]`), trois attrapées et nommées.

**La CI ne lance plus les bancs à la main** : elle joue `src/test_bancs.py`. **Le banc du
pilote y entre** (209 contrôles, absents de la CI jusque-là) : ses six contrôles qui tiennent
à Windows sont nommés et tolérés hors de Windows ; avec un ras-commander récent, deux
seulement échouent. Un test vérifie qu'un libellé toléré existe toujours dans le banc.

**Règle pour la suite** : on n'ajoute plus de contrôle à un banc ; les nouveaux tests
s'écrivent en `pytest`.

## 11 novembre 2026 (conception, fin) : le lancement passe dans `noyau.py` — étape B2 (branche `claude/lancement-noyau`)

Dernier pas de la frontière fenêtre / noyau (étapes A et B1 ci-dessous, PR 23 et 24
fusionnées). **Aucun changement de comportement.** `plugin._lancer_calage` : 168 → 75 lignes.

| Dans la fenêtre | Dans `noyau.py` |
|---|---|
| les portes qui ne lisent que l'écran (paquet non composé, « ! » rouge) et les questions à l'utilisateur | — |
| `_reglages_de_lancement` : les widgets en valeurs simples | `ecrire_reglages_de_lancement` : les neuf réglages, leur ordre, « oui » / « non » |
| `_dire_refus_de_lancement` : la forme de la boîte | `preparer_lancement` : état des cibles, écriture, cibles manquantes, HEC-RAS ouvert ; refus par `LancementRefuse` (nature, titre, message) |
| appel à `lancer_calage`, processus et journal retenus | `dire_calage_lance` : le message affiché |

**Le filet d'abord, sur le code inchangé.** `src/test_lancement_fenetre.py` et
`reference_lancement_fenetre.json` (seize cas sous QGIS, un par porte) : chaque appel à
`noyau.py`, chaque boîte, chaque message de la barre, chaque ligne du journal de QGIS, et ce
que la fenêtre retient à la fin. **Il passe sans retouche sur le code déplacé.**

**Deux points d'ordre gardés.** Les réglages sont écrits *avant* le refus sur les cibles : le
classeur porte donc les réglages de l'écran même quand le lancement est refusé. Et les widgets
sont lus au dernier moment, après l'état des cibles : la fenêtre passe sa méthode de lecture,
pas son résultat.

**Sans QGIS** : `src/test_lancement_noyau.py` (14 tests), dont l'écriture réelle des réglages
dans le JSON voisin du classeur. Essais adverses : quatre fautes injectées dans `noyau.py`,
toutes attrapées, sans QGIS comme sous QGIS.

**La première des quatre décisions de conception est close** : la frontière est en place pour
la composition et pour le lancement. Restent les trois autres : convertir les bancs en pytest,
le sort de `masque_fenetre`, alléger les références. **Pas de montée de version** ; l'archive
0.9.36 n'est pas reconstruite.

## 11 novembre 2026 (conception, suite) : la composition passe dans `noyau.py` — étape B1 (branche `claude/composition-noyau`)

Suite de l'étape A (section ci-dessous, PR 23 fusionnée). **Aucun changement de comportement.**

**Ce qui bouge.** `plugin._composer_et_controler_interne` passe de 211 à 117 lignes :

| Dans la fenêtre | Dans `noyau.py` |
|---|---|
| refus d'avant composition (lecture des widgets) | `refus_avant_composition` (étape A) |
| écriture dans la géométrie, couches → tableaux, projection | — (c'est du QGIS) |
| `_saisie_de_composition` : les widgets en valeurs simples | `composer_classeur` : paramètres, appariement, pentes, Excel des objectifs, sous-dossiers, contrôle |
| étiquettes de PK sur la carte, compte rendu | `dire_pentes_pre_remplies` (étape A) |

**Le filet d'abord, sur le code inchangé.** `src/test_composition_fenetre.py` et
`reference_composition_fenetre.json` (neuf cas, sous QGIS) : tout ce que la fenêtre demande à
`noyau.py` pendant la composition, dans l'ordre, avec ses arguments, et ce qu'elle retient à
chaque instant (paquet, appariement, classeur) — y compris quand l'appariement est refusé, ou
quand l'écriture du classeur ou son contrôle lève. Figé puis rejoué deux fois sur l'ancien
code ; **il passe sans retouche sur le code déplacé**.

**Le point délicat : l'état retenu quand une étape échoue.** Avant, la fenêtre affectait
l'appariement puis le classeur au fil de l'eau. `composer_classeur` les lui rend **dès qu'ils
existent** (argument `suivre`) : un appariement refusé reste lisible, un classeur écrit reste
celui de la fenêtre quand son contrôle lève.

**Sans QGIS** (`src/test_refus_composition.py`, 32 tests) : avec des doublures (l'ordre, ce que
chaque étape reçoit, ce que `suivre` reçoit et quand, les sous-dossiers par défaut, ce qui
survit à un échec), puis **pour de vrai** — un paquet composé depuis des couches fabriquées,
apparié, classeur écrit et contrôlé, en une seconde.

Essais adverses : cinq fautes injectées dans `composer_classeur` ; chacune est attrapée par les
tests sans QGIS, et par le filet sous QGIS.

**Reste à faire : l'étape B2**, le lancement (`_lancer_calage`, 168 lignes). **Pas de montée
de version** ; l'archive 0.9.36 n'est pas reconstruite.

## 11 novembre 2026 (conception) : pas d'objet d'état, une frontière fenêtre / noyau — étape A (branche `claude/refus-composition-noyau`)

Première des quatre décisions de conception en attente, tranchée par Cédric avec une vue « long
terme, partagé à beaucoup de monde ». Détail et mesures : `docs/decoupage_dialogue.md`, § 9.

- **Pas d'objet d'état partagé** : 7 états sur 45 seulement sont lus ou écrits par quatre
  méthodes ou plus.
- **Une frontière à la place** : la fenêtre lit ses widgets et affiche, `noyau.py` décide — ce
  qui s'éprouve sans QGIS.

**Étape A, faite.** Les refus de la composition quittent `plugin._composer_et_controler_interne`
pour `noyau.py` : `refus_avant_composition` (projet, plan, préfixe, couches, axe, dossier, dans
cet ordre), `refus_appariement` (section sans injection en amont, injection partagée),
`dire_pentes_pre_remplies`. **Aucun changement de comportement** : les six phrases d'avant
composition figuraient mot pour mot dans la fenêtre (vérifié par script sur l'arbre syntaxique
de l'ancienne version).

| Essai | Où il tourne | Ce qu'il prouve |
|---|---|---|
| `src/test_refus_composition.py` (24) | sans QGIS, job `noyau` | chaque refus, l'ordre, les textes |
| `src/test_composition_fenetre.py` (2) | sous QGIS, 3.34 / 3.44 / 4.2 | la fenêtre passe à `noyau` ce que portent ses widgets et affiche le motif rendu |

Essais adverses : quatre fautes injectées dans `noyau.py`, une dans le raccord de la fenêtre
(le dossier passé à la place du préfixe) — toutes attrapées.

**Non déplacé** : le refus d'une projection géographique, qui interroge
`QgsCoordinateReferenceSystem`.

**Étape B, à faire** : la saisie des widgets en une structure simple ; la composition, puis le
lancement, en fonctions de `noyau.py` testées sans QGIS. Une PR par traitement, sous filet.

**Pas de montée de version** (rien ne change pour l'utilisateur) ; l'archive 0.9.36 n'est pas
reconstruite.

## 11 novembre 2026 (clôture) : les derniers points (PR 22, fusionnée dans `main` le jour même ; pas de montée de version)

Demandé par Cédric (« Oui », pour les traiter tous dans une seule PR ; puis « Traite tout, merge
toutes les PR et ne monte pas de version »). **Pas de montée de version, sur sa décision : les
sources restent en 0.9.36, et l'archive `calage_apports_0.9.36.zip`, construite avant, ne
contient pas ces correctifs.** La prochaine montée de version les livrera.

| Point | Avant | Après |
|---|---|---|
| Alerte de couverture | « 0.0 h ne sont pas simulées (100 % de couverture) » | plus d'alerte sous un demi-pas de la cible ; au-delà, minutes ou secondes, et jamais « 100 % » |
| Trou en tête d'une colonne cible | non signalé | avertissement : la cible ne commence qu'à la ligne N |
| `.xlsx` illisible au lancement | `BadZipFile`, ou la phrase anglaise de pandas | `ok: false`, en clair |
| Instant de plan invalide | refus après la réécriture du fichier de travail | refus avant toute écriture |
| Source d'import aux formules jamais calculées | colonnes prises pour vides | refus par une phrase, rien n'est écrit |

**L'alerte de couverture : une mesure, puis un seuil.** Sur les filets, les alertes « 0.0 h »
venaient d'écarts de **0,2 à 2 secondes** pour une cible au pas de 12 minutes — l'arrondi d'un
recalage, pas un morceau d'événement non simulé. Elle figurait douze fois dans un même
classeur. Le seuil retenu est le **demi-pas de temps de la cible** (`_DEMI_PAS`) : en dessous,
rien ; au-dessus, l'alerte reste. Elle n'a jamais été bloquante : aucun verdict ne change.

Essais d'intention : `src/test_defauts_mineurs.py` et `src/test_exceptions_brutes.py`
(17 rouges avant, verts après). Filets refigés, écarts prouvés par script, **aucun nombre de
résultat ne change** : `journal_caler` (2), `diagnostic` (1 scénario, 3 entrées du lot),
`livrables_chaine` (2), `controle_donnees` (1), `noyau_classeur` (1), `pilote_recadence` (1).

**Deux ajouts, sur « Traite tout ».** `objets_retires` de `commande_caler` compte aussi ce
que l'élagage a retiré, après les reliquats du ménage (six cas du filet du pont refigés, ce
champ seul). Et la clé `QSettings` sous laquelle l'interpréteur et la chaîne sont mémorisés est
enfin vérifiée (`src/test_installation_qgis.py`, deux tests : la page écrit sous les clés que le
plugin relit à l'ouverture ; une clé différente est attrapée).

**Plus aucun défaut connu n'est ouvert.** Reste un trou des essais : les tests d'installation
enchaînés dans un seul processus sous QGIS plantent au hasard (la CI les joue en deux pas).

## 11 novembre 2026 (fin, suite) : zone 2D non nommée et plusieurs zones, une erreur du contrôle (PR 21, fusionnée dans `main` le jour même ; version 0.9.36, non publiée)

Décision de Cédric (« Oui »), ainsi que la fusion dans `main` et la montée de version.

**Version 0.9.36, non publiée.** `metadata.txt`, `LISEZMOI.md` et `README.md` la portent, et
`calage_apports_0.9.36.zip` est à la racine ; elle remplace la 0.9.35 du même jour. **L'archive
est construite sur un poste sans `.affaires`** : avant de publier dans le dépôt PIO, rejouer
`python src/faire_zip.py` sur le poste qui le porte.

`controler_contre_modele` ne donnait qu'un avertissement quand `Nom_zone_2D` est vide et que la
géométrie compte plusieurs zones 2D, en promettant « la première est retenue par défaut » — ce
qui était faux : sans nom, rien ne filtre les conditions limites. C'est maintenant une
**erreur**, qui bloque le lancement et dit de nommer la zone.

Rien ne change pour un modèle à une seule zone, ni quand la zone est nommée. La fenêtre du
plugin remplit toujours ce nom (liste déroulante) : seul un fichier de paramètres écrit à la
main est concerné.

Essais d'intention : six, dans `src/test_exceptions_brutes.py` (quatre rouges avant, verts
après ; deux gardent ce qui ne doit pas changer). Deux cas du filet du contrôle refigés
(`zone_non_renseignee_plusieurs`, `zone_nan_plusieurs`) : le niveau et le message, rien d'autre.

## 11 novembre 2026 (fin) : sans nom de zone 2D, un refus (PR 20, fusionnée dans `main` le jour même ; version 0.9.35, remplacée par la 0.9.36)

Décision de Cédric : « Refus », plutôt qu'un avertissement au journal. Fusion dans `main` et
montée de version à sa demande (« Oui »).

**Version 0.9.35, non publiée.** `metadata.txt`, `LISEZMOI.md` et `README.md` la portent, et
`calage_apports_0.9.35.zip` est à la racine ; elle remplace la 0.9.34 du même jour. **L'archive
est construite sur un poste sans `.affaires`** : avant de publier dans le dépôt PIO, rejouer
`python src/faire_zip.py` sur le poste qui le porte.

`imposer_intervalle_apport` et `retarder_hydrogrammes` refusent désormais, **avant toute
écriture**, une condition limite présente dans plusieurs zones 2D quand aucun nom de zone n'est
donné. Jusque-là, le bloc de la première zone rencontrée était réécrit sans un mot — un pari
sur l'ordre du fichier, perdu si cette zone est orpheline.

**Ce que l'examen a montré, et qui corrige la façon dont le défaut était décrit** : le calage
refusait déjà ce cas. `PiloteHecRas.preparer()` s'arrête sur les noms en double avant de
re-cadencer. Le trou n'était ouvert que pour ces deux fonctions appelées seules. Un nom présent
dans une seule zone passe comme avant, même si le fichier compte plusieurs zones.

Essais d'intention : cinq, dans `src/test_defauts_mineurs.py` (deux rouges avant, verts après ;
trois gardent ce qui ne doit pas changer). **Un cas du filet du re-cadencage est refigé**, celui
qui figeait le défaut (`zone_non_nommee_meme_nom_deux_zones`) : le bloc de la zone orpheline
était converti et celui de la vraie zone laissé à son pas ; désormais le fichier n'est pas
modifié, le journal dit pourquoi, et le calage s'arrête avant tout calcul. Écart prouvé par
script : ce cas seul.

**À trancher** : `controle_donnees` ne donne qu'un avertissement quand `Nom_zone_2D` est vide
et que la géométrie compte plusieurs zones (« la première est retenue par défaut »).

## 11 novembre 2026 (suite) : les défauts mineurs (PR 18, fusionnée dans `main` le jour même ; version 0.9.34, remplacée par la 0.9.35)

Demandé par Cédric le 11/11 : « Traite les défauts mineurs » — la liste « restent ouverts » de la
section ci-dessous. **Fusionné dans `main` le 11/11/2026** (« Oui », puis « Fusionne tout et
met à jour l'ensemble des txt et md »), CI verte sur les cinq jobs.

**Version 0.9.34, non publiée.** `metadata.txt`, `LISEZMOI.md` et `README.md` la portent, et
`calage_apports_0.9.34.zip` est à la racine ; elle remplace la 0.9.33 du matin, qui n'a pas
été publiée. **Comme elle, l'archive est construite sur un poste sans `.affaires`** : avant
de publier dans le dépôt PIO, rejouer `python src/faire_zip.py` sur le poste qui le porte.

| Où | Avant | Après |
|---|---|---|
| `criteres.diagnostiquer` | l'alerte du décalage hors fenêtre figurait deux fois | une fois |
| | des valeurs manquantes donnaient « série constante » | « valeurs manquantes dans la cible / le calcul » |
| | un axe des temps décroissant passait pour des fenêtres disjointes | l'axe fautif est nommé |
| | série vide, longueurs différentes, pas nul : `IndexError` ou erreur de numpy | `ValueError` en clair |
| `calage.caler` | listes de longueurs différentes tronquées en silence | refus avant tout calcul |
| `controle_donnees` | un trou au milieu d'une cible n'était pas vu ; un vide de fin était dit « intercalé » | trou cité avec ses lignes ; vide de fin dit tel |
| | `Ordre` non numérique : `TypeError` | anomalie en clair |
| `parametres.lire` | JSON illisible : trois exceptions selon l'appelant | `ParametresIllisibles`, une phrase, rendue partout |
| `pont` | feuille ou colonne absente : `StopIteration`, message de pandas | `ok: false` en clair |
| | `objets_retires` toujours `[]` | les reliquats retirés |
| | HDF sans colonne de nom : chaque ligne en double | le texte donne les noms, sans doublon |
| | pente saisie à 0, hors plage ou en lettres : écartée sans un mot | dite au journal (la pente appliquée ne change pas) |
| `pilote_hecras` | nom de reference line en cp1252 lu avec « ? » | UTF-8 strict, cp1252, latin-1 |
| Note de synthèse | « ras-commander v0.99.1 » en dur | la version installée ; inconnue, pas de numéro |
| `noyau.importer_hydrogrammes` | fichier non Excel : `BadZipFile` et un conseil faux | refus par une phrase |

**Méthode.** Un essai d'intention par défaut, rouge avant et vert après :
`src/test_defauts_mineurs.py` (26) et `src/test_exceptions_brutes.py` (+25). Les sept points de
`controle_donnees`, `parametres` et du pont ont été écrits par un agent Sonnet, puis arbitrés :
périmètre, tests rejoués sur la base (25 rouges) et sur la tête, cinq fautes injectées (cinq
attrapées), une retouche de libellé (« en-tête de la ligne 1 »). Le reste est de l'arbitre.

**Filets refigés, et seulement les cas qui figeaient un défaut** — écarts prouvés par script,
**aucun nombre ne change** : `diagnostic` (12 scénarios ; 63 entrées du lot, alertes seules),
`journal_caler` (5 scénarios), `livrables_chaine` (22 notes : la version seule ; 2 cas : le
doublon), `noyau_classeur` (1), `controle_donnees` (4), `pont_caler` (`objets_retires` seul),
`pont_lecture` (2). Le filet des livrables fixe désormais la version citée (`0.0.filet`), pour
ne pas dépendre du poste.

**Banc complet conforme** : 894 tests hors QGIS, 472 `[OK]` du plugin sous QGIS 3.44, installation,
peinture et alertes du Suivi.

**Non vérifié** : le rendu des nouveaux messages dans la fenêtre ; un vrai HDF dont une reference
line porte un accent ; un vrai HDF sans colonne de nom (démontré sur doublures seulement).

**Restent ouverts** (voir `STATUT.txt`) : le re-cadencage sans nom de zone 2D et son instant de
plan invalide (décision attendue) ; l'alerte de couverture qui s'écrit « 0.0 h … 100 % » ; un
trou en tête de colonne cible ; un `.xlsx` corrompu dans `_cibles_depuis_classeur` ; une source
d'import jamais recalculée par Excel.

## 11 novembre 2026 : cinq correctifs, et le re-cadencage rendu bavard (PR 9 à 15, fusionnées dans `main` le jour même ; version 0.9.33, non publiée)

Demandés par Cédric le 11/11, après la liste des défauts relevés pendant le remaniement.
**Tout est fusionné dans `main`** (11/11/2026, à la demande de Cédric : « Fusionne tout et
push dans le main »), avec le remaniement de la veille (PR 8).

**Version 0.9.33, non publiée.** `metadata.txt`, `LISEZMOI.md` et `README.md` la portent, et
`calage_apports_0.9.33.zip` est à la racine. **L'archive a été construite sur un poste sans
`.affaires`** : `faire_zip.py` n'y a donc pas contrôlé les noms d'affaires (les chemins du
poste, si). **Avant de publier dans le dépôt PIO, rejouer `python src/faire_zip.py` sur le
poste qui porte `.affaires`.** Essai de l'archive : dépaquetée, chargée sous QGIS 3.44 hors
écran, dialogue construit, chaîne embarquée employée (composition puis contrôle d'un
classeur).

Chaque correctif a été écrit sur sa branche, partie de `claude/optimisation-code`, avec
un test qui dit ce que le code **doit** faire (rouge avant, vert après) ; dans les filets, seuls
les cas qui figeaient le défaut ont été refigés. `claude/correctifs-ensemble` les réunit, et
le banc complet y est conforme.

| PR | Défaut | Correctif | Test | Cas refigés |
|---|---|---|---|---|
| 9 | L'import d'un hydrogramme plus court gardait la queue de l'ancien ; un trou de la source gardait l'ancienne valeur | cellule écrite par `.value =` (openpyxl ignore `value=None` passé à `cell()`) | `test_import_hydrogrammes.py` (4) | 1 sur 64 |
| 10 | Un nom de section en cp1252 rendait tout le HDF illisible ; une unité de temps autre que le jour était lue comme des heures | UTF-8 strict, puis cp1252, puis latin-1 ; unité convertie ou refusée | `test_lecture_hdf.py` (15) | 2 sur 116 |
| 11 | Le désaccord de dossier du Suivi n'était jamais dit ; un état illisible remettait la page à zéro | constante `ORIGINE_SUIVI_EXCEL` ; `noyau.avancement_illisible`, affichage précédent conservé et dit | `test_alertes_suivi.py` (9, QGIS) | 2 scénarios sur 90 |
| 12 | Sept saisies fautives levaient une exception brute | anomalies du contrôle, ou réponse `ok: false` de `caler` | `test_exceptions_brutes.py` (9) | 8 sur 241 |
| 13 | Un échec d'écriture laissait le dossier sans classeur ; deux compositions plus tard la saisie était perdue | le classeur mis de côté est remis en place | `test_classeur_perdu.py` (5) | 1 sur 64 |

La PR 12 a été écrite par un agent Sonnet, puis arbitrée (5 fautes injectées, 5 attrapées) et
retouchée (le jumeau `Nom_Apport` du défaut `Nom_Section`). Les autres sont de l'arbitre.

**Le re-cadencage : diagnostiqué, puis rendu bavard (PR 15).** L'annonce « 1 à 2 % d'écart de volume »
était fausse : elle venait de séries d'essai de quelques valeurs. Mesuré en appelant la vraie
fonction sur des crues réalistes, contre la série d'origine lue comme HEC-RAS la lit :
- le **volume** est conservé à mieux que 0,03 % ;
- la **pointe** des conditions limites **non calées** est rabotée quand le pas de travail ne
  divise pas le pas d'origine. Écart maximal, en % de la pointe, pour 15 → 6 min : 0,03
  (montée en 12 h), 0,3 (3 h), 2,1 (1 h 15), 3,2 (45 min) ; nul pour 30 → 6 min ;
- vers un pas plus grossier (cible à 30 min, condition à 6 min) : jusqu'à 12 % sur la pointe
  d'une crue éclair.

Les apports calés ne sont pas concernés : ils sont réécrits en entier à chaque essai.

Décision de Cédric : **afficher l'écart, sans changer le calcul.** Quand le pas de travail ne
divise pas le pas d'origine d'une condition non calée, le journal dit de combien sa pointe
est rabotée et l'écart maximal à la série d'origine ; au-delà de 1 % de la pointe
(`SEUIL_ECART_RECADENCAGE`, mon choix, à relire), la ligne porte « AVERTISSEMENT », que
l'étape Suivi montre sous sa bannière **au début du calage seulement** : elle ne lit que la
fin du journal, et la ligne en sort quand il grossit (elle reste dans le journal). Les
fichiers unsteady réécrits sont identiques à
l'octet près. `test_recadencage_ecart.py` (9 tests) ; filet `test_pilote_recadence` refigé
(une clé ajoutée aux comptes rendus, cinq lignes de journal dans quatre cas).

**CI.** Un seul déclenchement par poussée depuis le 11/11 (`push` sur `main`, `pull_request`
pour les branches) : une branche qui avait une PR jouait le workflow deux fois. Les jobs
n'ont pas démarré du 10/11 au soir au 11/11 au matin (quota ou facturation Actions du compte).

**Un filet dépendait du processeur.** À la reprise de la CI, `test_livrables_chaine.py`
passait sur un runner et rendait trois cas rouges sur un autre, à code identique. Cause
établie et rejouée (`NPY_DISABLE_CPU_FEATURES="X86_V4 AVX512_ICL AVX512_SPR"`) : numpy choisit
ses noyaux de calcul selon le processeur ; avec ou sans AVX-512, une somme diffère d'un
dernier bit. La tolérance de 1e-9 absorbait l'écart sur les nombres, pas ses deux effets
discrets : le type d'une cellule relue par openpyxl (« 3 » en entier, « 2.9999999999999996 »
en flottant) et le nombre de sommets d'une zone colorée sous un seuil. Corrigé dans le repli
hors socle du filet ; et les trois filets numériques (`caler`, `diagnostiquer`, livrables)
comptent désormais les jeux d'instructions de numpy dans leur socle — à versions égales, un
autre processeur passait pour le socle et échouait à tort. Ce n'est pas un défaut du code
livré : c'est le résultat lui-même qui varie d'un dernier bit d'une machine à l'autre.

**Vérifié par la CI** avant la fusion : les huit PR vertes, jobs `noyau`, `chaine-hdf`, QGIS
3.44 et QGIS 4.2 (Qt 6).

**Non vérifié.** Rien dans le QGIS du poste, rien sous Windows, aucun HEC-RAS réel. Les HDF de la PR 10 sont fabriqués : que HEC-RAS écrive ses noms en cp1252
reste une hypothèse, à vérifier sur un vrai `.pNN.hdf` portant une section accentuée. Les
échecs d'écriture de la PR 13 sont simulés. Les messages des PR 11 et 12 n'ont pas été relus
à l'écran.

**QGIS 3.34, le minimum déclaré, est de nouveau essayé.** Le banc `test_plugin_qgis.py`
s'arrêtait dès sa première couche sous la 3.34 : il écrivait
`QgsField(..., QMetaType.Type.QString)`, accepté depuis la 3.38 seulement. Il emploie
maintenant le type que le plugin choisit (`plugin.TYPE_CHAMP_TEXTE`). Le plugin, lui, était
déjà compatible. Joué sous QGIS 3.34.15 hors écran (paquets dépaquetés à côté de la 3.44) :
banc 472 `[OK]`, tests d'installation, peinture et alertes du Suivi. La CI joue désormais la
3.34 en plus de la 3.44 et de la 4.2 (un job de plus par exécution).

**Pour reprendre.** Rejouer `python src/faire_zip.py` sur le poste qui porte `.affaires` ;
essayer la version courante (0.9.36, en tête de ce fichier) dans le QGIS du poste, sous Windows,
sur un calcul réel, avant de la publier ; refiger les références des filets sur ce poste. Restent ouverts : `STATUT.txt`,
section 6.

## 10 novembre 2026 (soir) : remaniement du code sans changement de comportement (PR 8, fusionnée dans `main` le 11/11/2026 ; livré par la 0.9.33)

**Fusionné dans `main` le 11/11/2026**, à la demande de Cédric, avec les correctifs du
lendemain (section ci-dessus) ; livré par la version 0.9.33, non publiée.
La branche partait de `main` `58fefa1` (0.9.32).

**Méthode.** Session autonome : des sous-agents (Haiku pour l'inventaire, Sonnet pour le
mécanique, Opus pour les remaniements, Fable pour `caler()` et `diagnostiquer()`), chacun
dans son worktree et sur ses fichiers ; un arbitre qui vérifie chaque rendu avant de le
fusionner (`--no-ff`, un chantier par fusion). Deux temps partout : un **filet** qui fige le
comportement, commité sur le code inchangé, puis un **découpage par déplacement pur**. Preuves
de l'arbitre à chaque chantier : le filet passe sur le code d'origine et sur le code découpé,
fautes injectées de son cru, comparaison différentielle ancien/nouveau pour les cœurs
numériques (`caler()` : 1 606 exécutions sur 400 scénarios tirés au hasard, 0 écart ;
`diagnostiquer()` : 4 000 entrées, 0 écart), CI lue après chaque poussée.

**Mesures, `main` → branche.**

| | `main` | Branche |
|---|---|---|
| Fonctions de rang D / E / F (hors bancs et tests) | 15 / 6 / 5 | 6 / 0 / 1 |
| Plus longue fonction | `caler` 689 lignes | `DialogueParametrage.__init__` 262 |
| `plugin.py` | 7 823 lignes | 5 880 |
| `DialogueParametrage` | 5 619 lignes | 4 537 |
| Constats ruff (F, E9) | 21 | 2 |
| pytest hors QGIS | 71 passed | 801 passed |
| Archive du plugin | 561 ko | 478 ko |

**Chantiers intégrés.**
- `controle_donnees.py` : une fonction par règle (45 / 39 / 34 → 7 / 15 / 6).
- `calage.caler()` : 689 → 169 lignes, 80 → 19 ; un état par apport (`_EtatApport`) et huit
  fonctions d'étape. `criteres.diagnostiquer()` : 35 → 7.
- `noyau.py` : `importer_hydrogrammes` 40 → 10, `preparer_classeur` 31 → 7.
- `pont_hecras.py` : `commande_caler` 49 → 18, `lire_serie_hdf` 28 → 5, `commande_modele`
  23 → 16. `pilote_hecras.py` : `_recadencer_apports` 24 → 3, `_messages_hecras` 21 → 3.
- Livrables : `produire_livrables_finaux` 30 → 6, `_onglet_iterations` 29 → 3,
  `figure_profil_en_long` 22 → 6.
- Plugin : `widgets.py`, `socle.py`, `page_suivi.py` (`PageSuivi`), `page_aide.py`
  (`PageAide`) sortent de `plugin.py` ; `_peindre_suivi` 53 → 6, `paintEvent` de la courbe
  35 → 15. Le dialogue garde des relais vers les pages : le banc et les tests d'installation
  y appellent, lisent ou remplacent ces noms.
- Bancs embarqués de dix modules sortis dans `src/bancs/banc_<module>.py` ;
  `python src/<module>.py` les joue toujours. `pont_hecras.py autotest` et
  `elaguer_projet.autotest()` restent en place.
- CI : bancs de la chaîne et tous les filets joués (jobs `noyau`, `chaine-hdf`, `qgis` 3.44
  et 4.2). Verte sur le dernier commit de code.

**Filets ajoutés** (`src/test_*.py`, références `src/reference_*.json`, 4,5 Mo, hors archive) :
`test_controle_donnees` (143 cas), `test_caracterisation_caler` (57 scénarios),
`test_caracterisation_diagnostic` (94 scénarios et un lot de 400), `test_noyau_classeur`
(64), `test_pont_caler` (98), `test_pilote_recadence` (100), `test_pont_lecture` (116),
`test_livrables_chaine` (39), `test_peinture_suivi` (90, sous QGIS).

**Écarté, avec raison.** `elaguer_projet.main` (42, outil de rattrapage) ;
`installer_interpreteur` (24, installation déjà couverte) ; `couche_vers_gdf`,
`controler_shp`, `reconstruire_livrables.main` (gain faible). Le découpage du dialogue en
pages s'arrête après l'Aide (`docs/decoupage_dialogue.md`, § 7) : les étapes Lancer, Modèle
et Paramètres demandent d'abord un objet d'état partagé ; `_composer_et_controler_interne`
(24) et `_confirmer_reprise` (21) en dépendent. **Décision de conception ouverte.**

**Non vérifié.** Aucun calcul HEC-RAS réel ; HDF des filets synthétiques (ils reproduisent ce
que le code lit, pas ce que HEC-RAS écrit) ; rien regardé dans le QGIS du poste ; rien joué
sous Windows. Les filets « au bit près » ne le sont que sur le socle où ils ont été figés
(Linux, numpy 2.5.3) : ailleurs, CI comprise, ils comparent à 1e-9 près et le disent. Les
pixels de la peinture du Suivi ne sont comparés que sur ce même poste. **À refiger sur le
poste Windows.**

**Défauts relevés en chemin** : laissés tels quels par ce remaniement (les corriger change
le comportement). Les principaux ont été corrigés le lendemain — section du 11 novembre,
ci-dessus ; ce qui reste ouvert est dans `STATUT.txt`, section 6.

**Pour reprendre.** Refiger les références sur le poste Windows
(l'en-tête de chaque `test_*.py` dit par quelle option) ; trancher l'objet d'état partagé du
dialogue.

## 10 novembre 2026 : HEC-RAS 7.0.2 calcule tous les plans, la chaîne passe par le contrôleur (0.9.32)

**Cause de l'incident du matin, établie par la sonde** (`tools/sonde_ligne_commande.py`,
copie de Muncie, symbole décimal remis au point par l'utilisateur). En 7.0.1,
`Ras.exe -c "projet" "plan"` calcule le plan nommé et lui seul (59 s). En 7.0.2, la même
commande calcule **tous les plans du projet**, dans l'ordre du `.prj` : plan nommé, plan
rangé dans la liste, plan courant désigné, plan non nommé — quatre formes, même résultat.
Le batch choisit chaque plan par son titre : un clone au titre de sa source fait
recalculer la source. Ni le clonage ni la géométrie n'étaient en cause.

**Correction** (`src/pilote_hecras.py`) : à partir de 7.0.2 (`par_controleur`),
`calculer` lance le plan par le contrôleur COM (`_calculer_par_controleur` :
`RAS702.HECRASController`, `Project_Open`, `Plan_SetCurrent(titre)`,
`Compute_CurrentPlan` bloquant, `QuitRas`). Il vérifie que HEC-RAS a retenu le bon
fichier de plan, et ne réécrit pas le `.prj`. Les versions antérieures gardent
`compute_plan`. Le veilleur de dialogues de ras-commander tourne dans les deux cas.

**Éprouvé sur HEC-RAS réel** (copie de Muncie, `preparer` → `jalonner` → `calculer`) :
7.0.2 par le contrôleur, plan cloné seul calculé en 58 s, bilan de masse 0,006 % ;
7.0.1, 7.0 et 6.4.1 par `compute_plan`, même plan seul en 60, 65 et 58 s. Pas encore éprouvé sur un
calage complet ni sur le modèle Ard_aval (partage réseau, 17 plans).

## 10 novembre 2026 : garde-fous de calcul, plan validé recalé, paramètres hors défaut (0.9.31)

**L'incident.** Modèle `Ard_aval` (affaire 25F193), poste d'une collègue, reprise à ARD11
depuis p13. Journal : `…\3-Apports\ARD-Q100-V2-modif_BC_aval\calage_20261110_091500.log`.
L'ingénieur a choisi de calculer en HEC-RAS 7.0.2 : le matin, g06 est enregistrée dans
l'interface de 7.0.2 (`Program Version=7.02`), et le plugin, qui retient la version la
plus haute du modèle, lance le calage en 7.0.2. C'est le premier calage de ce projet en
7.0.2 ; les précédents avaient tourné en 7.0.1. Lancé pour p14, `Ras.exe` 7.0.2 parcourt les plans
du projet depuis p01 : p02, p05, p06 et p07 sont recalculés par-dessus leurs résultats,
p14 n'est jamais ouvert, et l'arrêt tombe après 4 h 53 sur « p14.hdf est absent ».
La cause a été établie l'après-midi (section ci-dessus ; constat : `0-HECRAS`,
`08_constats_mesures.md`).

**Fait, chaîne de calcul** (`4a5a0c8`, `8d31007`) :
- `PiloteHecRas.calculer` : avant de lancer, le `.prj` doit déclarer le plan, sa
  géométrie et son flux (`_manques_avant_calcul`). Pendant le calcul, un fil relit le
  dossier toutes les 20 s et ferme les HEC-RAS nés depuis le lancement dès qu'un
  `.pMM.tmp.hdf` d'un autre plan est **créé** sans signe de vie du plan demandé
  (`plan_detourne`). Les dates se comparent à l'heure du disque du projet
  (`_heure_du_dossier`), pas à celle du poste.
- Pont : refus si le symbole décimal de Windows n'est pas le point
  (`symbole_decimal` ; HEC-RAS ouvre alors un message et attend un clic), refus si
  `Version_HECRAS` est vide, ligne « HEC-RAS : 7.0.2 » au journal.
- Recalage d'un plan validé qui garde son nom (décision du 10/11, remplace le refus du
  02/11) : clé `Remplacer_plan_source`. Le plan source qui porte le titre final n'est
  remplacé que si le calage est **conforme** (`Configuration.remplacer_plan_source` :
  `conclure` n'est appelé que dans ce cas) ; il part avec ses résultats et sa couche du
  `.rasmap` (`_retirer_resultats_rasmap`). Sans la clé, le pont refuse comme avant.
- Auto-tests : pilote 207, calage 142, pont 27 ; pytest de la CI 72.

**Fait, interface** (`calage_apports/plugin.py`, `noyau.py`) :
- Étape 1 : ligne à part « Le calage sera réalisé avec HEC-RAS 7.0.2. »
  (`label_version_calage`, `_phrase_version`). Si la version du modèle n'est pas
  installée sur le poste, la ligne le dit au lieu de promettre un calage. Ligne
  « HEC-RAS : 7.0.2 » au résumé de l'étape Lancer.
- Lancement : quand le plan de référence porte déjà le titre final, le refus devient
  une question (`_accepter_plan_final`, « Annuler » par défaut) ; l'accord est écrit
  sous `Remplacer_plan_source`. La ligne sous le préfixe prévient à la frappe.
- Réglages hors défaut : une seule table, `noyau.DEFAUTS_PARAMETRES` (16 clés) ;
  marque « ! défaut : 5 % » à droite du champ, sous la case pour les deux cases de
  l'étape Lancer (`_marque_defaut`, `_maj_defauts`) ; infobulle « Valeur par défaut : … » ;
  bouton « Revenir aux paramètres par défaut » en tête des étapes Modèle, Paramètres et
  Lancer, qui ne remet que son étape (`_bouton_defauts`, `_revenir_aux_defauts`). La
  marque n'est pas un témoin : elle ne bloque pas le lancement. La fenêtre de
  simulation par défaut est celle du plan.
- Banc QGIS sans modèle : 478 [OK], 0 [ECHEC]. Aperçus des trois étapes regardés hors
  écran (greffon `offscreen`), pas dans le QGIS du poste.

**Décisions de l'utilisateur, 10/11/2026** : version seulement affichée (ni choix, ni
mention des versions mêlées) ; règle de reprise gardée (plan d'étape « préfixe-apport
précédent » s'il existe, sinon plan de référence ; l'apport repris et l'aval sont remis
à zéro puis recalés, l'amont reste tel quel) ; paramètres hors défaut sur les trois
pages ; plan validé remplacé seulement sur calage conforme, après confirmation.

**Pas fait.**
- La sonde a d'abord buté sur le symbole décimal du poste (virgule : HEC-RAS attend un
  clic). L'utilisateur l'a mis au point ; elle a tourné l'après-midi (section ci-dessus).
- Les garde-fous eux-mêmes sont éprouvés par des leurres, pas sur HEC-RAS réel.
- Limite de `plan_detourne` : un collègue qui lance un autre plan du même projet pendant
  que le nôtre n'a encore rien écrit ferait arrêter notre calcul à tort.

## 8 novembre 2026 : le plan que HEC-RAS lit garde ses accents, sans version

Défaut trouvé sur Sensi le même jour (son commit `56ecafa`), présent ici.
`RasCmdr.compute_plan` (ras-commander 0.99.2, `RasCmdr.py` l. 954) appelle
toujours `BcoMonitor.enable_detailed_logging` avant de lancer HEC-RAS : il relit
le plan en UTF-8 `errors="ignore"` et le réécrit dès que `Write Detailed=` n'y
vaut pas 1. Un accent cp1252 y disparaît, sans U+FFFD :
« lit mineur à 40 » devient `lit mineur  40`. `PiloteHecRas.calculer` appelait `compute_plan` hors de
`_par_ras_commander`, et `_retablir_octets` ne reconnaissait que la forme
`errors="replace"`. Le banc ne le voyait pas : il remplace `compute_plan` par un
leurre.

- `calculer` pose `Write Detailed= 1` par `enable_detailed_logging` sous
  `_par_ras_commander`, puis appelle `compute_plan`, qui ne réécrit plus rien.
- `_retablir_octets` compare les lignes sans leurs U+FFFD : la ligne d'origine
  se confond avec ses formes `replace` et `ignore`. L'appariement reste dans
  l'ordre des lignes : une ligne vide ajoutée par ras-commander ne prend pas
  l'accent d'une ligne « é » seule.
- `src/test_calcul_accents.py` (pytest, ajouté à la CI) : bouchon partout ; vrai
  `compute_plan` sur une copie d'Aberou p07 (« à » cp1252, chemin DSS accentué
  dans la copie), `subprocess` remplacé dans le seul `RasCmdr`, chien de garde
  neutralisé, Ras.exe jamais lancé. 4 échecs sur l'ancien code, 4 réussis
  après, avec 0.99.2 (venv-hecras) et 0.106.1.

Aucune autre écriture de ras-commander hors garde dans la chaîne (0.99.2).
Non vérifié : aucun calcul HEC-RAS réel.

## 2 novembre 2026 : titres courts, version 0.9.30, non publiée

Demande : « diminuer la longueur des plans et unsteady flow et homogénéiser le
rendu » ; étapes « préfixe-injection », plan final « préfixe ». Décisions de
l'utilisateur : `préfixe-sans` pour le calcul à zéro (`préfixe-sans A3` en
reprise) ; « - » partout, modèle proposé `Riviere-Q100` ; confirmation si un
plan porte déjà le nom du préfixe ; pas de lecture des anciens titres, un
calage commencé se relance depuis le début.

- `calage.titre_etape` et sa copie `plugin._titre_etape` rendent les nouveaux
  titres. Préfixe vide : titres d'avant, inchangés.
- `pilote.elaguer_etapes(prefixe, apports, simuler)` compare à la liste exacte
  des titres : le test sur le début du titre aurait emporté `Q100-V2`. Le plan
  de référence ne vaut plus plan final. `--apports` devient obligatoire sur
  `pont_hecras.py elaguer-etapes`.
- `pont_hecras` refuse un plan source au titre final, et avertit au journal
  pour tout autre plan de ce titre. `plugin._accepter_plan_final` : même refus,
  et question au lancement, « Annuler » par défaut. La ligne sous le préfixe le
  dit à la frappe.

Non vérifié : aucun calcul HEC-RAS, RAS Mapper non ouvert sur un plan final au
préfixe seul. La note `methodologie_calage_amont_aval` cite encore les anciens
titres.

## 30 octobre 2026 : reference lines sans point, version 0.9.29, non publiée

Ardanavy, `Ard_aval.g04` : la couche « Sections de contrôle » arrivait vide, et
HEC-RAS s'arrêtait au démarrage de p11 (27/10) et de p15 (28/10) sur « access
violation … READ_UN_HDF_REF_P ». Le `.g04.hdf` nommait ses trois reference lines
sans aucun point. Essais sur copies : le `.g04` écrit par le plugin est sain
(HEC-RAS en tire les 12 points) ; un `.gXX.hdf` tenu ouvert (couche « Maillage 2D »
de QGIS, RAS Mapper) ne peut pas être réécrit, le chien de garde de ras-commander
ferme « Error writing geometry file », et le calcul tourne sur l'ancien HDF.
Corrigé : repli sur le `.gXX` au chargement, maillage affiché depuis une copie du
`.hdf`, calcul rejeté sur ce message, calage refusé sur des reference lines sans
point. Le `g04.hdf` du modèle a été réparé (groupe `Reference Lines` seul). Non
établi : quel programme a écrit le HDF sans points le 27/10 vers 17:55.

## 30 octobre 2026 : axe temporel retardé, version 0.9.29, non publiée

Signalement sur 25F193, Kondiztegi Q20 : l'entrée amont culmine à 2 h, la cible
du 1er apport à 4,5 h. Δt = -2,4 h : la cible décalée `cible(t - Δt)` commence
à -2,4 h, hors simulation. L'apport injecté démarrait à 4,19 m3/s à t = 0, montée
de crue perdue. Correctif :

- `calage.avance_hors_simulation` mesure, par section, de combien la cible décalée
  (à partir de 1 % de son pic) commence avant la simulation ;
- après le calcul de référence, `caler()` appelle `Modele.retarder(max des avances)`,
  puis refait le calcul de référence. Le retard va dans `ResultatCalage.retard_axe_h`
  et dans `alertes_chaine` (livrables) ;
- `PiloteHecRas.retarder` : retard arrondi à 10 pas (1 h à 6 min) ; tables de débit
  non calées précédées de leur 1re valeur, lignes d'origine intactes ; apports à
  caler prolongés ; fin de simulation et borne de `limiter_duree` repoussées ;
- à chaque apport, une avance restante (Δt remesuré, amont calé) est dite au journal.

Limites : seuls les hydrogrammes de débit sont retardés (avertissement sinon) ;
pas de temps hétérogènes refusés (le calage continue sans retard, cause au journal).
Auto-tests : calage 142 OK, pilote 190 OK. Non éprouvé sur HEC-RAS réel.

## 28 octobre 2026 : géométrie sans .hdf, version 0.9.28, non publiée

Signalement : « les référence lines ne s'importent pas sur qgis avec la 0.9.26 ».
« Charger les couches du modèle » échouait sur toute géométrie sans `.gNN.hdf` :
le contour de zone 2D du texte porte un troisième champ de 16 espaces par point,
que `_points_champs_fixes` convertissait en nombre. Champs vides ignorés ; le banc
de `geometrie.py` écrit le contour comme HEC-RAS. Défaut ancien (pas une régression
de la 0.9.26). Le pont a été essayé sur les géométries des cas de test, avec
ras-commander 0.99.2 et 0.110.1 (la plus récente) : toutes se chargent.

## 28 octobre 2026 : QGIS 4 (Qt 6), version 0.9.27, non publiée

Veille du 27/10, P7 : CI « UX QGIS » sous `qgis/qgis:3.44` et `qgis/qgis:4.2`.
Énumérations Qt qualifiées (`QSettings.Format.IniFormat`, `QgsTask.Flag.CanCancel`…),
`Qgis.GeometryType.Line`, `Qgis.LayerFilter.LineLayer`, `QFontDatabase` statique sous
Qt 6, comparaisons à l'énumération plutôt qu'à `int()`. Le repli `QVariant.String`
(QGIS < 3.38) garde sa forme plate. Banc 3.44 : 432 OK. Aucun calcul ne change.

## 27 octobre 2026 (nuit) : lexique et tri, version 0.9.26, non publiée

Demande : « reparcourir Rhoé, Hyétos, Plemmyra, Sensi et Calage ; prendre le
meilleur et les plus récentes évolutions de chaque pour la GUI, l'aide,
l'ergonomie et l'esthétique ». Deux évolutions du 27/10 reportées :

- **Lexique** (`calage_apports/lexique.py`, repris de Rhoé et Hyétos, termes
  propres à Calage, 23 termes) : dans les textes d'aide (`texte_aide`), les
  lignes d'état (`texte_etat`) et le mode opératoire, chaque terme est un lien
  discret (couleur du texte, sans soulignement) ; survol = définition, clic =
  entrée de la section « Lexique » (s12) de l'aide ; l'entrée cite sa source,
  lien ↗ quand l'adresse est vérifiée (HTTP 200, DOI relu sur Crossref).
  `interface.EtiquetteLexique` : `text()` rend le texte brut ; sans terme, le
  libellé garde son format. Le sommaire de l'aide et le fil gardent leur
  apparence de lien. Q100, SHYREG, Socose, période de retour ne figurent pas :
  les textes de Calage ne les emploient pas (Q100 seulement dans des exemples
  de préfixe).
- **Tri** : `table_suivi` devient `interface.TableauTriable` (repris de Rhoé,
  `triable`) : double-clic sur un en-tête = croissant, décroissant, puis
  retour à l'ordre du calage (amont → aval, sens imposé de la méthode) ;
  vides et « — » en dernier ; virgule décimale ; indicateur de tri ; seul
  l'en-tête vertical bouge. Le résumé des cibles (tableau HTML dans un
  libellé, ordre amont → aval) n'est pas triable : pas d'en-tête cliquable.

Tests : `src/test_lexique.py` (pytest, sans QGIS, ajouté à la CI) : 63
réussis, 68 avec les autres tests pytest de la CI ; banc QGIS sans modèle :
431 [OK], 0 [ECHEC] (415 avant ; contrôles de tri et de lexique ajoutés). La
source du critère de forme ne nomme pas le KGE : le banc l'interdit dans
l'aide. Non vu dans QGIS sur poste (rendu des liens, thème sombre).

## 27 octobre 2026 (soir) : pente absente ajoutée, pas encore publiée

Constat (Ardanavy aval, poste lsso, plan p07) : le bloc unsteady
d'`Affl_02__KOND` n'avait pas de ligne `Flow Hydrograph Slope=` (champ
« EG Slope » laissé vide dans HEC-RAS). `definir_pente` ne savait que
remplacer la ligne : la pente du classeur (0,0044191 m/m) est restée un
avertissement. Le calcul de référence (apports à zéro) a tourné ; le premier
calcul avec débit a planté dans `RasUnsteady.exe` (SNETREAL2, code 157).

Correction dans `src/pilote_hecras.py` : `definir_pente` ajoute la ligne
après `Stage Hydrograph TW Check=` (sinon après la table), puis reconstruit
`self.carte`, car les blocs suivants sont décalés d'une ligne. Banc
`pilote_hecras.py` : 183 [OK]. Version 0.9.22 (7592df7), poussée, zip copié
dans `V:\Perrin\TEST`, non publiée au dépôt PIO.

Ensuite, demande « ne trace pas le profil en long en dehors du modèle » :
`geometrie.profil_depuis_modele` met hors maillage tout point de l'axe hors du
contour de la zone 2D (`Perimeter` du HDF), en plus de la distance de 250 m ;
`livrables.figure_profil_en_long` coupe les bouts hors modèle de la figure.
Bancs : geometrie 33, livrables 16, pilote 183 [OK]. Version 0.9.23
(78bf747), poussée, zip copié dans `V:\Perrin\TEST` ; non vérifiée sur un
modèle réel.

Après la 0.9.23 (non versionné, non poussé) :
- « Supprime le choix des zones d'écoulement 2D : limité à 1 » : la ligne
  « Zone d'écoulement 2D » quitte l'étape Modèle ; `combo_zone_2d` reste hors
  fenêtre et porte le nom de la zone. Plusieurs zones : aucune retenue,
  message au chargement des couches, « Composer » bloqué sur « la zone 2D ».
  La chaîne (classeur, `Nom_zone_2D`) n'a pas changé.
- Étiquettes par défaut des injections et sections : nom sur fond blanc,
  rectangle à angles arrondis (rayon 3 mm, lu dans « tampon d'angle de 3 »),
  trait gris ; `etiqueter()` sert aussi aux étiquettes « nom — PK ». Posées
  APRÈS le `.qml`, qui les effaçait.
- Banc QGIS sans modèle : 408 [OK], 7 [ECHEC] ; les 7 (bande à 13 pt)
  existent à l'identique sur 78bf747, à traiter à part.

Puis « Élargis la bande puis fais une 0.9.24 » :
- Bande : à 13 pt, les étapes ne tiennent plus en hauteur, l'ascenseur
  vertical paraît et prenait 26 px aux entrées. La largeur réserve
  désormais `verticalScrollBar().sizeHint().width()`. Effet : la page perd
  26 px (572 → 546) ; l'étape Modèle défilait alors de côté, à cause de
  « Choisir une autre géométrie ou un autre flux » (543 px), raccourci en
  « Choisir la géométrie et le flux ».
- Banc : le contrôle des étiquettes (`_fond`) faisait planter QGIS une fois
  sur deux (référence dans une copie temporaire de `settings()`) ; corrigé.
- Banc QGIS sans modèle : 413 [OK], 2 [ECHEC] : à 13 pt, Paramètres
  (bouton « Valider la géométrie… », 752 px) et Lancer (cadres 653 px)
  défilent de côté. Non traité.
- Version 0.9.24, zip conforme, poussée, copiée dans `V:\Perrin\TEST`, non
  publiée au dépôt PIO.

Puis, sans nouvelle version : Paramètres et Lancer ne défilent plus de côté à
13 pt. Quatre libellés passent sur deux lignes, mots inchangés, nom
accessible sur une ligne : « Valider la géométrie et / générer le fichier des
hydrogrammes » (plancher de hauteur à deux lignes), « Importer des
hydrogrammes / d'un calcul précédent… », « Supprimer les plans d'étape /
après un calage réussi », « Demander n cœurs à HEC-RAS / pour chaque
calcul ». `BOUTON_GEOMETRIE` reste sur une ligne dans les messages. Banc
QGIS sans modèle : 415 [OK], 0 [ECHEC].

## 23 octobre 2026 (nuit) : ergonomie à fond, version 0.9.20

Branche `ergonomie-calage-1023` fusionnée dans `main` (avance rapide) à la
demande de l'utilisateur (« Oui. Push tout »), version 0.9.20, archive
`calage_apports_0.9.20.zip` conforme, poussé. **Publiée** au dépôt PIO le
24/10/2026 à 08 h 40 (`publier.bat`, STATUT=OK). La 0.9.19 a été publiée le
23/10/2026 à 19 h 40.

Demande : « optimise a fond l'ergonomie de calage des apports. Vérifie que les
liens hypertexte sont corrects. Pour le préfixe, propose plutôt "Cours-d'eau -
Q100 - ..." sinon il y aura des doublons quand plusieurs cours d'eau. Test
l'ergonomie et fais les modifications nécessaires dans une branche
spécifique. » Branche locale partie de `main` `b955a11` (0.9.19), non
poussée, non fusionnée, version inchangée.

- **Préfixe « cours d'eau - crue »** : un préfixe qui contient « - » relie
  les étapes par « - » (« Riviere - Q100 - sans_apport »), tiret final
  toléré ; sans « - », le souligné reste (« Q100_sans_apport ») : les
  calages en cours se reprennent à l'identique. Même règle dans
  `src/calage.py` (`titre_etape`) et `plugin.py` (`_titre_etape`).
  Excel : `donnees_calage_Riviere_-_Q100.xlsx` ; dossier proposé :
  `_calage\Riviere - Q100` (caractères interdits par Windows → « _ »).
- **Ligne sous le préfixe** (`label_titres_prefixe`) : titres et Excel à la
  frappe, plus long titre sur 32 caractères, « ⚠ Trop long » avec le compte
  à retirer, « ⚠ Accents » (HEC-RAS met « ? » dans ses résultats).
- **Liens** : liens externes (18 URL, HTTP 200), relatifs, ancres s1 à s11
  vérifiés. Le fil menait le dossier de sortie à l'étape Lancer : les liens
  portent maintenant « rang:champ » et donnent le focus au champ.
- **États** : une seule écriture de l'étape suivante (`_maj_coherence`),
  vraie selon les cibles manquantes ; « Paquet composé » idem.
- **Textes** : nombres à virgule, dates « 24/10/2026 à 03 h 15 », pluriels
  accordés (`compte()`), accents rendus aux messages du noyau, sens du tracé
  en mots, noms d'étape homogènes, légende « calculé », vouvoiement.
- **Disposition** : l'heure du Suivi passe sous ses boutons (débordement de
  9 px à 13 pt sur 720 px) ; le cadre vide des cibles ne répète plus la
  consigne.

Banc sans `--modele` : 413 [OK], 0 [ECHEC] (13 contrôles nouveaux ; les
deux contrôles clavier du fil se sautaient, leur regex ignorait « rang:champ ») ;
`python src/calage.py` et l'autotest du noyau passent ; aperçus clair et
sombre, 9 et 13 pt, 720 et 940 px : aucun défilement de côté.

## 23 octobre 2026 (soir) : esthétique commune (non publié)

Leçons de Rhoé et de Hyétos appliquées, sans changement fonctionnel ni de
version (0.9.18), zip non reconstruit, rien poussé. Quatre commits sur
`main` :

- `79c1ca4` : ruban, jauges et courbe du suivi sur la carte du registre
  commun (`calage_apports/registre.py`, copie identique de Rhoé), dans les
  deux thèmes ; verdict « ✔ » / « ⚠ » ; légende de la courbe au-dessus du
  tracé.
- `931aacf` : à 13 pt sur 720 px, plus de défilement de côté (chemin du
  dossier surveillé coupable, chemins de « Aide et configuration » sur leur
  ligne, barre de préparation à la largeur de son texte).
- `f1bb274` : la barre d'onglets cède la place à la bande commune
  (`calage_apports/bande.py`, copie identique) ; le « ! » d'étape passe sur
  l'entrée de la bande ; « onglet » devient « étape » dans les textes.
- `47d9521` : le banc donne au greffon `offscreen` le dossier des polices
  du système ; les 4 échecs de référence étaient des artefacts de police.

Banc `test_plugin_qgis.py` sans `--modele` : 400 [OK], 0 [ECHEC]
(référence : 4 [ECHEC]). Aperçus remplis, plate-forme windows, clair et
sombre, 9 et 13 pt, 720 et 940 px : aucune page ne défile de côté.

## 23 octobre 2026 : bouton dans la barre « CPN » (non publié)

Le bouton quitte sa barre propre « Calage des apports » pour la barre « CPN »,
commune aux extensions de la maison (`calage_apports/cpn.py`, copie identique
dans chaque extension). Version inchangée (0.9.18), zip non reconstruit.

## Reprendre ici — 11 octobre 2026 : branche `audit-1011-calage`, à fusionner

Correctifs de l'audit du 11/10/2026 et trois décisions de Cédric du même
jour. Sept commits sur la branche locale `audit-1011-calage`, partie de
`main` (`b692ca6`, 0.9.17). Rien n'est poussé ni fusionné. La version reste
0.9.17 dans `metadata.txt` ; l'entrée de changelog est écrite sous le numéro
provisoire 0.9.18.

- **A1** `e51312d` : le ménage de fin de calage ne retire plus le dossier
  de sortie `_calage\<préfixe>` ; seulement `_calage\sections.*`,
  `_calage\injections.*` et les sauvegardes (STATUT § 2.7).
- **A2** `2006a5f` : remplacer un plan homonyme n'efface plus une géométrie
  ou un flux sans plan.
- **A3** `e309bc1` : un fichier HEC-RAS réécrit garde son encodage et ses
  octets (lecture UTF-8 puis cp1252 puis latin-1).
- **A4** `2efe7c3` : le projet chargé est le `.prj` désigné.
- **ASCII = cp1252** `9baee91` : un accent écrit dans un fichier ASCII part
  en cp1252, comme HEC-RAS l'écrit ; le `.rasmap` reste en UTF-8.
- **Écritures de ras-commander** `55debba` : clones, titre du clone de
  géométrie, sorties HDF, essais et cœurs passent par
  `PiloteHecRas._par_ras_commander`, qui rend au `.prj` et aux fichiers leur
  encodage et leurs octets. Mesuré sur un projet fabriqué : avant, la BC
  line « Écluse » de la géométrie clonée devenait `EF BF BD` et l'apport
  sortait du calage sans message.
- **Documentation** : STATUT § 2.7 et § 2.11, ce paragraphe, changelog.

Bancs de la branche : `pilote_hecras.py` 181 [OK], `geometrie.py` 32,
`elaguer_projet.py` 20, `noyau.py` 55 ; pytest 5 réussis (dont les 3 neufs
de `test_projet_hecras.py`) et 11 sous `python-qgis-ltr.bat` ;
`test_plugin_qgis.py` hors écran 372 [OK] et 4 [ECHEC], les mêmes que sur
`main` (géométrie de la fenêtre sous la plateforme `offscreen`). Aucun
calcul HEC-RAS lancé, aucun modèle réel retouché.

**Reste à Cédric** :
1. Relire et fusionner `audit-1011-calage` dans `main` (commit direct, sans PR).
2. Choisir la version (0.9.18 proposé) : `version=` de `metadata.txt` et
   titre de l'entrée de changelog.
3. Construire le zip, publier dans `00-depot_QGIS`, vérifier dans QGIS.
4. Un calage réel sur un modèle à noms accentués, pour voir HEC-RAS
   apparier « Écluse » (non fait : aucun calcul lancé par la branche).

## Reprendre ici — 28 septembre 2026 : 0.9.17, deux défauts vus sur Suhi-Q100

Calage réel Suhi-Q100 (SUHI_ARAN, 12 apports, 18 calculs, 27 h 46, journal
`calage_20260925_174155.log`, poste lsso). Il est **non conforme**, et c'est
juste : SUH06 est en pointe à 104,5 % et SUH07 à 103,9 %, pour 2 % admis.
Le remous des apports aval les a fait dériver après leur calage.

- **Le plan final n'est pas visible sous son nom dans RAS Mapper.** Le
  `.rasmap` avait bien été écrit, mais RAS Mapper l'a réécrit le 28/09 à
  08:15 et a renommé la couche p23 en « Apport_SUH12 ». Il a pris ce nom
  dans les attributs de `Plan Data/Plan Information` du `.p23.hdf`, que
  `conclure()` ne retitrait pas. Correctif :
  `PiloteHecRas._retitrer_resultats_hdf`, appelé par `conclure()`. Il réécrit
  les attributs Plan Name, Plan ShortID, Plan Title et Flow Title, et ne lève
  jamais. Contrôle neuf dans `pilote_hecras.py`, banc vert.
- **L'élagage coché ne fait rien, sans le dire.** C'est voulu : il n'élague
  que sur un calage conforme, parce que la reprise a besoin des plans
  d'étape. Mais rien ne l'annonçait. Correctif : `pont_hecras.py` écrit
  désormais un AVERTISSEMENT quand la case est cochée et le calage non
  conforme.
- Constat écrit dans `0-HECRAS/.../08_constats_mesures.md`.

Bancs : QGIS **381 contrôles, aucun échec** ; `pilote_hecras.py` vert ;
`calage_apports_0.9.17.zip` conforme (le garde-fou a refusé un premier jet
qui citait « SUH12 » dans un commentaire). **Publiée** dans `00-depot_QGIS`
(STATUT=OK), vérifiée par `verifier_dans_qgis.py`, synchro L lancée.

**Non fait** : le modèle réel n'est pas retouché (p23.hdf et `.rasmap` portent encore
« Apport_SUH12 ») ; affichage dans RAS Mapper toujours pas vérifié à
l'écran.

## Reprendre ici — 24 septembre 2026 (après-midi) : 0.9.16

Trois demandes utilisateur après la publication de la 0.9.15 :

- **« Importer des hydrogrammes d'un calcul précédent »** remplace
  « Reprendre un Excel… » (`noyau.importer_hydrogrammes`) : cibles par
  en-tête `Cible_<section>` avec `Temps_h`, pentes par nom d'apport, dans
  l'Excel de ce calcul, rien d'autre. Aucune cible commune → rien d'écrit,
  les deux listes nommées ; sinon le compte rendu (dans la page) nomme
  importés, restés vides, ignorés, pentes. La reprise de classeur disparaît
  avec lui : reprendre un calcul = recomposer, puis importer.
- **Plus de couches PK** : le PK s'étiquette sur les couches de base ; celles
  de la 0.9.15 partent à la composition suivante.
- **Plus de changement d'onglet automatique** après composition et lancement.

Bancs : QGIS **381 contrôles, aucun échec** ; noyau vert (9 contrôles
d'import) ; `calage_apports_0.9.16.zip` conforme, garde-fou vert.
**Publiée** dans `00-depot_QGIS` et vérifiée par `verifier_dans_qgis.py`
(profil jetable) ; commit sur `main`. **Non fait** : fenêtre regardée à
l'écran. Juste après, `D:\1-Python` est renommé `D:\1-Dev` par la session
« 1-python-ee » : relire `D:\1-Dev\CLAUDE.md` avant de reprendre.

## Reprendre ici — 24 septembre 2026 : 0.9.15, la composition redevient un clic

Le dépôt a déménagé le même jour :
`D:\1-Python\1-Utilitaires\1.1-Plugins_QGIS\01-Calage_apports`, dépôt
d'extensions `..\00-depot_QGIS` (table ancien → nouveau dans
`D:\1-Python\CLAUDE.md`). Trois demandes utilisateur, plan validé avant
d'écrire.

- **Plus de recomposition automatique.** Taper « Q100 » en marquant une pause
  composait « Q1 » : `_calage\Q1\`, classeur, JSON, SHP, et la fenêtre
  basculait dessus. Minuteur et ses cinq méthodes retirés ; seul le bouton
  « Valider la géométrie et générer le fichier des hydrogrammes » compose.
- **Un « ! » rouge** sur chaque champ périmé et sur le titre de son onglet
  (`_temoin`, `_avec_temoin`, `_maj_temoins`), infobulle avec les deux
  valeurs ; `_COMPARES` passe de 11 à 22 clés ; « Paquet composé » ne compte
  plus et **le lancement est refusé** tant qu'un « ! » reste allumé. Règle :
  un écart est un champ qui a **bougé depuis l'arrivée du paquet**
  (`_valeurs_au_paquet`, pris par le setter de `classeur`) — sinon un Excel
  repris sans son modèle n'aurait jamais pu se lancer.
- **Couches PK remplacées**, marquées par `MARQUE_PK`, au style des couches
  de base, étiquette « nom — PK », posées sous elles. Piège mesuré :
  `loadNamedStyle` efface les propriétés personnalisées — marque posée après
  le style.
- Au passage : la case d'élagage cochée après composition était ignorée —
  écrite au lancement, relue à la reprise. Aide, README, LISEZMOI : l'ancien
  bouton « Contrôle paramétrage / en bas de la fenêtre » remplacé.

Bancs : QGIS **376 contrôles, aucun échec** (363 avant) ; noyau vert ;
`faire_zip.py` conforme, `calage_apports_0.9.15.zip` construit ; garde-fou
d'archive vert. **Publiée** dans `00-depot_QGIS` (`publier.py` STATUT=OK) et
vérifiée par `verifier_dans_qgis.py` dans un profil jetable : installée par
la boîte de QGIS, version lue, mise à jour proposée, `plugin.py` importé.
Commit sur `main`, sans branche (demande utilisateur). **Non fait** : fenêtre
regardée à l'écran (« ! » dans les onglets, thème sombre, 13 pt) ; banc
`--modele`. Par quoi reprendre : (1) mettre à jour l'extension dans le
profil ISL depuis le gestionnaire et regarder la fenêtre ; (2) la limite de
la règle : une reprise sur une fenêtre qui décrit déjà un autre modèle ne
s'annonce pas.

## Reprendre ici — 22 septembre 2026 : la couverture comptait Dt deux fois

Calage réel **Aran-Q100** (SUHI_ARAN, 11 apports ARA07→ARA17, 13 calculs,
31 h 49 de machine, journal `calage_20260920_193228.log`) rendu **2/11
conformes** à 99,3–100,5 % de volume : neuf « la fenetre de calcul ne couvre
que 45 à 90 % », plus « le decalage (-11 h) excede la fenetre jugee (9,5 h) »
sur ARA17. **Faux positifs.** Le modèle répond 4,6 à 11 h *avant* les cibles
(Dt négatif) ; `criteres.diagnostiquer` rognait la fenêtre jugée sur
l'étendue brute des deux axes puis retirait encore |Dt| d'un côté — Dt compté
deux fois. Le calcul couvrait la fenêtre `[f0, f1]` en entier.

- **`src/criteres.py`** : avec une fenêtre, la cible est lue sur `[f0c, f1c]`
  et le calcul sur `[f0c + Dt, f1c + Dt]`, bornés par ce que chaque série
  porte ; la garde « décalage plus long que la fenêtre » devient
  `|Dt| >= fin - debut` explicitement (même valeur qu'avant sans fenêtre).
  Auto-test § 7 ter bis. Sans fenêtre : rien ne change.
- **`src/calage.py`** : le plafond du plan de référence se compare à la
  durée *en vigueur* (None de `limiter_duree` = plan inchangé), et **alerte**
  quand la perte dépasse `marge_duree_h` — le journal se taisait dès la
  deuxième étape (neuf étapes bornées à 20,5 h pour 21,2–23,3 h voulues).
- **`src/reference_calage_fictif.json`** refigé : seuls `rapport_volume`
  (≤ 0,02 %) et `part_cible_jugee` bougent — le volume est intégré sur toute
  la fenêtre au lieu de la fenêtre amputée de |Dt|.

**Preuve sur les séries du suivi** (`avancement.json` + cibles du classeur,
mêmes fenêtres et Dt que le journal) : ancien critère 9 bloquantes, nouveau
**0 bloquante, 11/11 convergent, volumes 99,9–100,1 %**. Restent deux
réserves non bloquantes vraies : 0,3 h (ARA15) et 0,5 h (ARA17) de fenêtre
non simulées — le plan de référence désigné était **p12**, plan d'étape du
calage précédent déjà raccourci à 20 h 30 (la reprise cherchait
« Ara-Q100-V1_Apport_ARA06 », le préfixe ayant perdu un « n »). Pour un
rejeu : repartir de p07 ou p14 (48 h), ou rallonger `Simulation Date` de p12.
Les CL amont (BC_SUH_01, 200 × 10 min = 33 h) le permettent sans retouche.

**Non fait** : les livrables réels ne sont pas régénérés (h5py absent de ce
poste ; `reconstruire_livrables.py --plan 26` sur le poste de calcul le fait
sans recalcul). La dérive de Dt le long de l'axe (6,4 h) reste une vraie
question de base de temps des cibles.

**0.9.7 — les cœurs se proposent (demande utilisateur, même jour).** Lu dans
le `.p26.hdf` : « CPU Affinity ON (Performance Cores 0,2,4,6) »,
`Maximum number of cores = 4` — HEC-RAS employait déjà les quatre cœurs P du
poste de calcul, quoi que le plan demande (`UNET D2 Cores = 0, 0, 8`).
Vérifié sur GitHub (v0.99.1 → v0.102.0) : `compute_plan(num_cores=)` appelle
`RasPlan.set_num_cores`, qui réécrit **toutes** les lignes `UNET D1 Cores=`,
`UNET D2 Cores=`, `PS Cores=` du plan calculé avant le calcul ; 0 = tous ;
docstring « 2 à 8 » ; limite : relecture/réécriture UTF-8 `errors="replace"`.

- **`calage_apports/materiel.py`** (neuf, repris de Sensi, ctypes seul) :
  inventaire du poste, `suggestion` = cœurs utiles (P si hybride) plafonnés
  à 8, `conseil()` qui dit ce que le plan demande et si cocher changera
  quelque chose. Auto-test `__main__`.
- **Lancer** : groupe « Calcul HEC-RAS » entre la conservation des plans
  d'étape et la configuration complète. Case décochée « Demander N cœurs à
  HEC-RAS pour chaque calcul », étiquette sous elle, suit le plan choisi.
  Le récapitulatif annonce les cœurs quand la case est cochée.
- **Paramètre `Coeurs_par_calcul`** (0 = plan inchangé) : écrit au
  lancement avec les autres réglages, relu à la reprise d'un classeur,
  contrôlé (entier 0–64), défaut dans `preparer_classeur`, template,
  commentaire `style_classeur`. `lister_projet_hecras` rend `coeurs_2d`.
- **Chaîne** : `PiloteHecRas(coeurs=)`, `calculer()` passe `num_cores` ;
  `preparer()` journalise « coeurs demandes … (plan de reference demande
  « UNET D2 Cores = tous, 8 ») ». Le plan de référence n'est jamais touché.

Banc QGIS : **354 contrôles, aucun échec, sortie 0** (cinq neufs). Ce poste
(Core Ultra 5, 2 P) propose 2. **Non fait** : aucun calage réel relancé avec
la case cochée ; fenêtre non regardée ; plafond 8 = recommandation citée.
Retour écrit dans `0-Ergonomie/retours/CALAGE_APPORTS.md`.

**0.9.8 — l'Excel dès le préfixe (demande utilisateur, même jour).** La
composition automatique exigeait le dossier de sortie, champ de l'étape
Lancer, vide par défaut : à la saisie du préfixe (étape Objectifs), rien ne
se composait. `_proposer_dossier_sortie()` remplit le champ avec
`<modèle>\_calage\<préfixe>` dès que modèle et préfixe sont connus (au
chargement du projet et à chaque frappe du préfixe, connecté avant
`_maj_resume`), et ne remplace jamais une valeur saisie à la main (mémoire
de la dernière proposition). Infobulle du champ et texte d'attente du
classeur mis à jour. Banc QGIS : **357 contrôles, aucun échec, sortie 0**
(trois neufs). Non fait : aucun modèle réel chargé au banc — la chaîne
préfixe → dossier → composition → Excel est éprouvée jusqu'au dossier.

**0.9.9 — la recomposition automatique plantait sur tout poste.** Erreur
vue chez lsso le 22/09, deux fois, après réinstallation :
`_composer_et_controler() got an unexpected keyword argument
'ecrire_geometrie'` à la ligne 1948 (le minuteur de recomposition).
**Première explication, fausse** : une classe d'avant la 0.9.5 encore
chargée dans QGIS — réfutée par la récidive après redémarrage. **Cause
réelle** : le décorateur `avec_sablier` enveloppait la méthode avec
`def enveloppe(self)`, sans `*args, **kwargs` ; la méthode a reçu deux
mots-clés en 0.9.5 et le minuteur l'appelle avec — `functools.wraps`
donnait à l'enveloppe le nom de la méthode, d'où un message qui accusait
celle-ci. Latent depuis la 0.9.5, jamais exercé : le banc n'appelait la
méthode que sans argument, et la recomposition automatique « n'a jamais
tourné contre un vrai modèle » (CHECKPOINT 0.9.6). Correctif : l'enveloppe
transmet les arguments. Le banc appelle désormais la méthode exactement
comme le minuteur, à travers le sablier, puis vérifie que ni le verrou de
composition ni le sablier ne restent posés.

**Et le premier correctif tuait le banc** — code 9, sans trace, deux fois,
`faulthandler` muet. Deux méthodes au sablier sont branchées sur
`clicked`, qui émet un booléen : avec `self` seul, PyQt retombait tout seul
sur l'appel sans argument ; avec `*args`, l'enveloppe passait le booléen à
`_charger_couches_modele` / `_recontroler_classeur`, qui le refusaient — et
une exception dans un slot PyQt ne fait pas une boîte, elle tue le
processus (qFatal). L'enveloppe **tronque désormais les positionnels au
nombre que la méthode déclare** (`inspect.signature`), le repli que PyQt
faisait pour nous. Éprouvé hors QGIS sur un mannequin (clic avalé,
mots-clés transmis, `*args` intact, curseur rendu) et au banc. Banc QGIS :
**361 contrôles, aucun échec, sortie 0** — dont « le sablier survit à un
vrai clic », le contrôle existant qui mourait avec `*args`. La sortie
tamponnée du banc masque la ligne exacte de la mort : lancer le banc avec
`python -u` quand un processus s'arrête sans trace. Le « code 127 sans
trace » du 21/09 (ré-entrance) relève sans doute du même mécanisme.
Le texte d'attente de l'étape Lancer ne renvoie plus à « Écrire dans la
géométrie HEC-RAS en bas de la fenêtre » (bouton à l'étape Modèle depuis
la 0.9.6) : une seule phrase, `ATTENTE_PAQUET`, dite aux deux endroits.

**0.9.10 — un bouton, un dossier, un nom (trois demandes du poste de
calcul, même jour).** « Ouvrir dans Excel » restait gris après le préfixe :
la composition automatique renonce en silence dès qu'un préalable manque.
Décisions de l'utilisateur, qui défont celles du 20-21/09 : **un seul
bouton** « Valider la géométrie et générer le fichier des hydrogrammes »,
**sous le préfixe** (groupe Hydrogrammes cibles), branché sur
`_composer_et_controler` — écrire, composer, contrôler, compte rendu ; gris
tant qu'un préalable manque (`_etapes_avant_controle` compte désormais
l'axe, le préfixe et le dossier), refus explicite au clic. Le bouton
« Écrire dans la géométrie HEC-RAS » de l'étape Modèle et `_ecrire_seulement`
disparaissent. Le **dossier de sortie** remonte juste au-dessus de
« Hydrogrammes cibles » (étape Paramètres) ; l'étape Lancer garde la
conservation des plans, les cœurs, la configuration, le lancement.
L'onglet **« 2. Objectifs » devient « 2. Paramètres »** ; les refus disent
« Étape Paramètres : … » au lieu d'un « Onglet 3 » périmé. Banc : ordre des
groupes des deux onglets, bouton sous le préfixe, clic sans modèle → refus,
navigation Alt depuis l'étape Paramètres. Banc QGIS : **363 contrôles, aucun
échec, sortie 0** ; la page Paramètres tient dans la vue la plus étroite
(400 px pour 675) malgré le libellé de 60 caractères. Non fait : fenêtre non
regardée, aucun vrai modèle au banc.

**Mesure du 22/09 après-midi — calage réel Aran-Q20 avec la 0.9.10.** Lancé
11:21 depuis le plugin, plan de référence **p04** (48 h, fenêtre pleine),
16 apports, case des cœurs **cochée : 8 demandés**. Le poste n'est pas le
portable du Q100 : `p27.hdf` dit « Performance Cores 0,2,…,62 » (32 cœurs
de même classe) et **« Maximum number of cores = 8 »** — un nombre demandé
est honoré ; sur le Q100, « tous » n'avait donné que 4 sur 4 P. Référence :
48 h simulées en **1 h 48** (26,4 × le temps réel ; Q100 : 7,4 ×, autre crue).
Calendrier 17,2 → 48,4 h, sans plafond. ARA02 : essai 1, 100,0/100,0/100,0 %,
60 min. ARA03 en cours (Dt −3,0 h, fenêtre 0–13,8 h, 18,2 h simulées).
Suivi estimé par la chaîne : fin vers 05:07 le 23/09. `materiel.conseil`
(0.9.11) ne prétend plus que « tous » prend tous les processeurs logiques.
Le plafond 8 reste non mesuré : sur cette station, 16 pourrait aller plus
vite — à essayer sur un plan seul, jamais pendant un calage.

**Correctif du 23/09 matin — 0.9.12, un refus de composer ne met plus le
classeur de côté.** La CI, bloquée du 20 au 23 septembre par le quota GitHub
Actions (2 000 min/mois, épuisées le 19), repart après relèvement du budget
et révèle un banc `noyau.py` rouge depuis la 0.9.2 : `preparer_classeur`
renommait l'ancien classeur en `.precedent.xlsx` **avant** le garde-fou
« Temps_h », si bien qu'un refus faisait disparaître le fichier canonique
alors que le message promettait « le classeur n'est pas touché ». Mise de
côté déplacée juste avant l'écriture ; le banc vérifie qu'aucune copie
`.precedent` n'apparaît sur un refus (46 contrôles OK en local avec
venv-hecras ; PR #6 fusionnée, CI verte). Suite en 0.9.13 : `STATUT.txt` et
le changelog de `metadata.txt` remis à niveau (0.9.7 à 0.9.13), PR #4
rebasée et fusionnée.

**Intégration du 23/09 — 0.9.13, la recherche des interpréteurs Python quitte
le fil graphique.** PR #4 (Codex, 20/09, brouillon en conflit) rebasée sur la
0.9.12 : un seul conflit, la ligne d'import de `plugin.py` (`materiel` ajouté
en 0.9.7) ; ses retouches documentaires, déjà dans main, abandonnées.
`installation.TacheRecherchePython` porte la recherche des candidats
(`noyau.pythons_candidats(journal, annule)`), le choix reste sur le fil
graphique, le résultat attend la réouverture de la fenêtre, aucune
installation implicite après annulation ou erreur. Vérifié : banc `noyau.py`
46 OK, banc QGIS local **363 contrôles, aucun échec** (python-qgis-ltr),
pytest hors QGIS 2 tests, CI verte (les trois scénarios QGIS natifs tournent
dans le conteneur). Fusion en rebase, branches distantes fusionnées
supprimées : il ne reste que `main`. `STATUT.txt` et le changelog de
`metadata.txt` rattrapent 0.9.7 à 0.9.13 ; la règle 2.5 dit 32, plus 30.
Le stash du 18/09 (« Reprendre les hydrogrammes d'un autre Excel », absent
de main) a été abandonné le 23/09 à la demande de l'utilisateur ; commit
`defe62ee`, récupérable par `git stash apply` tant que git ne l'a pas purgé.

## État précédent — 21 septembre 2026 : 0.9.6, le bouton rentre à l'étape 1

Banc QGIS : **347 contrôles, aucun échec, sortie 0**. Plugin installé et
ouvert dans le QGIS du poste ; version lue : 0.9.6.

- **Le bouton rejoint l'étape « Modèle »**, sous les couches qu'il écrit.
  Puisqu'il ne compose plus rien, ce qu'il consomme tient tout entier dans
  cet onglet — la raison de sa permanence (0.7.24) a disparu. Compte rendu
  dans la page ; échec en boîte.
- **Correctif important de la 0.9.5** : la recomposition automatique pouvait
  se **ré-entrer** — le minuteur partait pendant une composition, deux
  écritures concurrentes, et le processus s'arrêtait **sans trace**
  (code 127, reproduit au banc). Verrou posé, et aucun rendez-vous tant que
  les préalables ne sont pas tous là.

**Toujours pas prouvé** : la recomposition automatique n'a jamais tourné
contre un vrai modèle. Le banc éprouve la programmation, les refus et le
bandeau — pas un cycle complet écran → fichiers. Premier point de recette.

## État précédent — 21 septembre 2026 : 0.9.5, la composition est automatique

Banc QGIS : **345 contrôles, aucun échec**. Plugin **installé et ouvert** dans
le QGIS du poste ; version lue par QGIS : 0.9.5.

« Contrôle paramétrage » faisait trois choses. Les deux réversibles —
composer, contrôler — se font **seules**, 1,5 s après le dernier changement,
et seulement s'il y a un écart entre l'écran et le paquet. La troisième —
**écrire dans la géométrie HEC-RAS** — reste un bouton, qui porte enfin ce
nom. Le bandeau nomme ce qui a été reporté.

Conséquence assumée : la sauvegarde du classeur passe de l'horodatage à **un
seul niveau** (`.precedent.xlsx`). Automatique, un horodatage par frappe
enterrerait le dossier de sortie.

**Ce qui n'est pas prouvé** : la recomposition automatique n'a **jamais tourné
contre un vrai modèle** — le banc éprouve sa programmation, son refus pendant
un calage et son bandeau, pas un cycle complet. C'est le premier point de
recette.

Par quoi reprendre : (1) **charger un modèle et changer un réglage** — vérifier
que le paquet se recompose et que le bandeau le dit ; (2) ouvrir **RAS Mapper**
sur un calage abouti (0.9.3, jamais vu à l'écran) ; (3) thème clair et 13 pt ;
(4) refaire les six captures ; (5) le rattrapage des plans déjà calculés.

## État précédent — 21 septembre 2026 : 0.9.4, quatre demandes de plus

Banc QGIS : **337 contrôles, aucun échec**.

- **Le préfixe rejoint le groupe du fichier qu'il nomme**, renommé
  « Hydrogrammes cibles ». La raison de l'avoir tenu dehors depuis la 0.8.4
  — « le groupe voisin se grise » — a été **vérifiée** et n'en est plus une.
- **L'emprise 2D** : contour rouge, aucun remplissage. Elle masquait le
  maillage et les sections sous un aplat aléatoire.
- **Les listes d'étapes de l'aide** décrivaient encore six rubriques avec
  « Sorties » en deuxième : le dossier de sortie vient **après** les
  objectifs.
- **Changer le préfixe puis recomposer** est annoncé **avant** le clic.
  Mesuré : rien n'est supprimé, l'ancien classeur garde ses cibles — mais
  le neuf naît vide, ce qui à l'écran ne se distingue pas d'une perte.

**DEMANDE OUVERTE, non traitée** — supprimer le bouton « Contrôle
paramétrage » et faire le contrôle automatiquement, en annonçant ce qui a
changé. Non fait à dessein : ce bouton porte **le seul geste irréversible
de la fenêtre**, l'écriture dans la géométrie HEC-RAS. Le rendre
automatique réécrirait le modèle du client à chaque frappe. La découpe à
trancher est dans STATUT.txt § 1.

## État précédent — 21 septembre 2026 : 0.9.3, RAS Mapper voit le résultat

La demande laissée ouverte par la 0.9.2 est traitée. **Cause trouvée sur
deux modèles réels** : l'arbre *Results* de RAS Mapper ne parcourt pas le
dossier, il liste ce que le `.rasmap` déclare — et ras-commander ne l'écrit
jamais. Sur le modèle de l'affaire, **treize plans** calculés par la chaîne
portaient 300 à 420 Mo de résultats et le `.rasmap` n'en déclarait **aucun**.

`conclure()` inscrit maintenant le plan final dans le bloc `<Results>`.
Bancs : `pilote_hecras.py` vert (neuf contrôles neufs), banc QGIS 329,
`calage.py` vert, plus un essai sur une **copie du `.rasmap` réel**.

Par quoi reprendre : (1) **ouvrir RAS Mapper** sur un calage abouti — c'est
la seule chose que je n'ai pas pu vérifier ; (2) décider d'un **rattrapage**
pour les treize plans déjà calculés, aujourd'hui invisibles ; (3) refaire
les six captures, toujours de la 0.8.2 ; (4) regarder la fenêtre en thème
clair et à 13 pt ; (5) les six échecs du banc `--modele`, antérieurs.

## État précédent — 21 septembre 2026 : 0.9.2, et une demande ouverte

Banc QGIS : **329 contrôles, aucun échec**.

- **Recomposer ne perd plus rien** : l'ancien classeur est mis de côté,
  horodaté, comme la géométrie. Le nom canonique ne bouge pas.
- **Contrôle de cohérence permanent** : onze réglages comparés à chaque
  modification entre l'écran et le paquet composé, l'écart nommé avec les
  deux valeurs. C'est le paquet que le calage lit.
- **Le journal en cours dans le Suivi**, repliable et déroulant, à côté de
  l'encadré des alertes qui ne retient que les mots d'alerte.

**DEMANDE OUVERTE, non traitée dans cette version** — après un calage
réussi, le plan « <préfixe>_avec_apports » existe mais **RAS Mapper ne
montre pas ses résultats**. Le plan final n'est pas un clone : c'est la
dernière étape **retitrée**. RAS Mapper nomme son dossier de résultats
d'après le `Short Identifier`, et la base `0-HECRAS` note que
ras-commander **ne met jamais le `.rasmap` à jour**. À instruire sur un
modèle réel **avec résultats** — c'est par là qu'il faut reprendre.

## État précédent — 20 septembre 2026 (suite) : 0.9.1, la fenêtre regardée

Plugin **installé dans le profil ISL et ouvert** dans QGIS 3.44.8-Solothurn.
Banc QGIS : **310 contrôles, aucun échec**.

- **Onglet Objectifs dans l'ordre du parcours** : précision, la ligne qui
  demande de composer — **sortie du groupe qu'elle débloque** —, l'Excel,
  puis ce que portent les cibles.
- **Une barre « Préparation n/4 »** à côté de « Contrôle paramétrage » :
  la saisie avant lancement, pas le calage. Le fil conducteur ne dit plus
  le compte, qui se lisait deux fois.
- **Trois défauts que seule la fenêtre réelle a montrés** : QGIS ne savait
  plus lire la version du plugin (changelog non indenté → `metadata.txt`
  illisible par `configparser`, `__error__` depuis la 0.8.5) ; le
  récapitulatif de reprise restait vide à l'ouverture ; le compte était
  dit deux fois. `faire_zip.py` refuse maintenant une archive dont QGIS ne
  lirait pas la version.

Par quoi reprendre : (1) **refaire les six captures** — elles datent de la
0.8.2 ; (2) regarder la fenêtre en **thème clair**, à **13 pt**, et en
petite fenêtre — seul le sombre à 940 × 780 a été vu ; (3) **lancer un
calage** : rien de la chaîne n'a tourné aujourd'hui ; (4) instruire les six
échecs du banc `--modele`, antérieurs ; (5) `pont_hecras.py autotest`.

## État précédent — 20 septembre 2026 : 0.9.0, trois demandes utilisateur

Cinq onglets, la reprise annoncée avant le clic, les paramètres hors du
classeur. **Banc QGIS rejoué sur le poste** (`C:\Program Files\QGIS\LTR`) :
**297 contrôles, aucun échec** — c'est le premier passage depuis la 0.8.4, et
il solde la dette « banc non rejoué » qui traînait depuis le 17 septembre.

- **L'onglet « Sorties » disparaît.** Ses groupes rejoignent « Lancer », après
  « Apports à déterminer » ; le préfixe de scénario quitte « Objectifs » pour
  se poser au-dessus du bouton. L'ordre de la page est celui de la décision, et
  c'est l'ordre que le banc éprouve.
- **Un récapitulatif au-dessus du bouton** dit d'où le calage repart, de quel
  plan d'étape — nommé avec son préfixe —, ce qui est tenu pour calé et ce qui
  sera calculé. La boîte de reprise ne s'ouvrait pas après un **échec** : rien
  n'étant « validé » en aval, rien ne se perdait, donc rien ne se disait.
- **Les paramètres quittent l'Excel** pour `<nom du classeur>.json`, porté par
  un module unique, `src/parametres.py` (chaîne à 10 modules). Un classeur
  d'avant est encore lu par sa feuille — vérifié sur le classeur réel
  d'Aran-Q100 : 40 paramètres, contrôle sans erreur.

Par quoi reprendre : (1) **regarder la fenêtre** — rien n'a été vu à l'écran,
tout est mesuré au banc ; (2) **refaire les six captures**
(`captures_plugin.py`), celle dite « onglet 2 Sorties » montrant un onglet
disparu ; (3) mesurer « Lancer » **rempli** à 13 pt sur petite fenêtre — sept
groupes désormais ; (4) **instruire les six échecs du banc avec `--modele`**,
reproduits à l'identique sur le commit précédent : ils sont antérieurs à ce
chantier ; (5) installer le ZIP **0.9.0** dans le profil ISL et relancer le
calage Aran-Q100 (son classeur n'a pas de JSON : c'est le chemin de
compatibilité qui servira) ; (6) `pont_hecras.py autotest` sur le poste ;
(7) la [PR #4](https://github.com/CedricPerrin/Calage_apports/pull/4), toujours
bloquée par une CI sans exécuteur.

## Complément préparé, non intégré — 20 septembre 2026

La [PR #4](https://github.com/CedricPerrin/Calage_apports/pull/4) déplace aussi la
recherche initiale des interpréteurs dans une tâche QGIS : progression, annulation
entre sondes, cible figée et choix au retour du dialogue. Noyau et deux tests de
cible/recherche passent localement. Trois scénarios natifs sont ajoutés.
**Ce complément n’est pas dans main** : les nouveaux jobs [QGIS et noyau](https://github.com/CedricPerrin/Calage_apports/actions/runs/35511883676)
s’arrêtent avant attribution d’un exécuteur, sans étape exécutée. Leur cause n’est
pas exposée par le connecteur ; le navigateur disponible n’est pas connecté.
Le propriétaire GitHub doit rendre l’annotation accessible ou transmettre son texte.
Le mainteneur/Codex relance les tests, corrige si nécessaire, puis fusionne la PR.
La fusion est déjà autorisée ; aucun nouveau choix technique n’est demandé à
l’ingénieur. La recherche de main demeure synchrone tant que cette validation manque.

Point de reprise pour ouvrir une nouvelle conversation avec un contexte
minimal. L'état courant et les règles en vigueur restent dans `STATUT.txt` ;
ce fichier ne dit que **où on en est** et **par quoi reprendre**.

## Reprendre ici — 20 septembre 2026 : intégration des lots UX B/C

L’utilisateur demande la fusion de la PR #3 dans `main`. La recette se fait depuis ces sources, avec les preuves et responsables de `docs/UX_ISL.md`. L’exécution par lots autorise C9 et C16. Les effets du contrôle sont visibles ; création du venv, pip et vérification passent par `QgsTask`. La cible confirmée est figée et la préférence Python n’est publiée qu’après succès. Voir [implémentation, bancs et limites](docs/UX_ISL.md).

La recette automatisée est maintenant verte : noyau complet ; QGIS 3.44.7 / Qt 5.15.13, quatre tests du gestionnaire/cycle, quatre tests cible/worker et 299 contrôles du banc historique. Les phases pip sont simulées, le gestionnaire et les widgets sont réels. Dix correspondances ISL sont contrôlées en CI. Voir `docs/UX_ISL.md` pour le lien de preuve et la portée du harnais Linux (sonde PID POSIX, pas tasklist Windows).

Prochaine étape : recette sur le poste Windows ISL, installation réelle via son réseau, DPI/thèmes/lecteur d’écran et modèle représentatif. Aucun nouveau ZIP de diffusion avant cette recette ; aucun calcul métier ni archive 0.8.6 remplacé. Nouveaux fichiers : workflow `.github/workflows/ux-qgis.yml`, test `src/test_installation_qgis.py`, contrôle `tools/check_isl_identity.py` et contrat `docs/isl-identity-contract.json` ; banc historique rendu reproductible sous Linux.

## État précédent — 18 septembre 2026 (suite) : 0.8.6, la revue de qualité fusionnée

La branche `claude/ponytail-lycxeg` (revue de qualité de la 0.8.4, 17/09) est
fusionnée dans `main` — merge `e402072` — et l'archive refaite sous un nom
neuf, `calage_apports_0.8.6.zip` : la 0.8.5 était déjà sur GitHub, et une
archive dont le contenu change porte un autre nom. Aucune promesse ne change.

**Bancs :** `noyau.py` vert ici ; `pilote_hecras.py` s'arrête à l'import de
`ras-commander`, absent de ce clone ; `faire_zip.py` conforme, garde-fou vert ;
**banc QGIS toujours non rejoué**.

Par quoi reprendre : (1) **rejouer `test_plugin_qgis.py`** — 301 contrôles
attendus, dont trois de la revue et vingt-trois de la 0.8.5 jamais vus sous
QGIS ; (2) `pont_hecras.py autotest` sur le poste ; (3) installer le ZIP
**0.8.6** dans le profil ISL ; (4) le reste de la liste de la 0.8.5
ci-dessous — Night Mapping avec un Suivi rempli, captures, Accessibility
Insights, décisions C9 et C16 ; (5) les deux points que la revue laisse à
trancher (`STATUT.txt` § 6) : « HEC-RAS ouvert = refus » n'existe que dans le
plugin ; `suivi/` et les journaux sont partagés entre scénarios d'un même
dossier de sortie. La branche `claude/ponytail-lycxeg` peut être supprimée
sur GitHub : tout est dans `main`.

## État précédent — 18 septembre 2026 : 0.8.5, la relecture ergonomique livrée

La relecture du 17 septembre (`docs/ergonomie_2026-09-17.md`, grille du
dépôt `ergonomie`) validée par l'utilisateur, et ses correctifs — écrits
**sans QGIS**, depuis un clone Linux : le banc n'a pas tourné, le reste a
été mesuré autrement.

- **Thème sombre** : ruban, jauges, courbe et colonne Statut du Suivi
  passent par `interface.couleur()` — même table que les textes HTML ; le
  filet de la bannière suit. Ils gardaient les couleurs du clair sur Night
  Mapping (ardoise 2,3:1, rouge 1,8:1) : la recette du 11 avait mesuré ses
  scénarios sombres sur un projet **vide**.
- **Quatre questions Oui/Non** — pas trois : la relecture avait manqué
  « Chaîne de calage introuvable » — deviennent `confirmer()` : des verbes,
  le refus par défaut, Échap et croix compris.
- **Police** : les widgets peints dessinent en fraction de leur police et
  recalculent leur hauteur au `FontChange` ; noms et descriptions
  accessibles à chaque `actualiser()`.
- Teal sombre pour les textes, liens du fil conducteur au clavier,
  « fichier .prj » dans trois refus, boîtes du contrôle nommées comme le
  bouton, « (obligatoire) » au libellé du préfixe, `ONGLET_AIDE`, note HIG
  580 px, et `faire_zip.py` refuse un LISEZMOI qui cite une autre version.
- **Trouvé au passage** : `self.sizePolicy().Expanding` cassait sous PyQt6
  pur — forme qualifiée posée.

**Bancs : banc QGIS NON REJOUÉ** — 23 contrôles neufs, **301 attendus**.
À la place : `py_compile` des quatre `.py` touchés ; `faire_zip.py`
« archive conforme » ; garde-fou d'archive vert ; les trois widgets peints
dessinés hors écran sous PyQt6 6.11 (shim `qgis`) en clair et en sombre à
10 et 13 pt — couleurs remappées présentes, hauteurs qui suivent — et
`confirmer()` éprouvée (défaut, échappement, retour sans clic).

Par quoi reprendre : (1) **rejouer `test_plugin_qgis.py`** sous le Python
de QGIS — rien de la 0.8.5 n'a été vu tourner sous QGIS ; (2) regarder
l'onglet Suivi **rempli** en Night Mapping ; (3) refaire les six captures
(`captures_plugin.py`), qui datent de la 0.8.2 ; (4) installer le ZIP 0.8.5
dans le profil ISL ; (5) Accessibility Insights FastPass sur la fenêtre ;
(6) deux décisions laissées ouvertes — C9, dire au fil conducteur que le
bouton écrit dans la géométrie, et C16, un `QProgressDialog` sous
« Installer… » ; (7) la branche `claude/ponytail-lycxeg` — revue de
qualité de la 0.8.4, commit `0fd1b9a` du 17/09 — a été **fusionnée dans
`main` le 18 septembre** : voir la section suivante, et `STATUT.txt` § 6
pour les deux points qu'elle laisse à trancher.

## État précédent — 17 septembre 2026 : revue de qualité de la 0.8.4, fusionnée le 18

La 0.8.4 est commitée (`f4aaf6e`, `main`). Sur la branche
`claude/ponytail-lycxeg`, un passage `/simplify` : quatre relectures
(réutilisation, simplification, efficacité, profondeur du correctif), puis
les correctifs retenus. Aucune promesse de la 0.8.4 ne change ; `STATUT.txt`
§ 1 (entrée du 17/09, items 3, 5, 8 et 9) dit ce qui a bougé et ce qui a
été écarté.

- **`DialogueParametrage.classeur` est une propriété** : son setter
  rafraîchit le groupe « Excel des hydrogrammes objectifs » — trois
  affectations, un seul rafraîchissement.
- **Le Suivi ne relit le journal que s'il a changé** (un `stat` par tour) ;
  `noyau.dernier_journal` le retrouve, à côté de `lancer_calage` qui le nomme.
- **`_sans_tableau_des_temps`** coupe le compte rendu HEC-RAS à l'en-tête du
  tableau des temps ; plus de liste de mots d'échec.
- **`plan_fenetre_pleine` n'est passé qu'en reprise** ;
  `PiloteHecRas._duree_borne_h()` porte la borne et le banc l'éprouve.
- **Le recadencement des cibles dit `AVERTISSEMENT`** depuis la chaîne.

**À faire sur le poste** : rejouer `test_plugin_qgis.py` (QGIS) et
`pont_hecras.py autotest` (h5py). L'archive a été refaite en **0.8.6** à la
fusion dans `main`, le 18 septembre.
Deux points ouverts à trancher : la règle « HEC-RAS ouvert = refus » ne vit
que dans le plugin ; `suivi/`, `resultats_finaux/` et les journaux restent
partagés entre les scénarios d'un même dossier de sortie.

## État précédent — 14 septembre 2026 : 0.8.4 (commit `f4aaf6e`)

Six demandes utilisateur après un calage réel repris — Suhihandia, reprise à
SUH12 — et le constat qui les a fait naître : ce calage s'arrête au calcul de
référence, et rien de ce qui l'annonçait n'était visible à l'écran.

- **Le préfixe de scénario nomme l'Excel** : `donnees_calage_Q100.xlsx`
  (`noyau.nom_classeur`). Deux scénarios d'un même dossier de sortie ont deux
  classeurs, et composer l'un n'écrase plus l'autre. Préfixe vide = le nom
  d'avant. Aucune boîte « voulez-vous écraser ? » : un préfixe neuf est un
  fichier neuf — décision utilisateur.
- **Le préfixe passe à l'onglet 3**, seul dans son groupe et toujours actif,
  au-dessus du groupe « Excel des hydrogrammes objectifs » qui, lui, est
  **grisé** tant que rien n'est composé. « Reprendre un Excel… » reste actif :
  c'est la seule porte d'entrée vers un calage d'une autre session.
- **Les deux boutons reviennent côte à côte**, libellés raccourcis — ce qui
  rend la hauteur que l'empilement de la 0.8.2 coûtait sans ramener le
  débordement à 13 pt.
- **Les erreurs et avertissements remontent dans l'onglet Suivi**, encadré
  repliable sous la bannière, alimenté par le journal de lancement filtré.
- **HEC-RAS ouvert refuse le lancement**, un seul bouton « Ok ».
- **La ligne du calcul de référence nomme ce qu'elle met à zéro** — le
  comportement, lui, était déjà correct en reprise.
- **Les messages de HEC-RAS gardent la ligne qui explique**, non les quatre
  dernières, qui sont son tableau des temps (`_sans_tableau_des_temps` depuis
  la revue du 17/09). C'est
  ce qui empêchait de diagnostiquer l'arrêt de Suhihandia.
- **En reprise, la borne haute de la fenêtre reste celle du plan de
  référence** — mesuré sur le cas réel : 36 h au `.p01`, 32 h 06 au `.p20`
  dont la reprise repart. Défaut réel, mais pas la cause de l'arrêt.

**Bancs : banc QGIS 278 OK, aucun échec, sortie 0** (8 contrôles neufs) ;
`noyau.py`, `calage.py`, `suivi.py`, `criteres.py`, `pilote_hecras.py` et
`pont_hecras.py autotest` verts. La caractérisation de `calage.py` rend « la
trajectoire est celle de la référence » : la chaîne hydraulique est inchangée.

Par quoi reprendre : (1) **relancer le calage repris de Suhihandia avec la
0.8.4**, et lire l'encadré « Erreurs et avertissements » de l'onglet Suivi —
il dira ce que HEC-RAS refuse, ce que l'ancien diagnostic cachait derrière son
tableau des temps ; (2) voir les changements à l'écran dans QGIS ;
(3) installer le ZIP 0.8.4 dans le profil ISL ; (4) **commit** — fait,
`f4aaf6e` sur `main`.

## État précédent — 13 septembre 2026 : 0.8.3 commitée et poussée

Deux demandes utilisateur, la même scène : un calage mené à bout, le nombre
d'essais changé pour un apport, et l'on relance.

- **Le lancement demande par où reprendre.** `_confirmer_reprise()` nomme les
  apports **conservés** (déjà calés en amont, plans d'étape non retouchés) et
  les apports **perdus** (refaits à partir du départ), et propose le premier
  que le calage précédent n'a pas validé. Le calcul est une fonction pure,
  `plan_de_reprise()` — c'est elle que le banc éprouve. La question ne se pose
  que s'il y a quelque chose à perdre ; aucun bouton cliqué vaut *Annuler*.
- **L'onglet Suivi garde le calage précédent.** `Suivi.__init__` renomme
  `avancement.json` en `avancement_precedent.json` au lieu de l'écraser (un
  seul niveau d'historique). L'affichage reprend les apports validés que le
  calage en cours ne traite pas, statut **« repris »** posé par l'affichage —
  suivi.py n'en connaît que quatre —, teinte ardoise, hydrogrammes tracés
  derrière en tiret-point. Ils n'entrent ni dans `en_cours`, ni dans les
  jauges, ni dans les comptes.

**Bancs : suivi.py vert (2 contrôles neufs) ; banc QGIS 270 OK, aucun échec,
sortie 0** (12 contrôles neufs). ZIP 0.8.3 conforme et installé dans le profil
ISL, 21 fichiers — QGIS ouvert, recharger le plugin.

Commit `164bbf5` sur `main`, poussé ; l'arbre est propre.

Par quoi reprendre : (1) voir la boîte de reprise à l'écran, sur un vrai
calage relancé — le banc ne clique aucun bouton ; (2) les points restés
ouverts de la 0.8.2 (recette
Accessibility Insights / Load QSS, élision de la barre à 13 pt, diagnostic de
`_charger_couches_modele` pour rejouer `--modele`).

## État précédent — 0.8.2

Quatre changements d'ergonomie issus de la veille, tous natifs QGIS :
- trois aides dépliables deviennent des `QgsCollapsibleGroupBox` (état
  replié mémorisé par QGIS, objectName obligatoire pour la clé) ;
- toutes les boîtes d'information deviennent un `QgsMessageBar` dans la
  fenêtre (`_signaler`) ; seules décisions et erreurs interrompent encore ;
  diagnostic et installation écrivent leur détail sous le bouton ;
- `QgsGui.enableAutoGeometryRestore` dans `PluginCalage.composer()`, pas
  dans le constructeur (banc et captures exigent une géométrie fixe) ;
- **débordement de l'onglet Objectifs à 13 pt corrigé**, deux causes : la
  rangée de deux boutons (703 px, désormais empilés) et le tableau des
  cibles (désormais dans son propre `QScrollArea`). 773 px → 514 px.

**Banc : 258 contrôles, aucun échec, sortie 0.** ZIP 0.8.2 conforme et
installé dans le profil ISL ; captures refaites. Reste : commit, et la
recette Accessibility Insights / Load QSS proposée par la veille.

## État précédent — 0.8.1

Sur la branche `ergonomie`, arbre non propre. Fait et vérifié :
- onglet **« Aide et configuration »** ; plancher de largeur borné à 800 px
  (`LARGEUR_PLANCHER_MAX`), barre élidée sans défilement ;
- **relecture automatique des cibles** (onglets 3 et 4) quand l'Excel a
  changé sur disque : `_relire_cibles_si_modifiees()`, au changement
  d'onglet et au retour dans QGIS ; sans reprendre les réglages du classeur ;
- deux messages citaient l'ancien bouton « Composer et contrôler » ;
- banc QGIS **250 OK, 1 échec préexistant** (13 pt / Objectifs, débordement
  de 37 px — identique sur les sources 0.8.0, voir STATUT § 6) ;
- `calage_apports_0.8.1.zip` reconstruit et **installé dans le profil ISL**
  (QGIS ouvert : recharger le plugin) ; six captures refaites ;
- STATUT.txt, LISEZMOI, README, metadata, et `0-Ergonomie/retours/
  CALAGE_APPORTS.md` complétés.

Par quoi reprendre : (1) regarder l'élision de la barre d'onglets à 13 pt
dans une fenêtre de 800 px, à l'écran ; (2) faire remonter le diagnostic de
`_charger_couches_modele` dans le banc, puis rejouer `--modele` ;
(3) commit. Le point 2 de la 0.8.1 — widget trop large de l'onglet 3 — est
**réglé** en 0.8.2.

## Reprendre ici — 11 septembre 2026

La refonte **0.8.0** est sur la branche **`ergonomie`**, créée depuis
`bfff3fe`. Au contrôle initial, `main`, `origin/main` et les sources locales
étaient identiques, avec un arbre propre ; l'archive 0.7.24 correspondait
à ses sources. L'ancien état « quatre commits non poussés » était périmé.

La version **0.8.0** est installée et ouverte dans le profil QGIS **ISL**.
Les **21 fichiers installés** sont identiques à `calage_apports_0.8.0.zip` ;
les **20 fichiers sources** du ZIP sont identiques au dépôt, et le dernier
est le manifeste de provenance généré. Aucun bytecode n'est livré.

Le parcours conserve Modèle → Sorties → Objectifs → Lancer → Suivi, avec
Aide et le contrôle permanent en bas. Les détails secondaires se replient,
les textes suivent le thème et la police, et les étapes sont accessibles
par boutons, liens, F1 et Alt+flèches. Entrée ne déclenche plus les commandes
même si un bouton a le focus ; Espace reste disponible.

Validation : **248 contrôles Qt réussis, code de sortie 0**, sans modèle réel ;
**30 scénarios visuels** dans QGIS 3.44.8, dont 800 × 620, texte à 13 points,
Night Mapping et écran réel à 150 %. Trois défauts injectés sur une copie
isolée sont refusés par le garde-fou d'archive, puis la copie propre est
acceptée. Les six captures du README sont à jour. La chaîne hydraulique et
`noyau.py` n'ont pas été modifiés ; les 15 bancs de référence ont réussi.

Voir [les décisions et sources](docs/ergonomie_2026-09-11.md) et
[les mesures d'affichage](docs/ergonomie_2026-09-11-mesures.json).

**Suite :** relire la branche avant fusion. Un prochain calage réel permettra
de compléter la recette de la version 0.8.0 ; aucun calcul long ni écriture
dans un modèle de travail n'a été lancé pour cette refonte. Les chantiers
hydrauliques historiques ci-dessous restent hors du périmètre ergonomique.

## Historique technique du 9 septembre 2026

Les relevés et pistes qui suivent décrivent cette date. L'installation,
la recette graphique et le renouvellement des captures ont depuis été
réalisés pour la 0.8.0, comme indiqué ci-dessus.

### ✅ ARDANAVY Q20 V3 — TERMINÉ ET CONFORME

Lancé le 9 à 08 h 50 avec la **0.7.23**, conclu à **22 h 35**. **6 apports
sur 6**, 11 calculs, 13 h 44. Plan final **p12**. Livrables écrits dans
`resultats_finaux\` (15 fichiers). `alertes_chaine` vide.

| apport | essais | volume | pointe | forme | Δt appliqué |
|---|---:|---:|---:|---:|---:|
| ARD06 | 2 | 100,0 % | 100,7 % | 99,7 % | −1,6 h |
| ARD07 | 2 | 100,7 % | 98,3 % | 99,9 % | −0,8 h |
| ARD08 | 2 | 100,6 % | 100,3 % | 100,0 % | −1,7 h |
| ARD09 | 1 | 98,2 % | 101,7 % | 99,0 % | −1,6 h |
| ARD10 | 1 | 99,9 % | 99,3 % | 100,0 % | −0,5 h |
| ARD11 | 2 | 100,3 % | 99,3 % | 99,3 % | +0,1 h |

Écart maximal 1,9 % en volume, 1,7 % en pointe. Bilan de masse **0,015 %**
pour un seuil à 5 %.

**Cohérence du décalage : aucune alerte.** Étendue 1,8 h pour un seuil de
2,3 h ; pic du modèle +1,28 h par section, pic des cibles +1,00 h. Mesure
identique à celle du Q100 de ce modèle.

**Deux réserves de périmètre**, non bloquantes, dans `synthese.md` : une
fenêtre qui retient 72 % du volume cible (106,7 % sur toute la série) et une
autre 76 % (111,7 %). Règle en `STATUT.txt` § 2.2 bis — ce qui est hors
fenêtre n'est pas jugé et ne peut pas l'être, un apport ne sachant qu'ajouter
du débit.

**ARD11 a demandé deux essais pour une raison qui mérite d'être connue** :
sa section porte DEUX pics quasi égaux à l'essai 1 — 145,15 m³/s à 14,40 h et
142,87 à 16,10 h, soit 1,6 % d'écart. L'appariement par le pic a pris le
mauvais, rendu un Δt diagnostic de −1,60 h contre +0,10 appliqué, et annoncé
82,7 % de volume et 86,9 % de forme. Le Q100 avait donné 82,8 / 102,9 au même
endroit, et s'était redressé de la même façon à l'essai 2. Ce n'est donc ni
un défaut neuf ni un effet du correctif du 9.

**L'identifiabilité chute vers l'aval**, et c'est à porter au client :
l'apport pèse 56 % de la pointe à ARD06, 36 % à ARD07, 27 % à ARD08, 12 % à
ARD09, 8 % à ARD10, 8,7 % à ARD11. À 8 %, l'hydrogramme retenu peut
s'écarter de ~62 % du véritable sans que la section cesse d'être conforme
(règle en `STATUT.txt` § 2.5). La réserve automatique ne se lève qu'en
dessous de 5 %, donc aucune n'a été émise. **Sur ces trois sections,
l'hydrogramme d'apport livré est une valeur de commande, pas une estimation
hydrologique.**

**Deux lancements ont échoué avant celui-ci, le même jour :**

1. **08 h 46** — le calcul de référence est sorti en échec après 201 s. Cause :
   le **prétraitement 2D était périmé**, la composition de 08 h 40 ayant
   réécrit `Ardanavy.g03` dont le `.hdf` datait de trois jours. La chaîne
   l'avait annoncé, ligne 72 de son propre journal. Ce run raté a régénéré le
   `.hdf` — c'est ce qui a permis au suivant d'aboutir.
2. **HEC-RAS était ouvert** pendant les deux. La 0.7.24 pose désormais la
   question au lancement.

### Ce que la journée du 9 a donné

**Un défaut de verdict trouvé en production, corrigé, et quatre demandes
d'ergonomie.**

| | |
|---|---|
| **LA FENÊTRE JUGÉE EST EN TEMPS DE SIMULATION, et le diagnostic la lisait sur la base de temps de la cible.** Δt de +2,60 h sur une cible culminant à 0,50 h : le pic de la cible tombait hors fenêtre, une section calée à 0,1 % près était annoncée à **350 % de pointe et 370 % de volume**, refusée après trois essais et sept heures. Onze apports non traités | `STATUT.txt` § 2.2, commit `0302ccd` |
| **Un décalage plus long que la fenêtre qu'il décale devient BLOQUANT** — il n'était refusé que par l'effet du défaut ci-dessus | idem |
| **Décision : le calage vise le volume, la pointe et la forme. Pas l'heure du pic.** Le volume injecté n'est pas un levier (0,03 % d'écart de Δt = 0 à −3 h) et le prendre pour objectif serait dégénéré : son minimum est zéro | `STATUT.txt` § 2.1 |
| **Ce n'était pas une régression** — `decalage_minimisant_ecart` et `_temps_du_pic` sont mot pour mot ceux du 31/08, et cette chaîne rejouée rend le même −1,60 h | idem |
| **0.7.24 : les onglets 2 et 3 s'inversent**, « Contrôle paramétrage » quitte les onglets pour le bas de la fenêtre — vert quand c'est le moment, gris sinon —, l'onglet « Objectifs » chiffre pointe, heure du pic et volume de chaque cible, et HEC-RAS ouvert fait poser une question au lancement | commit `3cac4f8` |
| **L'analyse « jacobien triangulaire / calage simultané » est retirée du dépôt** — demande utilisateur. `docs/idees_V2_plugin.md` ne garde que ses deux idées sans rapport. L'historique git la porte toujours | commit `349d503` |

### Bancs — ce qui a été rejoué le 9, et ce qui ne l'a pas été

**Verts, depuis le poste :** `calage` (référence **regelée**), `criteres`
(section 7 quinquies, neuf contrôles neufs), `noyau` (section 12, quatre
contrôles neufs), `suivi`, `livrables`, `geometrie`, `controle_donnees`,
`elaguer_projet`, `pilote_hecras`, `pont_hecras`, `style_classeur`,
`creer_template`, `verification_environnement`, `faire_zip`,
`essai_garde_fou_archive`.

**`CALAGE_PYTHON` n'est plus posée sur ce poste, et ce n'est pas un obstacle :**
`D:\1-Python\.venv\Scripts\python.exe` porte les treize paquets, geopandas et
h5py compris. C'est lui qui a fait tourner les quinze bancs.

**NON REJOUÉ : `test_plugin_qgis.py`** — douze contrôles neufs pour la 0.7.24,
et il exige QGIS.

### Ce que la journée du 8 a donné

**Deux décisions d'hydraulicien, et un onglet 1 remanié.** Le plugin passe en
**0.7.19** — non réinstallé, non vu sous QGIS.

| | |
|---|---|
| **Il n'y a pas de boucle hydraulique** — confirmé. L'hypothèse d'ordre total tient. Elle est désormais écrite **comme une hypothèse du modèle, que la chaîne ne vérifie pas** : aide du plugin, note § 1.2 et « Trois questions bloquantes », README | `STATUT.txt` § 6, À FOURNIR |
| **Le verdict de volume reste sur la fenêtre** — « le concept de fenêtre a été fait pour ça ». Rien ne change dans le code ; l'aide et la note l'énoncent, la question d'élargir la fenêtre est close | `STATUT.txt` § 6, À TRANCHER |
| **« Écrire, composer et contrôler » ferme l'onglet 1**, dans un encadré « Mise à jour du modèle » — il était permanent en bas de la fenêtre, visible depuis six onglets dont cinq n'en font rien | |
| **L'encadré « Écriture dans la géométrie » descend dans l'aide** — il ne portait aucune commande, et se lisait pourtant comme une étape. Son compte rendu ouvre maintenant la boîte de composition, d'où il est enfin visible | |
| **« Axe hydraulique » devient « Profil en long »**, et remonte sous le plan | |
| **L'aide perd « Sur un autre poste »** — elle ne disait rien de plus que « Première utilisation » | |
| **Le garde-fou d'archive a mordu pour de vrai** — quatre noms de cas réels dormaient dans des commentaires de la chaîne embarquée, invisibles depuis le clone Linux du 7, qui n'avait pas `.affaires`. La mesure reste, le nom renvoie à `STATUT.txt` § 5. `faire_zip` rend de nouveau « archive conforme », le garde-fou « TOUT PASSE » | `STATUT.txt` § 1 |
| **L'archive porte la 0.7.19**, reconstruite sous Windows — les vingt fichiers sont donc en CRLF | |
| **La note passe en V16** — `contenu.py` § 1.2, § 1.4 et le chapitre du plugin ; `.docx` reconstruit, 8 911 mots. **Le `.pdf` reste en V15** : Word se fige dans son export sur ce poste, et pas à cause du document — la note d'avant, sortie de git, se fige pareil | `STATUT.txt` § 6 |
| **Les six captures sont refaites, et par un script** — `src/captures_plugin.py`, avec un projet de démonstration et les chemins du poste mis en scène | `STATUT.txt` § 1 |
| **Deux défauts d'affichage trouvés PAR les captures** — le libellé du bouton coupé à mi-hauteur dans une fenêtre trop courte, et une phrase à deux lignes dont la seconde sortait rognée. Le banc ne les voit pas : il n'éprouve pas l'apparence | `STATUT.txt` § 1 |
| **Le banc du plugin rejoué : 153 contrôles, 0 échec**, sur une copie réduite d'un modèle réel (113 Mo au lieu de 60 Go). Sept contrôles neufs pour la 0.7.19, plus trois pour la branche « poste neuf » du diagnostic | `STATUT.txt` § 1 |
| **Deux défauts du banc de plus**, même motif que les huit précédents — il suppose le monde de son auteur : le mannequin de `QMessageBox` ignorait quatre méthodes que seule la branche « pas d'interpréteur » appelle, et un appariement impossible était compté comme quatre échecs au lieu d'un diagnostic sur le modèle | `STATUT.txt` § 1 |
| **L'interpréteur HEC-RAS posé par le bouton « Installer… »**, depuis QGIS, sur un poste qui n'en avait pas — le point ouvert depuis le 30/08 est levé | `STATUT.txt` § 1 |

### La 0.7.22 — remaniement d'ergonomie

| | |
|---|---|
| **L'onglet 1 suit l'ordre des gestes** : projet, plan, couches, profil en long, fenêtre | `STATUT.txt` § 1 |
| **« Contrôle du paramétrage » passe à l'onglet 2**, après la précision attendue — troisième déménagement, et le dernier a une raison qui tient | |
| **L'élagage devient une case à cocher**, décidée avant le calage et appliquée par la chaîne à la fin. L'encadré dit « Les plans intermédiaires seront CONSERVÉS / SUPPRIMÉS », le mot en rouge dans les deux sens | |
| **Le préfixe de scénario est obligatoire** — c'est ce qui empêche la seule perte de données que la chaîne sache provoquer | |
| « Relire un hydrogramme » quitte la fenêtre ; trois passe-plats de `noyau.py` partent avec lui | |
| **La console noire a disparu pour de bon** : le calage part par `pythonw.exe`, binaire graphique auquel Windows n'alloue jamais de console. Le correctif précédent — console réduite — ne valait que pour le processus créé, pas pour celui que le relais crée | |
| Banc du plugin : **128 contrôles, 0 échec** | |

### La 0.7.21 — l'action passe à l'onglet 4

| | |
|---|---|
| **« Écrire, composer et contrôler » quitte l'onglet 1 pour l'onglet 4**, dans un encadré **« Contrôle du paramétrage »** qui précède « Calage ». Ce qu'il produit — paquet, classeur, compte rendu — se lit là ; le composer ailleurs obligeait à revenir en arrière. On ne lance plus rien sans être passé devant le compte rendu | `STATUT.txt` § 1 |
| Le nom change avec la place : « Mise à jour du modèle » annonçait l'effet de bord, pas le geste qu'on cherche avant de lancer | |
| Prix assumé : recomposer au fil de l'ajustement des couches fait l'aller-retour 1 → 4 | |

### La 0.7.20, dans la foulée

| | |
|---|---|
| **Les titres d'étape passent au souligné** — `Q100_sans_apport`, `Q100_Apport_A1`, `Q100_avec_apports`. **Casse la reprise d'un calage antérieur** : ses étapes portent l'ancienne écriture et ne seront plus reconnues | `STATUT.txt` § 1 |
| **Les plans d'étape s'élaguent, sur demande** — encadré « Ménage du modèle HEC-RAS » à l'onglet 3. Simulation d'abord, confirmation ensuite, et refus si le calage n'a pas conclu. Douze contrôles au banc | `STATUT.txt` § 1 |
| **Le suivi montre les sections déjà calées**, en vert pointillé derrière la paire courante — seules les validées | `STATUT.txt` § 1 |
| **Le thème sombre était cassé, et personne ne l'avait vu** : cinq fonds pris à `alternate-base` (quasi blanc sous Night Mapping), et la piste des jauges jamais dessinée — `QColor` lit `#AARRGGBB`, pas `#RRGGBBAA`. Trois défauts qu'aucun banc n'aurait pris : il a fallu **regarder** | `STATUT.txt` § 1 |
| **Deux défauts du banc de plus** — le mannequin de `QMessageBox`, et un appariement impossible compté comme quatre échecs | `STATUT.txt` § 1 |
| Banc du plugin : **118 contrôles sans modèle, 153 avec**, 0 échec | |

### Ce que la journée du 7 a donné

| | |
|---|---|
| **Le KGE, alpha et beta sont retirés du code** — la figure de convergence des livrables finaux traçait beta sous « Volume atteint (% de la cible) », celle du suivi sortait vide | `STATUT.txt` § 1 et § 2, VOLUME |
| **`tolerance_beta` s'appelle `tolerance_volume`** ; la référence de caractérisation est regelée, identique à l'ancienne privée des trois clés | |
| **L'apport peu identifiable est une réserve non bloquante du Diagnostic** — colonne « Alertes » du classeur, note de synthèse, suivi ; aucun verdict ne bouge | `STATUT.txt` § 2, « L'APPORT EST-IL IDENTIFIABLE ? » |
| **Les deux comptes rendus de contrôle sont une seule boîte** — le recontrôle d'un classeur avait perdu sa poignée | `STATUT.txt` § 6 |
| **Deux bancs passent désormais depuis un clone Linux** — `noyau` (disposition d'un venv) et le garde-fou d'archive (chemins POSIX, qu'il ne voyait pas) | |
| **La note se reconstruit sans qu'on lui porte ses deux figures d'origine** — elles sont lues dans le gabarit | |
| **Trois affirmations de `STATUT.txt` corrigées** : le PDF n'était pas en retard (Version 15), `reprises_max` n'est pas « inerte » mais retiré, l'ordre total est en § 1.2 de la note | |
| Lecture complète du dépôt, 54 fichiers, doc et code | |

### Ce que la journée du 6 a donné

| | |
|---|---|
| **La suite du plugin passe de bout en bout** — 152 annoncés, 172 obtenus | `STATUT.txt` § 1 |
| **Sept défauts du banc**, tous « il suppose le monde de son auteur » | `STATUT.txt` § 1 |
| **Lot 5 d'`AUDIT.md`** — mené le **5 au soir** : `caler()` 699 → 622 lignes, 3ᵉ extraction écartée sur mesure | `AUDIT.md` § P1-4 |
| **`AUDIT.md` est clos** — seul P2-10 reste, et l'audit dit que ce n'est pas un lot | |
| **Les correctifs d'ergonomie**, 0.7.1 à 0.7.14 (la note s'arrête à 0.7.12 : les deux dernières viennent d'une demande directe) | `docs/ergonomie_2026-09-06.md` |
| Le bouton « Installer… » **éprouvé depuis QGIS**, ses deux chemins | `STATUT.txt` § 1 |
| La note méthodologique **reconstruite** — sa table d'onglets datait d'avant la 0.7.0 | |

### Ce qui reste, et rien d'autre

0. **Relire les livrables d'ARDANAVY Q20 V3** — `resultats_finaux\`, à
   l'œil : `synthese.md`, `tableaux_calage.xlsx`, le profil en long, les six
   comparaisons. Le calage est conforme ; ce sont ses SORTIES qui n'ont pas
   encore été regardées. Pas de figure de convergence pour ARD09 et ARD10 :
   un seul essai, rien à tracer.
1. **Installer la 0.7.24 et rejouer `test_plugin_qgis.py`** — Extensions →
   Installer depuis un ZIP, `calage_apports_0.7.24.zip`. **Pas pendant un
   calage.** Douze contrôles neufs, et ils exigent QGIS. Sans cela le poste
   garde la 0.7.23 : elle porte le correctif de la fenêtre, mais pas l'ordre
   des onglets, ni le bouton du bas, ni le tableau des cibles, ni la question
   sur HEC-RAS ouvert.
2. **Refaire les captures du README** — `python src/captures_plugin.py` sous
   l'interpréteur de QGIS. Elles datent de la 0.7.19 et montrent l'ancien
   ordre des onglets ; le README le dit désormais, ce qui ferme le risque de
   les croire à jour, pas celui de les laisser fausses.
3. **Le `.pdf` de la note, à réexporter à la main** — ouvrir le `.docx`
   (V17) dans Word, *Enregistrer sous > PDF*, et lui remettre une table des
   matières au passage : la reconstruction la perd. Quatre tentatives
   d'export piloté ont échoué, sans que le document y soit pour quelque
   chose. **La note ne parle encore ni du correctif de la fenêtre ni de la
   0.7.24** — `contenu.py` est à reprendre avant l'export.
4. **Regarder la fenêtre**, et cette fois il y a de quoi : la 0.7.24 déplace
   deux onglets et sort un bouton des onglets, sans qu'aucun œil ne l'ait vu
   sous QGIS.
   **À regarder en priorité : les fenêtres étroites.** La zone défilante de
   chaque onglet comprime son contenu au lieu de faire apparaître une barre,
   et c'est le dernier encadré qui encaisse — le plancher posé sur le bouton
   principal ne protège que lui, et le nouveau tableau des cibles est
   justement le dernier encadré de son onglet (il porte son propre plancher,
   calculé sur le nombre de lignes — à vérifier à l'œil).
   **Entrée ne fait toujours rien**, nulle part — prix assumé du désarmement
   du geste irréversible.
5. **Le suivi pendant un vrai calage.** L'état du calage précédent qui ne se
   peint plus, « mort au démarrage » distingué de « pas encore parti », le
   fil qui dit « calage lancé », la question posée si l'on recompose pendant
   qu'un calcul tourne : tout cela est éprouvé sur des états **fabriqués**,
   jamais sur un calage qui tourne. Y regarder aussi la **figure de
   convergence** corrigée, dans `suivi/` et dans `resultats_finaux/`.
6. **Trois garde-fous jamais rencontrés en réel** — volume plancher, apport
   refusé, modèle incohérent. Seul le banc les couvre.

### Le poste de travail, pour y revenir

`venv-hecras` monté, `CALAGE_PYTHON` figé au niveau utilisateur,
`.affaires` créé depuis l'exemple. `QGIS_PREFIX_PATH` **n'est plus à
poser** : le banc le déduit de l'interpréteur qui tourne. Le modèle
d'essai est le plan **TEST** de `Muncie` (`p02`/`g02`), auquel deux
`BC Line` et deux `Reference Line` ont été ajoutées — la seconde section
en **aval** de la première, sans quoi le plugin refuse à juste titre.

### Deux questions déjà tranchées, pour ne pas les rouvrir

- **Le repli cassé des pentes n'a jamais été emprunté** — les journaux des trois
  calages ne portent pas `pente : deduction impossible`. Aucun livrable à
  reprendre. Le défaut était **latent**, et il est corrigé.
- **La réserve de périmètre du volume énonce un périmètre, elle ne dénonce pas
  un défaut** : elle se lève aussi sur une mini-crue exclue à bon droit, et
  c'est assumé (les séparer demanderait un seuil non mesuré).

---

## Reprendre depuis GitHub, sans le poste de travail

Le dépôt porte le code, `STATUT.txt`, ce fichier, la note et le template.
**L'historique des conversations ne voyage pas** — il vit dans
`~/.claude/projects\…` sur le poste. Ces deux fichiers le remplacent.

**Par quoi commencer :** la section « Reprendre ici » ci-dessus, puis
`STATUT.txt` § 1, § 2.2 bis, § 2.2 ter, § 5.3 ter et § 5.5.

**Installer :** `python -m pip install -r requirements-dev.txt`

**Ce qui ne sera PAS disponible hors du poste**, et qu'il ne faut pas chercher
à contourner :

| | |
|---|---|
| le partage réseau des modèles | ni suivi de calage, ni lecture de journal, ni relecture de HDF |
| HEC-RAS, `ras-commander`, `h5py` | aucun calage ne peut être lancé ni relu |
| QGIS | `test_plugin_qgis.py` exige le Python de QGIS |
| Word | l'export PDF de la note passe par lui ; le `.docx`, lui, se reconstruit |
| `.affaires` | ignoré par git — ce sont des noms de clients |

Sur `.affaires` : sans lui, `essai_garde_fou_archive.py` éprouve quand même le
contrôle des noms, **sur un mot qu'il fabrique**, et dit que la liste reste à
fournir. Le garde-fou n'est donc pas muet — mais il ne surveille rien de réel.
Avant de committer depuis un clone neuf, se rappeler qu'un nom de client
passerait.

## Les sessions passées

Elles vivaient ici, section par section — trente et un récits, plus de deux
mille lignes, dont ce fichier disait lui-même qu'ils étaient « conservés comme
récit, **pas comme référence** ». Ils sont retirés : `git log` les porte, et
`STATUT.txt` porte ce qui en est resté vrai.
