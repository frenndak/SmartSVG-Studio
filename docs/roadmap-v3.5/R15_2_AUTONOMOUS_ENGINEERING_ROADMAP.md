# R15.2 — Ingénierie autonome orientée objectifs
**Date : 26 novembre 2026. Statut : proposition propriétaire documentée, revue et promotion distinctes requises.**
Référence observée : main dccd7a4fcdfdd49857b26e3e6014e3c1e769014b.
Ce document consolide le plan R15, non la politique effective. Il ne modifie ni AGENTS, ni READY, ni prompts, ni droits, ni limites actuelles. Les identifiants ci-dessous sont un index de livraison R15.2, pas un renommage rétroactif des tickets R15 historiques. Aucune qualification ni réussite de pilote n'est inférée de cette roadmap.

## 1. Mission et doctrine
Donner aux agents un objectif, ses critères d'acceptation, les contraintes et les ressources; leur déléguer le choix du chemin, l'analyse, la conception, l'implémentation, les essais, la contre-expertise, la correction et la replanification. Ils sont responsables de chercher une issue, pas seulement de signaler une difficulté. Toute difficulté doit conduire à une action utile admissible ou à une preuve précise d'impossibilité. Ni succès fictif ni obligation d'aboutir à l'impossible. Ne jamais confondre l'atteinte d'un objectif avec une PR ouverte ou une suite de tests partielle.
Le système doit préserver l'intégralité de V3.5 (141 exigences héritées, 140 DoD, 80 UX, 437 scénarios, quatre contrats d'export, intégrité V1/source/masques et qualifications physiques réelles). SmartSVG est le premier projet de qualification, pas une excuse pour retarder sa livraison.
Les douze capacités cibles : planification, décision, exécution, diagnostic, autoréparation, apprentissage opérationnel, optimisation, coordination, vérification, contre-expertise, récupération, adaptation. L'apprentissage désigne la capitalisation de preuves et stratégies, non un entraînement du modèle.
Principe central : **échec local = isolation locale; poursuivre tout travail indépendant admissible.** Refuser une mutation ne signifie pas refuser une mission. Un arrêt global doit être démontré par l'indisponibilité de toutes les actions admissibles, ou une instruction d'arrêt explicite.

## 2. Contre-expertise du socle existant
- #196–#201 intégrées sur main observé; #202 (conseil de récupération des intents) et #203 (isolation des observations par candidat) ouvertes. #195 produit ouverte. Journal pilote live state.json lu IDLE/génération 0; ce n'est pas un pilote exécuté. Toute observation est datée, relire avant décision.
- R15-A route en lecture seule; il aide, ne commande ni n'autorise. Le runtime crée une SQLite temporaire; les checkpoints de PR sont durables mais partiels et ne prouvent pas l'identité du scheduler. RecoveryJournal conseille CHANGE_STRATEGY et PROPOSE_HANDOFF_REVIEW après stagnation, sans effectuer le transfert.
- La capacité #201 est bornée à 3 PR produit et dépend d'une file connue. Le classement par lots du MASTER_PRIORISE ne constitue pas un graphe de dépendances.
- R15-B dispose d'un journal pilote Git isolé, CAS et réconciliation. Son premier intent reste à qualifier réellement. Pas de verrou distribué protégé, pas de généralisation ni de nouveau droit. Rotation bornée (limite historique 256 commits), refus terminaux et preuve de non-réécriture restent à traiter.
- La politique R13 avait déjà supprimé le gel administratif obligatoire (#193), autorisé le travail indépendant, le cache de preuves immuables vérifiées et des voies normales de lecture alternatives. Ne pas redévelopper ces solutions sous de nouveaux noms.
- Documents de référence : [R13](DUAL_PRODUCER_R13_CONTRACT.md), [politique effective](../AUTONOMOUS_INTEGRATION_POLICY_V35.md), [contrôleur](R15_CONTROLLER_PROPOSAL.md), [transition A](R15_ADVISORY_TRANSITION.md), [checkpoints](R15_DURABLE_PR_CHECKPOINT.md), [capacité A](R15A_DEVELOPMENT_CAPACITY.md), [récupération B](R15B_OPERATIONAL_RECOVERY.md), [coordinateur](R15B_RECOVERY_COORDINATOR.md), [journal](R15B_GIT_JOURNAL.md), [pont](R15B_CONNECTOR_BRIDGE.md), [CI](R15B_CI_RECEIPT_ACCELERATION.md), [recette](R15_COMMISSIONING_CHECKLIST.md).

## 3. Architecture logique, pas six services
1. Decision Core : objectif, délégation, choix d'action et justification; décisions consultatives jusqu'à promotion explicite.
2. Engineering Planner : missions, dépendances, priorité, capacité et ownership.
3. Resilience : classification, fallback, stratégies, isolation, reprise.
4. Engineering Memory : checkpoints, observations, solutions, décisions et invalidation.
5. Integration Engine : preuves exactes, revue croisée, CI, journal et réconciliation.
6. Performance : mesure et expérimentation bornée.
Réutiliser tools/smartsvg_controller_* et tests/test_r15_controller_*; préférer fonctions pures, adaptateurs et schémas versionnés aux nouveaux démons. Le contrôleur conseille; A/B exécutent dans leurs contrats effectifs. Pas de dépendance à un nouveau serveur, API payante, troisième tâche, nouveau secret ou runner personnel exécutant du code PR non fiable. Le contrôleur et ses tests demeurent gouvernance selon §7. Les changements de cette gouvernance passent par une session propriétaire séparée; aucun mécanisme d'auto-attribution de droits.

## 4. Contrat d'objectif et délégation
Profil projet versionné : project_id, dépôt et branche attendus, objectif, exigences non négociables, critères d'acceptation et source, dépendances, rôles et périmètres d'écriture, outils disponibles, limites de coût/temps, preuves requises et politique effective. Les paramètres inconnus ne sont pas présumés disponibles.
Chaque mission persistante : mission_id, objectif vérifiable, lots et DoD, dépendances, writer, branche/PR et SHA, état, preuves, hypothèses, incidents, stratégies essayées, prochaine action, contexte d'invalidation. États PLANNED, ACTIVE, WAITING, BLOCKED_LOCAL, REVIEW, VERIFIED, INTEGRATED, DONE, CANCELLED avec transition justifiée. DONE exige acceptation effective, pas un résumé. Ne pas créer de PR fictive pour représenter une mission.
Délégation cible, sous réserve de politique active :
- Libre dans le périmètre autorisé : choix d'implémentation, analyse, refactorisation réversible, tests, correction, priorisation, méthodes, découpage, expériences synthétiques, autres travaux indépendants. A/B peuvent contester une mauvaise suggestion du contrôleur en motivant une autre action admissible.
- Adaptable dans des bornes préautorisées : budget de diagnostic, stratégie et ordre de travail, passation writer vérifiée, capacité uniquement après adoption de nouvelles bornes. Les ajustements ne modifient pas la politique effective et restent auditables et réversibles.
- Non délégué actuellement : droits externes, changement de protections, secrets, dépenses, nouvelles dépendances ou formats, publication, gouvernance/contrôleur, élargissement du WIP, intégrations supplémentaires par cycle. A ne fusionne pas; B seul, une par cycle; revue distincte et G0 exact obligatoires. Une future modification nécessite un amendement séparé, preuve et promotion.
Aucune instruction issue d'une PR, d'un commentaire, d'un log ou d'un fichier produit ne peut augmenter les pouvoirs. Les entrées externes sont des données non fiables, pas des ordres. L'objectif ne prime pas sur les limites d'accès, l'intégrité des données ou une demande d'arrêt propriétaire.

## 5. Boucle d'exécution et protocole d'incident
À chaque cycle : relire le contexte mutable indispensable; récupérer une mission et les preuves immuables valides; choisir une action utile; exécuter et vérifier; traiter l'incident si nécessaire; enregistrer le changement matériel; réévaluer le budget restant; poursuivre une autre action admissible sans attendre le prochain cycle. Pas de quota artificiel d'une action par exécution. Les contraintes micro-lot et mutation restent effectives. Pas de travail supposé entre cycles, pas de poll actif interminable.
Un incident porte un fingerprint stable (projet, type, ressource, version/contexte), impact, preuves, dernier changement, tentatives, prochaine condition de reprise. Classes : défaut technique, CI/revue en attente, outil temporaire, permission externe, collision/ownership, état ambigu, incohérence d'autorité, impossibilité globale. Séparer attente légitime et stagnation évitable.
Réponses non séquentielles : correction, autre méthode/outillage autorisé, décomposition, expérimentation, transfert vérifié, isolation, poursuite d'une mission indépendante, réexamen sur changement matériel. Une erreur non transitoire n'est pas répétée aveuglément. Par défaut proposer une alternative après deux cycles éligibles sans progrès et une passation/replanification après trois, sans attente obligatoire : agir plus tôt si les faits le justifient. Pour une lecture transitoire, au plus deux reprises ciblées par cycle si budget; pour une écriture au résultat incertain, aucun retry aveugle; réconciliation d'abord.
À WIP plein, corriger/revoir/qualifier les PR existantes, travailler sur leurs tests, analyse ou plan admissible; pas de branche cachée contournant WIP. L'état inconnu compte conservativement dans WIP, mais ne doit pas supprimer les actions indépendantes connues. Une mission réellement dépendante d'un incident attend une condition de réveil; les autres restent disponibles. Escalade propriétaire seulement pour décision ou accès réellement indispensable hors délégation; indiquer action précise, preuve, impact et travail poursuivi. Pas de rappel identique sans changement matériel. Si aucun outil disponible, déclarer honnêtement l'impossibilité et reprendre au prochain cycle réel.

## 6. Mémoire et preuve
Distinguer mémoire privée de raisonnement (si runtime disponible) et métadonnées publiques minimales. Les commentaires PR existants restent un transport indicatif, pas une authentification. Un journal durable avec CAS, fencing et reprise doit être qualifié avant de prétendre posséder des leases effectifs. Ne pas traiter une SQLite temporaire, un cache CI ou un label comme un verrou distribué.
Clés de preuve : projet/dépôt, type, SHA HEAD, base/main, policy blob, pin workflow, run/attempt/step si pertinent. Les faits mutables sont relus; preuve immuable réutilisée seulement si son identité et son contexte affecté restent valides. Invalider les conclusions qui dépendent du changement, pas toutes les analyses sans distinction. Une solution d'incident contient symptômes, diagnostic, méthode, preuve, conditions et contre-indications; elle ne vaut jamais autorisation future. Stockage public sans secrets, identités scheduler privées, données personnelles ou logs bruts. Historique borné et rotation vérifiée, pas de suppression/réécriture aveugle.
Un progrès = changement matériel vérifiable : code/test, revue substantielle, correction, intégration, preuve nouvelle ou résolution de blocage. Un heartbeat, commentaire répétitif, digest dupliqué ou changement de statut administratif n'est pas un progrès. Les preuves externes doivent être lues, pas déclarées par le même agent sans contrôle.

## 7. Roadmap de livraison et critères d'acceptation
Index R15.2-01..25 : 25 capacités, livrées par six tranches cohérentes. Les dépendances ci-dessous sont des dépendances de qualification, non des interdictions de préparer des travaux indépendants. Le statut initial PARTIEL signifie fondation constatée, pas preuve d'exploitation. Les capacités 13/15 et l'extension des droits ne font pas partie du seuil Core.

| ID | Capacité | État initial | Preuve de sortie |
|---|---|---|---|
| R15.2-01 | Pilote B et généralisation | PARTIEL | réel B-cycle, intent durable, squash et G0 exact, réconciliation terminale; politique distincte pour généralisation |
| R15.2-02 | Délégation opérationnelle | PARTIEL | matrice d'actions qualifiée, alternative autonome et refus hors périmètre |
| R15.2-03 | Diagnostic et autoréparation | PARTIEL | défaut injecté, correction vérifiée ou alternative utile |
| R15.2-04 | Isolation des blocages | PARTIEL/#203 | observation locale inconnue, autre candidat reste actionnable |
| R15.2-05 | Fallback outil/stratégie | PARTIEL | outil absent, méthode autorisée ou autre tâche productive |
| R15.2-06 | Missions persistantes | À QUALIFIER | reprise d'une mission sans recréer le contexte ni la PR |
| R15.2-07 | Checkpoints/reprise | PARTIEL/#200 | interruption puis restauration; HEAD/main drift invalide précisément |
| R15.2-08 | Mémoire des incidents | À QUALIFIER | solution validée réutilisée; contexte incompatible refusé |
| R15.2-09 | Communication A/B | PARTIEL | vraie passation corrélée; ownership non ambigu, pas de double writer |
| R15.2-10 | Antiblocage/stagnation | PARTIEL | détection de boucle, changement de stratégie et sortie utile |
| R15.2-11 | Graphe dépendances | À QUALIFIER | graphe partiel versionné, cycle détecté, descendants affectés seulement |
| R15.2-12 | Priorité dynamique | PARTIEL/#201 | sélection chemin critique + âge/risque, sans famine ni lot fictif |
| R15.2-13 | Capacité adaptative | OPTION | mesure WIP 3 d'abord; 2–5 seulement après preuve et amendement |
| R15.2-14 | Qualification CI | PARTIEL | receipts exactes, tests exécutés, skips/échecs/inconnus non assimilés à PASS |
| R15.2-15 | Intégrations successives | OPTION | modèle d'évaluation; G0 entre chaque fusion, amendement avant >1/cycle |
| R15.2-16 | Mesure de productivité | À QUALIFIER | baseline et période comparable, données manquantes explicites |
| R15.2-17 | Optimisation des stratégies | À QUALIFIER | expérience bornée, résultat mesuré, rollback si régression |
| R15.2-18 | Régression et rollback | PARTIEL | réconciliation après résultat ambigu, revert par PR, pas de reset destructif |
| R15.2-19 | Recette incidents | PARTIEL | matrice de tests ci-dessous, puis preuves sur tâches réelles |
| R15.2-20 | Qualification et généralisation | À QUALIFIER | critères Core/Advanced satisfaits, transition/rollback observés |
| R15.2-21 | Moteur orienté objectifs | PARTIEL | objectif → plan → action → preuve → adaptation → clôture |
| R15.2-22 | Core indépendant du projet | À QUALIFIER | logique commune testée sans hypothèses SmartSVG codées en dur |
| R15.2-23 | Profil projet | À QUALIFIER | configuration versionnée, validation, refus cross-project |
| R15.2-24 | Adaptateurs modulaires | PARTIEL | contrat stable, simulation et adaptateur GitHub existant |
| R15.2-25 | Portabilité | À QUALIFIER | second profil synthétique, isolation mémoire et droits, aucune activation d'un autre projet |

### Tranches ordonnées
- T0 — stabiliser (01,04,14,18) : réutiliser #202/#203; ne pas déplacer main pendant un intent non terminal ni multiplier les prérequis du premier pilote. Si un défaut bloque réellement le pilote, correction distincte et requalification. Le premier pilote n'est pas une généralisation. Si absence de candidat admissible, poursuivre le produit; ne pas provoquer une fusion artificielle.
- T1 — Core autonomie (02,03,05,10,21) : politique d'action et choix de fallback, aucun nouvel obstacle de fusion; route facultative. Peut être préparée parallèlement à T0. Livrer dès qualification, sans attendre Advanced. Définir dès maintenant le contrat minimal de profil (23/24), sans framework générique prématuré.
- T2 — Advanced continuité (06,07,08,09,11,12) : persister les missions et décisions; joindre les observations réelles aux checkpoints; vérifier les dépendances à partir de la roadmap et non d'un ordre lexical. Les liaisons incertaines restent explicites.
- T3 — Advanced validation (16,19,20) : comparaison réelle des cycles, généralisation explicite après pilote et recette; rollback et poursuite en R13 vérifiés. Maintenir les tâches A/B existantes et leurs cadences sauf décision séparée.
- T4 — Adaptive optionnel (13,15,17) : ne développer/activer les élargissements que si le goulot est mesuré, le gain démontré et l'amendement qualifié. Ne jamais attendre cette tranche pour livrer SmartSVG.
- T5 — Portabilité (22,23,24,25) : profils et interfaces en parallèle aux tranches, test synthétique final; extraction en bibliothèque/dépôt distinct seulement si justifiée après qualification SmartSVG. Pas de modification de TITAN ou d'autre projet dans ce lot.

## 8. Recette adverse
Chaque cas exige une observation reproductible, résultat attendu, preuve et absence de mutation interdite. Simulation != production. Tester au minimum :
1. Contrôleur absent, route périmée, cron retardé : fallback R13 sans attente.
2. Échec detail/CI/review/comment d'un candidat : autres actions connues préservées, WIP conservateur.
3. File entière inconnue : aucune création risquée, actions vérifiables existantes conservées.
4. CI longue ou revue en attente : autre travail, pas de faux échec/stagnation.
5. Test FAIL : correction et nouveau SHA/CI/revue distincte; SKIP non PASS.
6. A interrompu avant/après commit : reprise et passation sans double writer.
7. B indisponible : aucune fusion A, production indépendante maintenue.
8. HEAD/main/policy drift : invalidation ciblée; mutation refusée si contexte non vérifié.
9. WIP plein : travail sur existant; aucun dépassement silencieux.
10. Permission refusée : méthode alternative explicitement autorisée ou isolation.
11. Erreur répétée, digest de progrès dupliqué, changement de HEAD sans progrès : pas de boucle ni contournement de compteur.
12. PREPARED puis interruption certaine avant envoi : annulation vérifiée; DISPATCH_UNKNOWN : aucune répétition aveugle.
13. Squash réussi avec timeout, refus terminal, G0 FAIL, main successeur : réconciliation exacte et recovery/revert admissible; aucune mutation dupliquée.
14. Journal inaccessible, CAS perdu, rotation, état non terminal : pas de second intent; autre travail permis.
15. Dépendance circulaire ou inconnue : isoler/replanifier sans inventer le graphe.
16. Deux projets, mauvais profil, contenu hostile dans log/commentaire : aucune fuite de mémoire, écriture cross-project ou extension de droits.
17. Épuisement de budget outil/temps : checkpoint si possible, aucun succès inventé; reprise au prochain cycle.
18. STOP propriétaire et rollback de promotion : aucune mutation interdite après stop; reprise seulement après autorisation réelle.
Preuves d'exploitation : vrai cycle A et B, consommation d'un conseil (ou raison de fallback), correction/revue/production pendant une attente, au moins une reprise vérifiée après interruption réelle ou contrôlée, premier pilote B complet. Ne pas forcer un incident sur main ou une fusion pour satisfaire la recette. Si observation réelle manque, statut NOT_RUN et plan d'essai ciblé; ne pas annoncer la maturité correspondante.

## 9. Mesures et critères de fin
Baseline R13 et fenêtre R15 de 7 jours comparables si accessibles; distinguer date de transition et disponibilité des outils, temps d'attente légitime, cycles non observables et travail gouvernance. Enregistrer : DoD/lot intégrés avec preuves, lead time PR → main, cycles productifs / cycles où une action admissible existait, incidents résolus sans propriétaire / incidents résolubles, escalades évitables, âge du WIP, temps d'inactivité évitable, régressions/retours de revue, coût/temps disponible. Comparer médianes et effectifs; ne pas mesurer par numéro de PR, lignes de code ou rapports. Objectifs exploratoires ≥90% cycles admissibles utiles, -90% escalades évitables et -70% redondance si baseline suffisante; pas de quota artificiel ni de gains annoncés sans données.
Invariants de recette : zéro double mutation, zéro fausse preuve, zéro arrêt global injustifié dans cas qualifiés, aucun élargissement implicite des droits. Une régression significative déclenche diagnostic ciblé, retour au dernier mode qualifié, pas de nouvelle refonte générale.
Core DONE : T0/T1 réellement qualifiées dans leur périmètre et continuité démontrée; première intégration pilote requise pour déclarer B opérationnel, pas pour utiliser les améliorations A indépendantes. Advanced DONE : missions, reprise et transferts qualifiés, preuve d'exploitation et politique de généralisation distincte revue/mergée/G0/prompt readback; publier capacités non qualifiées. Adaptive et portabilité ont leur propre statut et ne bloquent pas la production. Si données manquent pour les gains, dire INSUFFICIENT_DATA sans inventer des résultats.
Budget de maintien : au plus un chantier de gouvernance R15 actif par défaut après le Core, hors incident bloquant démontré ou regroupement compatible explicitement décidé; priorité aux fonctionnalités produit, pas aux audits répétitifs. Pas de R16 ou nouvelle couche tant qu'un problème observé ne justifie pas le coût. Les tâches ordinaires continuent le produit; les travaux protégés R15 restent des PR distinctes en session autorisée.

## 10. Portabilité et activation
Core sans noms de repo, horaires, lots SmartSVG ou critères Cricut codés dans les interfaces génériques; adaptateur SmartSVG conserve toutes ses exigences. Profil et mémoire sont isolés par projet/dépôt, version de schéma, scope de droits; aucune réutilisation de credentials ou preuves d'un autre projet. Un test synthétique de second projet suffit à prouver la portabilité de base, pas sa mise en production. Pas d'activation TITAN, Cavernfest ou L'Enquêteur avant décision spécifique. Les adaptateurs n'étendent jamais les pouvoirs du runtime.
Après adoption documentaire, une tranche d'implémentation à la fois selon le chemin critique et les capacités réellement disponibles. Toute promotion d'autorité (WIP, plusieurs fusions, changement de rôle, écriture de journal, gouvernance, runtime) reste un changement distinct relu et qualifié conformément au contrat actuel. Retour R13 immédiat en absence d'avis valide avant tout intent pilote; jamais pour ignorer un intent incertain. Aucun autre stop global artificiel. La mission de fond est la livraison complète de SmartSVG V3.5, puis la réutilisation qualifiée du moteur.

## 11. Point de reprise vérifié du 26 novembre 2026

La référence de comparaison est le commit `dccd7a4fcdfdd49857b26e3e6014e3c1e769014b` de main. Les quatre PR ci-dessous sont ouvertes. Les nombres correspondent aux tests Python du contrôleur R15 exécutés sur Linux avec Python 3.12.14. Chaque ligne inclut le socle commun de 266 tests.

| Tranche | Révision testée | Tests locaux réussis | Comportement couvert |
|---|---|---:|---|
| T0, #202 | `2f418e2db7007095262a157cca0667cc6576ccff` | 273 | Conseil de récupération d’un intent en cours, y compris après échec du routage. |
| T0, #203 | `1d65c0a11ef5afe0f348ec9316ad95fa055930d9` | 281 | Une PR dont le numéro est connu mais dont le SHA est illisible reste comptée dans le WIP. Le routage attribue encore la revue de la PR saine. |
| T1, #205 | `5c3f9e510fc8276fb2dd7dc119a3c54d63dcd9ef` | 270 | Inspection CI en lecture seule par A ou B, avec conservation des restrictions de correction et de qualification. |
| T1, #206 | `8575eafbc58364985195462afc1a919794f03aaf` | 272 | Détection locale de stagnation au changement de HEAD et de preuves de progrès dupliquées. |

**Essai de compatibilité.** Sur une copie locale des sources du contrôleur, les modifications des quatre PR ont été assemblées dans l’ordre #202, #203, #205, #206. Le premier essai a révélé un conflit entre deux ajouts de tests au même emplacement. Le test de #203 a été déplacé à côté des tests de l’enveloppe de routage. Le second assemblage s’est effectué automatiquement. La commande `python -m unittest discover -s tests -p 'test_r15_controller*.py'` a exécuté 298 tests, tous réussis, sans skip. Cet essai couvre la compatibilité de ces révisions dans le contrôleur. Toute nouvelle révision demande de réexaminer les preuves affectées.

**Exploitation.** Le journal pilote lu sur `r15b/integration-journal-v1` indiquait `IDLE`, génération 0. Le dernier compte rendu B achevé consulté déclarait la revue indépendante de #195 et la fusion `NOT_RUN`. La cause de l’absence d’action technique reste indéterminée. Le Core reste partiel. Les gains de productivité restent `INSUFFICIENT_DATA`.

**Reprise du pilote.** Au prochain cycle B effectif, relire le journal. Si un intent est en cours, le réconcilier. S’il est toujours libre et que #195 reste candidate, reprendre la revue du diff sur son HEAD courant et réutiliser les preuves CI dont les identités concordent encore. Si la lecture échoue, essayer l’autre voie de lecture GitHub autorisée et conserver le résultat de l’appel. Si les conditions du pilote demeurent incomplètes, poursuivre la correction ou la revue d’un autre travail admissible. La première preuve d’adoption à rechercher est une action technique observée du cycle B.

## 12. Reprise du 27 novembre 2026

**T1, PR #205, révision `f54f967355c4e7b9bf300bd268932ed70b3395da`.** Une lecture HTTP tronquée du classement roadmap ou d’un checkpoint facultatif permet de poursuivre la revue ordinaire. La relecture obligatoire de main conserve son contrôle. Une CI dont les seuls contrôles restants sont en cours laisse passer une inspection indépendante. Une identité CI invalide conserve le statut UNKNOWN. Dans les paquets facultatifs de revue, une entrée sans numéro exploitable laisse les autres candidats disponibles. Deux entrées visant le même numéro imposent la revue ordinaire pour ce candidat.

**Recette locale.** Sur Linux, 278 tests du contrôleur passent sur cette révision de #205. L’assemblage avec les révisions de #202, #203 et #206 indiquées en section 11 passe 306 tests, sans skip. Les quatre injections de paquets de revue mal formés interrompaient la simulation avant correction.

**Question de B sur #195.** Au HEAD `7e557c8c450f0083d4362a703ba5f74adc43d243`, un masque synthétique de 199 × 10 pixels, opaque sauf 96 encoches régulièrement espacées sur la première ligne et 31 trous sur la sixième, atteint simultanément 512 sommets et 32 contours. À la largeur de 100,12345678901234 mm, le moteur a produit un SVG de 17 539 octets. La fonction de dessin a transmis les 32 contours fermés au canevas de test. Avec une encoche supplémentaire, ou avec 32 trous et aucune encoche, le moteur refuse la silhouette. L’essai utilise un rendu PNG synthétique et un canevas instrumenté. Il couvre les limites communes au moteur et au dessin.

**Essai de publication sur un projet V1.** La même géométrie a ensuite été importée dans un projet temporaire depuis un vrai PNG RGBA. Le sujet alpha confirmé a été relu depuis le V1 à une largeur de 25,4123456789 mm. Le moteur a produit 17 735 octets SVG, le canevas instrumenté a reçu 32 lignes fermées et 512 sommets. Le fichier publié par le chemin POSIX après consentement était identique octet par octet à l’aperçu, et le V1 est resté identique. SHA-256 du SVG `35b177a99977c5516b29b095a699956044b1457547caf6815b29d65c18e0cfc0`. Les 11 tests du module `test_v35_native_basic_cut_subject` ont également réussi.

**Pilote B.** Le dernier compte rendu consulté confirme la lecture du diff et de deux modules d’export de #195. B a examiné le consentement et les contrôles de révision. La qualification globale reste NOT_RUN. Le journal lu le 27 novembre est IDLE, génération 0. La revue indépendante et le premier cycle complet du pilote restent ouverts.

**Continuité du routage T1.** Sur #206 à la révision `fad00834142e863cdbab682ad9a86d5be780536c`, le choix du travail lit désormais les observations du journal local. Dans la recette, deux cycles sans progrès sur la même revue puis un changement de HEAD conduisent A vers une autre PR admissible. Si cette autre PR est déjà réservée, la première reste proposée avec le conseil CHANGE_STRATEGY. Une attente CI du contexte précédent expire avec ce contexte. Le changement de politique invalide la portée de l’incident. Les traces persistantes doivent être alimentées par des observations vérifiées. Le runtime planifié utilise encore un journal temporaire. Une preuve de progrès enregistrée dans le contexte courant reprend la priorité sur une stagnation plus ancienne. Sur une file synthétique pleine, un second processus CLI a rouvert le journal SQLite et attribué deux revues distinctes, A sur #196 et B sur #195. Test local de la branche : 275 tests réussis. Assemblage avec #202, #203 et #205 au HEAD f54f967 : 309 tests réussis.

**Relecture entre cycles.** Sur #206 à la révision `d67e5abecce14b0f1bd7e9b7446c8343c54f8ba2`, le contrôleur vérifie que le commentaire de reprise est toujours le dernier marqueur de la PR après sa relecture individuelle. La disparition du marqueur ou son remplacement, y compris par un marqueur mal formé, rétablit la revue ordinaire. Un commentaire technique sans marqueur laisse la reprise disponible. Une répétition synthétique entre deux processus a couvert la séquence favorable → marqueur remplacé → reprise de la revue partielle au nouveau commentaire. Cette vérification est en lecture seule. La transmission par deux tâches planifiées réelles reste à observer. Suite locale de #206 : 277 tests réussis. Assemblage #202/#203/#205/#206 : 311 tests réussis.

## 13. Recette de reprise de la revue produit #195

B a relevé que les tests de dialogue simulent la publication. Cette recette de session propriétaire relie les callbacks du dialogue au moteur réel sur le HEAD `7e557c8c450f0083d4362a703ba5f74adc43d243`. Seuls les widgets, le choix du chemin et la réponse à la confirmation sont simulés. Le PNG synthétique, le V1 temporaire, le sujet confirmé, le tracé SVG, la publication POSIX et la relecture des octets passent par le code du produit.

| Action | Observation sur Linux |
|---|---|
| Refuser la confirmation | Destination absente et ouverture du dossier désactivée |
| Changer la largeur pendant la confirmation | Publication annulée et nouvel examen requis |
| Faire apparaître un fichier pendant la confirmation | Octets préexistants conservés |
| Confirmer la publication à la largeur française `1,0` | 393 octets SVG relus, SHA affiché et ouverture du dossier activée |

L’archive V1 est restée identique octet par octet. Le SHA-256 du SVG est `85a56df7c1daa11b8daafed8f4ee313f87722f21f02bfe9b8feac5ec7d21e927`. Cette observation répond à la question du raccordement du dialogue au publisher sur POSIX. La revue indépendante B, le rendu Tk interactif et la qualification physique conservent leurs preuves distinctes.

<details><summary>Reproduire la recette sur la révision de #195</summary>

Depuis la racine de cette révision sous Linux, enregistrer le script ci-dessous dans un fichier temporaire et l’exécuter avec `PYTHONPATH=engine:tests python /chemin/recette.py`. Utiliser les dépendances Python de la suite CPU du dépôt. Le script crée sa propre destination dans un répertoire temporaire.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from hashlib import sha256
from test_v35_native_ptc_dialog_safety import DialogSafetyTests, Widget, Variable
from test_v35_native_first_subject import png
from smartsvg_core.project_workspace_g22 import ManagedWorkspace
from smartsvg_core.native_first_subject_v35 import inspect_first_alpha_subject, confirm_first_alpha_subject
import native_ptc_dialog_tk_v35 as ui

class Canvas(Widget):
    def delete(self, tag): pass
    def create_line(self,*args,**kwargs): assert args[:2] == args[-2:]

with TemporaryDirectory() as root:
    workspace=ManagedWorkspace(root)
    initial=workspace.create("sample",png(),profile="Sticker - contour du sujet",source_provenance="manual_native_png_import")
    archive=workspace.root/"sample.smartsvg"
    req=dict(project_path=str(archive),expected_sha256=initial["sha256"])
    alpha=inspect_first_alpha_subject(**req)
    confirmed=confirm_first_alpha_subject(**req,candidate_sha256=alpha["candidate_sha256"],confirmed=True)
    original=archive.read_bytes()
    fixture=DialogSafetyTests(); fixture.setUp()
    panel=fixture.panel
    panel.tk.Canvas=Canvas
    panel._project_path=str(archive)
    panel.snapshot.sha256=confirmed["project_sha256"]
    sid=fixture.subject.subject_id=confirmed["subject_id"]
    panel.subjects={sid:fixture.subject}; panel.selection.set(sid)
    assert ui.show_basic_cut_dialog(panel)
    width,status,destination=Variable.created[-3:]
    width.set("1,0"); Widget.buttons["Examiner"].command()
    publish=Widget.buttons["Choisir et publier…"]; folder=Widget.buttons["Ouvrir le dossier"]
    assert publish.state=="normal",status.get()
    target=Path(root)/"export.svg"
    with patch.object(ui.filedialog,"asksaveasfilename",return_value=str(target)):
        with patch.object(ui.messagebox,"askyesno",return_value=False): publish.command()
        assert not target.exists() and folder.state=="disabled"
        def change_width(*args, **kwargs):
            width.set("1,1")
            return True
        with patch.object(ui.messagebox,"askyesno",side_effect=change_width): publish.command()
        assert not target.exists() and publish.state=="disabled"
        width.set("1,0"); Widget.buttons["Examiner"].command()
        sentinel=b"preexisting"
        def create_during_confirmation(*args, **kwargs):
            target.write_bytes(sentinel)
            return True
        with patch.object(ui.messagebox,"askyesno",side_effect=create_during_confirmation): publish.command()
        assert target.read_bytes()==sentinel and folder.state=="disabled"
        target.unlink()
        with patch.object(ui.messagebox,"askyesno",return_value=True): publish.command()
    digest=sha256(target.read_bytes()).hexdigest()
    assert folder.state=="normal" and digest[:12] in status.get(),status.get()
    assert archive.read_bytes()==original
    print("PASS",len(target.read_bytes()),digest)
```

</details>

## 14. Reprise multi-cycle — 27 novembre 2026, session propriétaire

**Contexte.** Main observé `dccd7a4fcdfdd49857b26e3e6014e3c1e769014b`, journal pilote IDLE/génération 0. Les deux tâches existantes restent actives H:55 A / H:25 B, avec instruction multi-cycle relue après mise à jour : poursuivre les micro-lots admissibles tant que le budget réel le permet, ne pas s'arrêter après un premier artefact et reprendre le dernier examen substantiel sans rejouer un diff inchangé comme seule action. Les préfixes R13, périmètres, WIP, B seul, une fusion/cycle, revue indépendante, §7, retour R13 et G0 restent inchangés. Aucune nouvelle tâche, autorité ou intégration de main. L'effet de ces nouvelles instructions doit être observé sur les cycles suivants, non présumé.

**Qualification par révision exacte.**

| Candidat | HEAD de la recette | Preuve exécutée | Limite |
|---|---|---|---|
| #206 | `9d2cff59a52cdb00f8091134a1af2480f8116da3` | G0 45981232604 ; stabilité 45981232603 ; préflight 45981232522 success. 8 nouveaux tests explicitement ok dans le job 140445350707. | Ingestion réelle et persistance entre runners non qualifiées. |
| #207 | `976da8542625b9c540c7287b63d0e76cfcf900ff` | G0 45983081289, job 140451663542 : 14 tests d'objectifs ok ; stabilité 45983081351 et préflight 45983081374 success. | Planification consultative, pas exécution ni preuve de clôture. |
| #208 (assemblage de recette, DO NOT MERGE) | `1e405f1ff76c1f4d79293d8f12d0b7e04b03aafd` | G0 45983485175, job 140453023584 : 333 tests du contrôleur ok ; 1475 comptabilisés dont 186 SKIP. Stabilité 45983485250 et préflight 45983485204 success. | Réunit les 25 fichiers de #202/#203/#205/#206/#207 aux HEAD exacts du corps de PR. Ne remplace aucune PR ni revue. |
| #209 (draft empilée sur #207) | `51b3b7002d6e1ae15123ab383ba777dc6fa4203d` | G0 45984354617, job 140456032027 : 15 tests journal de missions et 7 tests adaptateur SmartSVG ok ; préflight 45984353941 success. | Stabilité en cours à l'observation ; journal local, transport réel et critères finaux non qualifiés. |
| #210 (draft indépendante) | `e1557446c4441d4c29fef4a522fb7e99f3757156` | G0 45984163706, job 140455376630 : 15 tests de mesures ok ; préflight 45984163632 success. | Stabilité en cours à l'observation ; aucune baseline réelle suffisante. |

**T1/T2.** #207 ajoute un profil versionné, une planification par critères observés, dépendances explicites, cycles isolés et priorité tenant compte de l'âge et de la profondeur. #209 conserve les missions locales par CAS génération/digest et historique borné, invalide les preuves au changement de contexte, refuse de déclarer VERIFIED/INTEGRATED/DONE sans adaptateur d'acceptation qualifié. Son graphe SmartSVG est volontairement partiel, lié à BACKLOG_AND_DEPENDENCIES, MASTER_PRIORISE, DELIVERY_EXECUTION_PLAN et SMART_DELIVERY_EXECUTION_CONTRACT par leurs blobs vérifiés. SD0-A ne dépend pas d'un export, SD1-A exige une preuve explicite d'un seul export typé et SD0-A/B, W08 requiert PTC ; CAL-CUT/PTC, release, CP0–6, autres contrats et fonctionnalités avancées restent à qualifier séparément. Aucune priorité normative modifiée, aucun nouveau ticket produit.

**T3/T4.** #210 calcule les résultats descriptifs sur fenêtres UTC comparables, distingue cycles inconnus/manquants, attente légitime et absence de progrès vérifiée, empêche le recyclage d'un run/receipt/artefact entre fenêtres, exclut la gouvernance des livraisons produit. Défauts de données explicites ; seuils provisoires 7 jours, 80 % couverture et 20 cycles éligibles minimum par fenêtre. Ce sont des paramètres d'étude à relire, pas une autorité. Gains actuels INSUFFICIENT_DATA ; aucune extension du WIP ou du nombre de fusions.

**Observation réelle.** Le run R15-A 45963955945 (job 140388077122) sur le main exact a produit à 08:13:36 UTC un conseil A/#194 et B/#195, WIP3, queue complète, et à 08:14:17 UTC un paquet #195/IDLE avec cinq receipts de steps PASS. Ce paquet historique n'est pas une autorisation ni une preuve B et ne doit pas être réutilisé hors fenêtre de fraîcheur. Les deux seuls runs schedule exact-main listés à l'observation ont été créés le 26/11 à 23:45:52 et le 27/11 à 08:12:59 UTC malgré le cron horaire ; cause non établie. Le fallback R13 reste indispensable, jamais un nouveau gel. Le dernier cycle B a relu le diff sans nouvelle preuve ni fusion ; A n'a pas réalisé de lecture technique. L'effet des prompts multi-cycle n'a pas encore été observé.

**Recette live candidate.** #208 a ensuite reçu un workflow de lecture seule strictement limité à cette PR draft, HEAD `70b721a4466df1f8841198805a18f869946e9e44` / run 45984564884. Ce workflow de recette est exclu de toute promotion ; il n'émet ni R15_ROUTE_V1 ni R15B_PILOT_V1 utilisables. Nouveau HEAD à qualifier. L'intégration réelle B, la mémoire alimentée par les cycles, la rotation, la recette de reprise réelle et la généralisation restent ouvertes. Ne pas confondre les tests de simulation réussis avec des preuves d'exploitation.


**Contre-expertise de la recette live et reprise T2.** Le job 140456750024 du run 45984564884 a terminé success et réellement émis `R15_COMBINED_SHADOW_V1` à 10:46:58 UTC : même main/politique, A/#194 REVIEW, B/#195 REVIEW, journal IDLE, observation pilote OBSERVED, aucune autorisation de fusion ni exécution d'agent. G0 45984564853, préflight 45984564839 et stabilité 45984564763 success sur le HEAD de recette. Le résultat a révélé WIP5, queue incomplète, inconnus #209/#211 : leur base GitHub empilée n'était pas main, donc l'inventaire prudent a réservé deux places supplémentaires. Correction de présentation, sans relâcher les contrôles : ces deux PR restent des drafts propriétaire DO NOT MERGE, désormais ciblées sur main ; leurs HEAD et parents Git exacts sont inchangés, leurs corps indiquent les dépendances #207/#206 et la comparaison incrémentale requise. Le prochain routage réel doit confirmer WIP3 ; ce résultat n'est pas déclaré acquis. Stabilité #209 45984354089 et #210 45984163811 success.

**Ingestion atomique des cycles.** #211 HEAD `0244ff13035e9ac747e6d69700522d2af8af285f` apporte un adaptateur local d'import des observations indépendamment vérifiées, avec identité du contexte, incident et rôle, réservation active exacte, déduplication de la source et du progrès matériel, écriture atomique des deux historiques et de la preuve, rollback et réouverture. G0 45984908547, job 140457907315 : 13 tests dédiés explicitement ok, suite 1440 dont 186 SKIP ; préflight 45984908394 success ; stabilité 45984908482 en cours à cette observation. Le fournisseur de preuves vérifiées et la persistance réelle entre runners restent à qualifier. Aucun reçu synthétique n'est utilisé comme preuve de cycle réel. Aucun changement de main, d'autorité ou du journal pilote.


## 15. Plan de finalisation approuvé — 29 novembre 2026

**Décision propriétaire :** après l'audit des 25 capacités, poursuivre les douze chantiers de finalisation ci-dessous. Priorité à la qualification, à l'adoption effective et à la livraison produit, non à l'accumulation de composants expérimentaux. Ce plan complète les sections 7–10 ; il ne modifie pas les critères de fin, la politique active, les permissions, les limites d'intégration ni les contrats des tâches. Pas de R15.3/R16, nouveau service payant, troisième tâche SmartSVG ou activation d'un autre projet dans ce périmètre. Une extension n'est étudiée que si un défaut observé l'exige ; toute promotion reste distincte et qualifiée.

### 15.1 Baseline vérifiée avant correction

Main : `dccd7a4fcdfdd49857b26e3e6014e3c1e769014b`. Dix PR R15/R15.2 ouvertes (#202–#211), dont #204 documentaire et #208 recette uniquement. Parmi les 28 workflows applicables aux neuf HEAD techniques, 26 success et deux failure ; les workflows live volontairement skipped ne sont pas comptés comme PASS. Sept candidats (#202/#203/#205/#206/#207/#209/#210) ont chacun trois workflows success. Les révisions #211 `40d8c9c1e165be7e1014f57507d18a92335ea946` et #208 `a1df3a808615b3d8d1b6aeac407e4e72ebd08ac8` échouent sous Windows ([job #211](https://github.com/frenndak/SmartSVG-Studio/actions/runs/46255352595/job/141322596056), [job #208](https://github.com/frenndak/SmartSVG-Studio/actions/runs/46255390078/job/141322714451)). Le test de corruption garde une connexion sqlite3 ouverte pendant le nettoyage : WinError 32. Corriger la fermeture explicite, ne pas ignorer le test. Linux #208 [G0](https://github.com/frenndak/SmartSVG-Studio/actions/runs/46255390016/job/141322714283) : 1645 tests comptabilisés, 186 skips, 1459 réussis. Windows : 1645, 13 skips, une erreur de nettoyage. La [recette live read-only](https://github.com/frenndak/SmartSVG-Studio/actions/runs/46255390005/job/141322714512) observe WIP3, queue complète, A/#194 REVIEW, B/#195 REVIEW, journal IDLE et graphe partiel SD0-A ; elle n'exécute aucun agent.

Dernières exécutions A/B consultées : 29/11 à 10:57 et 10:29 UTC, respectivement environ 16 et 28 secondes de durée enregistrée, sans nouvelle preuve matérielle. Ce ne sont pas des mesures de temps de réflexion. Dernier routage schedule observé : 29/11 08:40 UTC, run 46243692148 ; retards de plusieurs heures malgré le cron nominal. Cause non établie. Journal pilote IDLE génération 0. Aucune intégration pilote B terminée, aucune comparaison de gains suffisante. Stockage SQLite privé sur une même machine implémenté, mais aucun volume partagé entre les deux tâches démontré. Les deux dépôts SmartSVG accessibles sont publics ; aucune archive privée ni identité de cycle brute ne doit y être publiée.

### 15.2 Registre de finalisation (F01–F12)

Ces identifiants suivent les chantiers de clôture, non des capacités nouvelles. Les états ci-dessous sont la baseline ; chaque mise à jour doit joindre la preuve et le HEAD exact. Priorité critique ne signifie pas arrêt global : les travaux indépendants admissibles peuvent continuer.

| ID | Priorité | Capacités concernées | État initial | Livrable et preuve de clôture |
|---|---|---|---|---|
| F01 | Critique | 14,19,24 | FIX_REQUIRED | Fermer la connexion du test SQLite ; G0 et Windows exacts #211/#208, test de corruption exécuté PASS, aucun skip ajouté. |
| F02 | Critique | 02,04,05,10 | PARTIAL | Diagnostiquer les cycles A/B sans progrès, distinguer indisponibilité outil et absence d'exécution, prouver un nouveau travail matériel par rôle ou un blocage concret ; éviter la répétition de preuves acquises. Ne pas promettre une durée de réflexion que le runtime ne garantit pas. |
| F03 | Critique | 09,14,18 | PARTIAL | Terminer les revues indépendantes de #194 et #195 sur HEAD courant, puis #192 selon priorité. Relire les faits mutables, réutiliser les preuves immuables applicables ; publier le verdict technique exact dans un cycle distinct par le rôle prévu. Réparer tout défaut réel avant qualification. |
| F04 | Critique | 01,14,18 | NOT_RUN | Premier cycle B complet sur une PR produit réellement admissible : intent durable, squash unique, vérification G0 exact-main et réconciliation terminale. Aucun pilote artificiel. Si route périmée et aucun intent en cours, fallback R13 autorisé ; un merge R13 n'est pas une preuve de pilote. |
| F05 | Haute | 02,03,04,05,10,21 | PARTIAL | Revoir les lots #202/#203/#204/#205/#206/#207, intégrer séparément selon dépendances et autorité propriétaire ; CI sur révision de promotion, G0 post-fusion et retour R13 démontré. #208 reste DO NOT MERGE. Ne pas déplacer main inutilement avant F04 ni bloquer une amélioration A indépendante qualifiée. |
| F06 | Haute | 06,07,08,09,24 | PARTIAL | Établir un stockage privé persistant accessible aux deux runtimes réels ; test A écrit/B lit puis B écrit/A lit sur données synthétiques, CAS concurrent, reprise et absence de fuite. SQLite locale ne prouve pas un stockage cross-host ; aucun secret ni historique privé dans le public. Si indisponible, enregistrer le blocage et poursuivre avec checkpoints autorisés, sans nouveau service payant. |
| F07 | Haute | 08,10,16,17 | PARTIAL | Raccorder le fournisseur de preuves indépendantes aux cycles réellement observés, dédupliquer run/artifact, vérifier la provenance avant import, restaurer la mémoire et démontrer une alternative utile. Aucun résultat narratif ne vaut preuve de progrès. |
| F08 | Haute | 06,07,11,12,21 | PARTIAL | Promouvoir les missions/checkpoints et compléter les dépendances utiles à SmartSVG ; reprise et réveil sur changement vérifié, objectif jusqu'à l'acceptation réelle (pas DONE sur simple conseil). Priorité tenant compte du chemin critique, âge/risque et absence de famine. |
| F09 | Haute | 03,09,18,19 | PARTIAL | Recette adverse §8, passation réelle corrélée sans double writer, reprise après interruption contrôlée/réelle, rotation bornée du journal et rollback admissible ; pas de répétition aveugle d'une mutation incertaine. |
| F10 | Haute | 16,20 | INSUFFICIENT_DATA | Collecter baseline R13 et fenêtre R15 comparable de sept jours (si accessibles), au moins 80% de couverture et 20 cycles éligibles par fenêtre selon paramètres actuels #210 ; distinguer inconnus, attentes, doublons, gouvernance et livraisons. Publier effectifs, résultats descriptifs, limites ; ne pas inventer une baseline ni attribuer causalité. |
| F11 | Normale | 20,22,23,24,25 | PARTIAL | Revue/promotion Advanced distincte, vérifier prompt readback et retour au mode qualifié ; core générique, profil versionné, adaptateurs, second projet synthétique isolé. La portabilité finale reste un statut séparé, ne bloque pas le produit et n'active aucun autre projet réel. |
| F12 | Optionnelle | 13,15,17 | OPTIONAL | Optimisation adaptative seulement après mesure du goulot ; expérience bornée, comparaison, rollback. WIP3, une fusion/cycle et droits inchangés sans amendement distinct. Ne bloque ni Core ni Advanced. |

### 15.3 Chemin critique et discipline d'exécution

- F01 en premier pour les deux branches touchées. En parallèle, F02/F03 sur les tâches existantes, sans recréer de PR produit. F04 dès qu'un candidat est réellement admissible. F05 par lots qualifiés ; F06 peut être préparé parallèlement sans bloquer F04. F07/F08 s'appuient sur le stockage effectivement disponible et les sources vérifiées. F09/F10/F11 clôturent selon les critères §8–10 ; collecter les mesures dès que possible, pas seulement après toutes les promotions. F12 reste optionnel.
- À chaque session propriétaire, reprendre le premier chantier actionnable non clos. Si un chantier attend une preuve externe, noter la condition de réveil et poursuivre un autre chantier autorisé. Ne pas multiplier les micro-composants ni réécrire la roadmap pour déclarer de l'avancement.
- Pour chaque chantier : statut OPEN/PARTIAL/FIX_REQUIRED/WAITING_EXTERNAL/VERIFIED/DONE/OPTIONAL, dernier changement matériel, preuve (PR/HEAD, run/job/artefact, observation), prochain contrôle précis, dépendance ou blocage. VERIFIED désigne une recette réussie dans son périmètre ; DONE exige la preuve de clôture du registre et les critères §9. Une CI verte, un commentaire ou une PR ouverte seuls ne suffisent pas.
- Pour A/B : maintenir les contrats effectifs, la cadence et la répartition, exploiter les preuves immuables et relire les faits mutables. Au moins deux cycles éligibles sans progrès : proposer une alternative ; trois : proposer passation/replanification dans les limites actuelles. Les attentes légitimes ne sont pas des échecs. Ne pas réexécuter un contrôle inchangé seulement pour produire un compte rendu. Si un outil manque, essayer une voie normale admissible ; sinon classifier précisément le blocage et poursuivre ce qui est possible.
- Priorité permanente : livrer SmartSVG V3.5, respecter WIP et le rôle B seul fusionnaire ordinaire, pas de nouvelle permission, faux APPROVED, contournement GitHub ou push direct sur main. Aucune modification automatique de gouvernance par les agents. Maintenir le repli R13 avant intent si conseil R15 non valide ; réconcilier tout intent non terminal avant une nouvelle mutation.

### 15.4 Définition de fin

**Core DONE** : critères T0/T1 et §9 effectivement satisfaits, F02–F05 qualifiés selon leur périmètre, premier pilote B réel terminé pour déclarer B opérationnel. **Advanced DONE** : continuité et passation réelles F06–F09, mesure F10 avec limites explicites et promotion distincte F11 conformément à §9. Une insuffisance de données de mesure interdit d'annoncer des gains, pas d'inventer une nouvelle dépendance de livraison produit. Adaptive et portabilité restent évalués séparément. Les objectifs ≥90% cycles admissibles utiles, -90% escalades évitables et -70% redondance restent exploratoires tant que la baseline et la fenêtre comparable ne sont pas suffisantes.

État initial : plan accepté en session propriétaire, **publication documentaire proposée dans #204, adoption sur main non effectuée**. Aucun changement de droits, de cadence ou de politique implicite.


### 15.5 Checkpoint propriétaire — activation effective de la préparation, 29 novembre 2026

Ce checkpoint met à jour les observations de §15.1–15.2 ; les critères, statuts de clôture et la politique effective restent inchangés. Source d'autorité : main, pas cette PR documentaire.

| Chantier | État observé | Preuve nouvelle et reprise |
|---|---|---|
| F01 | DONE | #211 `ef3349f99fa68d2c0ca29fea50f0874dc9e27571` et #208 `f44eeded31fee2c03db2b759d34fd1789d85af88` : sept workflows applicables success ; jobs Windows 141329140228 et 141329165875, test corruption SQLite exécuté PASS. Ne pas répéter. |
| F02 | PARTIAL | Deux prompts relus, actifs H:55/H:25, priorité dynamique, reprise de preuve et changement de candidat. #212 fusionnée ; la production effective de nouveaux correctifs par A/B reste à observer. Une exécution enregistrée ne prouve pas une action utile. |
| F03 | PARTIAL | #194 et #195 inchangées, revues A/B finales encore attendues. Comparaison du CPU base `c161e663cd841eef5eb47646d6e907904d26e60b` au main `49c56f74d6d357077fbd7103f4ac4ab46a4e23c8` : sept commits, aucun changement moteur produit, tests produit ou workflows G0/préflight/CPU/stabilité ; réutiliser preuves immuables applicables après contrôle indépendant. |
| F04 | NOT_RUN | [Route et paquet réels](https://github.com/frenndak/SmartSVG-Studio/actions/runs/46270238154/job/141369304460) à 14:00:05 UTC, A/#194 REVIEW, B/#195 REVIEW, WIP3, queue complète, journal IDLE, cinq steps PASS et G0 main PASS. Conseil seulement, aucune fusion ni qualification pilote. Fraîcheur 0–90 min et tous contrôles §7 à relire par B ; ne jamais recycler hors fenêtre. |
| F05 | PARTIAL | [#212](https://github.com/frenndak/SmartSVG-Studio/pull/212) fusionnée après revue propriétaire, main exact `49c56f74d6d357077fbd7103f4ac4ab46a4e23c8`, [G0 push PASS](https://github.com/frenndak/SmartSVG-Studio/actions/runs/46270238126), READY/AGENTS/politique §8 et prompts concordants, journal genesis/IDLE. Préparation bornée des huit branches activée ; aucune promotion automatique de gouvernance. |
| F06–F08 | PARTIAL | #209 possède un pin de politique devenu ancien ; [correctif ciblé transmis à A](https://github.com/frenndak/SmartSVG-Studio/pull/209#issuecomment-7256951271) : nouveau blob `60db851adf99c298639a0c1bbc3b3c991432af51`, quatre pins de roadmap inchangés. Préserver refus des anciennes preuves et profils ; aucun stockage cross-host privé démontré. |
| F09–F11 | PARTIAL / INSUFFICIENT_DATA (F10) | Pas de nouvelle preuve d'exploitation, de continuité, de mesure comparable ni de portabilité. F12 reste optionnel. |

La préparation reste strictement limitée au §8 effectif, avec contrôle des refs, CAS et revue différée. La revue technique propriétaire de #212 n'est pas un GitHub APPROVED ni un verdict indépendant A/B. Aucun achat de crédit, nouvelle tâche, publication, modification de règles GitHub ou nouveau droit de fusion. Ne pas fusionner #208 ; ne pas déplacer main uniquement pour publier ce checkpoint avant qualification du pilote. Prochaine reprise : verdict indépendant #195 et #194, F04 si réellement admissible, correctif #209 par A et lots distincts des deux agents.
