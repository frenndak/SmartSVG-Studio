# SmartSVG V3.5 — protocole d'intégration autonome bornée (R1)

**Décisions du propriétaire : 16 novembre 2026 (R12), 19 novembre 2026 (amendement R13 conditionnel).** Activation effective seulement après fusion de la PR de gouvernance contenant ce document **ET** présence sur `main` de la ligne exacte `AUTONOMOUS_MERGE_V35=ENABLED` dans `.automation/READY` **ET** correspondance de `AGENTS.md`. Si une condition manque, le planificateur revient au régime DRAFT-only.

## Continuité explicitement décidée en session propriétaire

La demande de finaliser puis remplacerV3.4 et la carte blanche de cette session autorisent cette promotion et la continuité bornée du producteur existant. Cette politiqueV35 est examinée dans une PR de gouvernance distincte après l’intégration documentaire#146 ; aucune tâche horaire ne l’active elle-même. Les contrôles du cadreV34 sont conservés intégralement, sa politique historique reste inchangée. Le marqueurV34 doit être DISABLED et le marqueurV35 ENABLED, une ligne exacte chacun ; AGENTS, politique, marqueur et prompt doivent tous désignerV35, sinon DRAFT-only. La bascule des prompts intervient après fusion et vérification de l’autorité main ; la cadence de A reste inchangée; B devient admissible seulement après la passation R13 vérifiée.

## 1. Autorité et périmètre

Le propriétaire autorise explicitement la tâche horaire SmartSVG V3.5 déjà existante à soumettre, contre-expertiser puis fusionner **sans validation humaine à chaque PR** les seuls micro-lots de code admissibles. Le second producteur est permis uniquement par l'amendement R13 après gouvernance distincte et passation vérifiées. Cette décision ne change pas la visibilité publique du dépôt ni les règles GitHub; aucune protection de branche, review obligatoire, secret ou droit de dépôt ne peut être contourné. Une revue adversariale par la tâche n'est **pas** une revue GitHub `APPROVED` indépendante.

Un candidat auto-fusionnable doit être une PR vers `main` dans **ce même dépôt** `frenndak/SmartSVG-Studio`, ouverte par le compte propriétaire `frenndak` ou par l'identité d'automatisation déjà autorisée et effectivement vérifiable (ne jamais deviner une identité). Pas de fork, pas de cible extérieure, pas de PR d'auteur inconnu. Branches PR seulement, jamais de push direct sur `main`.

**Chemins autorisés pour l'autofusion :** uniquement du code fonctionnel sous `engine/**`, tests sous `tests/**` ou `engine/tests/**`, scripts techniques locaux sous `tools/**`, et fixtures synthétiques sous `examples/synthetic/**`, **sauf les exceptions suivantes**. Si une PR inclut un seul fichier hors périmètre, elle devient `MANUAL_GOVERNANCE_REVIEW`.

**Chemins et types exclus de l'autofusion, même si un test est vert :** `AGENTS.md`, `.automation/**`, `.github/**`, `docs/**`, `source-releases/**`, fichiers racine, baselines/roadmaps gelées, artefacts ZIP ou binaires, installation/packaging/distribution, `engine/requirements.txt`, dépendances et lockfiles, secrets/jetons, configuration de droits, publication/versionnement, mécanismes d'intégrité/admission et leurs tests (dont `tools/verify_source_integrity.py`, `tools/validate_release_archive.py`, `tools/import_release_archive.py`, `tools/verify_v21152_manifest.py`, `tests/test_governance_owner_delegation.py`, `tests/test_dual_producer_governance_r13.py`, `tests/test_release_archive_gate.py`, `tests/test_release_import.py`, `tests/test_v21152_manifest.py`, `tests/test_private_workflow_routing.py`), ainsi que toute désactivation de contrôle de sécurité, modification de politique, téléversement réseau non prévu ou envoi de données utilisateur vers l'extérieur. Pas de nouvelles dépendances, de changement de format `.smartsvg`, ni d'évolution destructive de contrat sans procédure et approbation distinctes.

Cette autorisation est limitée à **un micro-lot code + éventuellement un correctif directement lié**, avec diff proportionné et tests. Une simple nouvelle interface graphique ne prouve ni la découpe Cricut physique ni une exécution GPU/Windows. Ne jamais certifier ces environnements sans essais réels.

## 2. Protocole en deux cycles distincts

**Cycle A — production :** relire `main`, `AGENTS.md`, `.automation/READY`, ce document, la roadmap V3.5, les PR ouvertes et les issues P0/P1; choisir un lot, créer/mettre à jour une branche et une PR, en DRAFT par défaut, ou directement non-DRAFT quand le connecteur sait créer une PR mais ne peut pas exécuter la transition DRAFT→Ready (voir §2 bis), tests et scénarios négatifs inclus; inscrire dans la PR le ticket, le périmètre, les risques, les commandes/tests et la réversibilité. Aucun merge de ce code pendant le **cycle producteur**.

**Cycle B (ou ultérieur) — contre-expertise adversariale différée :** lors d'une nouvelle exécution du planificateur, relire **depuis GitHub** le diff complet, code consommateur, revue éventuelle, ancien et nouveau `main`, SHA HEAD exact, chevauchements, CI et logs. S'imposer une contre-expertise indépendante de la narration du cycle producteur : rechercher régressions, failles de sécurité, pertes de données, mutations, incohérences de contrat, tests manquants ou fausse confiance. Documenter un verdict factuel (aucune pseudo-approbation `APPROVED`). Seules les PR dont le HEAD reste **identique** après cette contre-expertise sont éligibles. Si correctif/HEAD évolue, recommencer une qualification et un cycle de revue distinct; ne pas réutiliser la revue du HEAD précédent.

**Au plus une PR auto-fusionnée par cycle**, uniquement via `squash`, avec `expected_head_sha` strict et vérification immédiatement préalable du SHA de `main`. Si `main` a changé depuis les preuves, recalculer la mergeabilité, le diff, les tests d'intégration pertinents et le risque; si nécessaire, réconcilier la branche, rerun CI et différer. Ne pas assimiler `behind>0` à un conflit automatique; mais ne pas ignorer les conflits ou la divergence.

### Clarification R13 — revue du SHA réel, sans gel administratif obligatoire (décision propriétaire du 25/11/2026)

Le commentaire `R13_CANDIDATE_FREEZE` est **facultatif et purement informatif**. La qualification repose sur le dernier commit réel de la PR, son HEAD SHA exact, les tests exécutés et une contre-expertise technique par l'autre agent dans un cycle planifié distinct et ultérieur au cycle auteur de ce HEAD. Une revue favorable documentée, faite après le dernier commit dans ce cycle distinct, reste admissible même si un commentaire de gel est absent ou postérieur. Un simple commentaire, changement de label ou mise à jour administrative ne réinitialise jamais cette preuve. Aucun clic humain, accusé de réception supplémentaire ni délai artificiel n'est exigé pour une PR de code admissible lorsque GitHub n'impose pas lui-même une telle condition. Les anciennes candidatures suivent la même règle sans recréation de PR.

Un nouveau commit invalide la revue de l'ancien HEAD et impose une qualification CI et une revue indépendante ultérieure du nouveau SHA. Un changement de `main`, des règles ou des findings impose une requalification des éléments effectivement affectés, notamment du diff, des consommateurs et des tests d'intégration pertinents; aucune réutilisation de preuve devenue invalide. Les preuves immuables complètes peuvent être réutilisées lorsque leur SHA/blob exact est confirmé sur la référence courante; les états mutables et contrôles juste avant fusion sont relus. Ne pas exiger une seconde revue identique uniquement à cause d'un commentaire. Seul B peut fusionner **une seule** PR de code strictement admissible par cycle avec `expected_head_sha` après tous les contrôles §3/§3 bis et preuves Windows pertinentes; le G0 post-fusion reste obligatoire. Une attente CI/revue interdit seulement la fusion du candidat concerné, jamais le travail indépendant autorisé. WIP <=3; une place libre doit servir une tranche utile si aucune revue/correction/fusion n'est actionnable. Les PR documentaires, de format, de sécurité ou de gouvernance restent exclues de l'autofusion. Aucun bypass, désactivation de checks, faux `APPROVED` ou nouveau droit de scheduler.

### 2 bis. PR Ready dès la création si le connecteur ne sait pas lever le brouillon (autorisation propriétaire du 21/11/2026)

**Défaut vérifié :** la mutation GitHub GraphQL `markPullRequestReadyForReview` a été refusée avec `FORBIDDEN` pendant la tentative d'intégration R13 de #179, alors que création de PR, lecture, CI et fusion après transition hors agent ont fonctionné. Ce défaut de permission est une friction de *cycle de vie de PR*, distincte du 403 d'inspection des protections de branche traité en §3 bis. Ne pas supposer que l'une des deux corrections résout l'autre.

**Voie autorisée pour les NOUVELLES PR uniquement :** A ou B peuvent appeler l'API de création GitHub avec `draft=false` dès l'ouverture, après avoir constitué sur leur propre branche un micro-lot cohérent, un diff inspectable, les tests ciblés et une description indiquant honnêtement `REVIEW_PENDING / CI_PENDING / NO_MERGE`. Ce statut permet simplement de demander la revue; **il ne constitue pas une qualification, un APPROVED, une autorisation de fusion ni un PASS**. Les agents ne doivent jamais contourner un refus GitHub : si la création non-DRAFT échoue, classer l'erreur et continuer sur une branche distincte autorisée ou chercher une réparation normale.

Une PR créée non-DRAFT suit les mêmes garanties intégrales que les brouillons : HEAD exact, CI pertinente réelle, contre-expertise adverse **lors d'un cycle ultérieur distinct** par l'autre agent, vérification des règles et reviews GitHub, tous les critères §1–4 et R13, B seul fusionnaire, au plus un squash/cycle, G0 post-fusion PASS avant la suivante. La création non-DRAFT n'implique aucune fusion le jour de sa création. Aucune modification automatique de PR existantes, aucun changement de protections, d'identité ou de permissions.

Pour une PR **déjà DRAFT** que GitHub refuse de passer Ready, l'agent enregistre la preuve du refus **une seule fois** et poursuit un micro-lot indépendant; il ne répète pas la même tentative aveugle à chaque cycle et ne ferme/recrée pas automatiquement la PR pour éviter l'autorisation manquante. Un responsable disposant des droits ordinaires peut effectuer la transition; la PR conserve toutes ses garanties.

## 3. Conditions bloquantes avant chaque fusion (fail-closed)

Toutes les conditions doivent être **démontrées**, pas inférées :
1. Autorité actuelle : `AGENTS.md` et `.automation/READY` concordants, opt-in exact activé, dépôt public attendu, aucun stop propriétaire, aucune règle GitHub inconnue à contourner.
2. PR admissible selon §1; HEAD SHA complet et base `main` courants, état `mergeable=true` confirmé après rafraîchissement, revue GitHub sans `CHANGES_REQUESTED` non résolu, aucune exigence de review obligatoire non satisfaite. Vérifier les règles effectives selon **§3 bis** : une API de détail protection qui renvoie 403 n'est PAS une preuve de l'absence de protection, et n'est pas non plus à elle seule une preuve de son existence. Une erreur de fusion GitHub ou une règle inconnue bloque toujours.
3. Aucun défaut connu P0/P1 non résolu touchant la PR, aucun secret/donnée privée, suppression de test, assertion affaiblie, check supprimé, fichier protégé, changement destructif ni diffusion non prévue.
4. Preuve CI sur le HEAD exact : **G0 Admission Tests** `completed/success`, **Public read-only preflight** `completed/success`, tous les jobs requis/relevants `completed/success` avec étapes obligatoires exécutées. Une conclusion `success` contenant un test pertinent `SKIPPED` n'est PAS un PASS; rechercher dans logs/steps la commande et le cas vraiment exécutés. Pour tout changement `engine/**` ou nécessitant CPU, exiger `Live Engine CPU Smoke` `completed/success`, et tests fonctionnels ciblés réellement réussis (NumPy/Pillow si nécessaires); aucune validation runtime seulement théorique. Un `skipped` admis dans G0 n'est couvert que si **le même test** est effectivement PASS dans un autre job sur le même HEAD.
5. Une PR portant seulement sur `tests/**` ou `tools/**` nécessite des tests ciblés pertinents et des workflows réellement déclenchés pour ce HEAD; pas de passe-droit parce qu'un workflow n'a pas été programmé. `QUEUED/PENDING/CANCELLED/TIMED_OUT/FAILURE/UNKNOWN` interdisent la fusion.
6. Réversibilité : squash clairement identifié, procédure de revert par PR et risque de données évalué. Ne pas fusionner un changement irréversible ou une migration exigeant sauvegarde sans l'autorisation distincte nécessaire.

**Toute condition absente = NO_MERGE**, classifier `NEEDS_CI`, `FIX_REQUIRED`, `MANUAL_GOVERNANCE_REVIEW`, `BLOCKED_GITHUB_PROTECTION` ou `UNVERIFIED`. Ne jamais utiliser admin bypass, force-push sur main, auto-approve, token alternatif, changement de règles, fausse CI ou suppression de tests pour accélérer.


### 3 bis. Lecture alternative des règles GitHub si l'endpoint protection répond 403 (amendement propriétaire 2026-11-21)

**Constat vérifié :** sur le dépôt public personnel `frenndak/SmartSVG-Studio`, `GET /repos/{owner}/{repo}/branches/main/protection` peut retourner `403 Resource not accessible by integration` parce que l'application ne dispose pas du droit GitHub **Administration:read** exigé par cet endpoint. Ce 403 est une **limite du jeton**, pas une réponse booléenne sur la protection. On ne l'efface pas et on ne le présente jamais comme preuve `unprotected`.

Pour ce dépôt et **seulement** lorsque l'endpoint détaillé est inaccessible, une lecture alternative est **admissible** sous ces conditions **cumulatives, fraîches et documentées sur le même `main`** :

1. `GET /repos/frenndak/SmartSVG-Studio/branches/main` répond avec `name=main`, `commit.sha` exact et `protected === false` (booléen GitHub réel, non déduit d'un statut CI ou d'un texte). Cet indicateur GitHub incorpore la protection classique **et** les rulesets. `true`, champ absent, valeur ambiguë, réponse périmée ou appel en erreur => **NO_MERGE** jusqu'à lecture explicite des règles correspondantes et des exigences applicables.
2. `GET /repos/frenndak/SmartSVG-Studio/rulesets?includes_parents=true&per_page=100` répond `200` avec liste **complète** vide `[]`; suivre toutes les pages/pagination disponibles avant de conclure. Liste non vide (même evaluate/disabled si effet incertain), erreur ou résultat tronqué => **NO_MERGE** jusqu'à qualification complète des rulesets. Sur un dépôt devenu propriété d'une organisation ou transféré, ne pas réutiliser la preuve historique du compte personnel.
3. La même identité connectée doit pouvoir lire la PR courante `draft=false`, `mergeable=true`, HEAD SHA exact, auteur autorisé et absence de review `CHANGES_REQUESTED` / threads non résolus; vérification CI, fichier, revue adverse différée et toutes les exclusions des §1–4 **inchangées**. Une revue technique par A/B ne peut pas produire un vrai `APPROVED` exigé par GitHub; une protection positive exige l'approbation réelle.
4. Après les vérifications précédentes, **B uniquement** peut demander un unique squash `merge_pull_request(expected_head_sha=HEAD)`, **sans bypass**, sans `admin`, sans `force`, sans mise à jour/suppression de règles et sans push direct. **Toute réponse GitHub refusant la fusion** (403/405/409/422, contrôle/review manquant, erreur de droits) => **BLOCKED_GITHUB_PROTECTION**, ne jamais réessayer avec des droits/identités alternatives pour contourner. Le G0 post-fusion exact-`main` reste obligatoire.

L'absence de protection est donc **établie uniquement par les deux signaux GitHub positifs `protected:false` et rulesets `[]`** consultés à nouveau immédiatement avant la fusion, **jamais** par le 403, par `rulesets=[]` seul ou par la permission de dépôt `admin=true`. Si les sources se contredisent ou si un endpoint requis manque, **NO_MERGE**. GitHub applique toujours ses règles serveur. Aucun contrôle métier, dépendance, revue ni mesure de sécurité n'est relâché. Ce changement est une **modification de gouvernance autorisée en session propriétaire** et ne peut jamais être produit ou fusionné par les tâches planifiées.

## 4. Post-fusion et anti-embouteillage

Après fusion, revérifier GitHub `closed+merged`, SHA du nouveau `main`, et lancement puis verdict du **G0 push post-merge** sur le SHA de `main` (et autres checks pertinents disponibles). Tant que ce verdict reste `pending`, ne pas fusionner une autre PR. S'il échoue, **geler les intégrations** et examiner la cause ; préparer un revert sur branche/PR avec CI et contrôle des changements intervenus, sans annuler en aveugle des données utilisateur ni contourner les protections. Une PR de revert qui traverse un chemin protégé exige revue de gouvernance distincte.

En cas de WIP>=4, qualifier les PR existantes et intégrer au plus une PR admissible plutôt que déclarer une impasse. Les PR non admissibles reçoivent un motif précis et une réparation reproductible, sans commentaire identique répété. En cas de panne DNS/git locale, utiliser les connecteurs GitHub pour inspecter les SHAs, diffs et logs; ne pas prétendre exécuter NumPy ou une suite locale si seul le connecteur est disponible.

Noter dans l'issue de coordination #29 **uniquement un changement matériel** : PR/HEAD/base, tests réellement exécutés et `SKIPPED`, checks exact-head, verdict hostile, merge/revert SHA, résultat G0 post-merge, statut du lot `SPECIFIE/IMPLEMENTE/TESTE/INTEGRE`, prochain lot. Ne jamais clore automatiquement une issue plus large que la tranche livrée.

## 5. Désactivation et réversibilité

Le propriétaire peut révoquer l'opt-in en retirant `AUTONOMOUS_MERGE_V35=ENABLED` de `.automation/READY` via une modification de gouvernance autorisée, ou en arrêtant la tâche planifiée. Une contradiction entre sources rétablit immédiatement DRAFT-only. Une modification de ce document ou de la gouvernance elle-même est **toujours exclue** de l'autofusion; elle exige une session propriétaire spécifique. Ce protocole n'installe à lui seul ni privilège ni tâche; la création de B est une étape distincte après la promotion R13.

## 6. Amendement propriétaire R13 — deux producteurs, fusionnaire unique

Cette section remplace seulement les clauses R1/R12 incompatibles concernant le producteur unique et le droit de fusion de A. Les chemins interdits, tests, revue différée et contrôles complets restent inchangés. Consulter [le contrat R13](roadmap-v3.5/DUAL_PRODUCER_R13_CONTRACT.md). Conditions cumulatives: AGENTS sur main concordant, READY avec une seule occurrence des quatre marqueurs V34=DISABLED, V35=ENABLED, DUAL_PRODUCER_V35=AUTHORIZED et R13_MERGE_EXECUTOR=AGENT_B, PR de gouvernance revue et intégrée par le propriétaire, G0 push sur SHA exact main PASS, prompt A R13 et nouvelle tâche B lus après activation. Sinon **NO_MERGE / DRAFT-only**.

**A** H:55: produit, teste, corrige, contre-expertise, soumet des PR, mais ne fusionne plus après passation R13. **B** H:25: qualifie, contre-expertise, corrige, teste, peut développer des tranches réellement indépendantes et devient l'unique exécuteur d'API merge. Autorisation de merge de A ne réapparaît jamais automatiquement si B est indisponible. Les agents ne peuvent pas intervenir simultanément sur la même branche: transfert documenté de writer et relecture HEAD avant chaque écriture. Un commentaire, label ou timestamp n'est pas un verrou atomique. WIP code <=3 global, une tranche + correctif lié par itération.

B respecte une **revue adverse sur un cycle ultérieur** sur le diff complet et HEAD exact; nouveau commit => nouvelle revue, aucun APPROVED fictif. Un agent ne peut être seul réviseur de son propre correctif; l'utilisation de la même identité GitHub par A/B ne satisfait pas une approbation GitHub externe obligatoire. Avant un squash, B relit la branche, main, l'auteur, l'ensemble des fichiers, reviews bloquantes, mergeability, G0/prévol/CPU/Windows pertinents completed/success au SHA exact, aucun test pertinent SKIP, aucune P0/P1. `expected_head_sha` obligatoire. Une fusion maximum dans la fenêtre entre deux débuts de cycle B. Tant que le G0 push exact SHA post-merge est pending/failed/unavailable, toute autre fusion est bloquée. Aucun bypass GitHub.

Le but est de livrer des capacités utiles: qualifier/intégrer les PR bloquées, résoudre leur problème reproductible, puis avancer sur un lot indépendant. Les audits génériques répétés n'ont pas priorité sur une action concrète. Aucune modification de docs, AGENTS, READY, .github, dépendances, packaging, contrôles d'admission/permissions ou publication depuis les tâches. La tâche historique de conception reste arrêtée.


## 7. Pilote opérationnel R15-B — journal séparé (décision propriétaire du 26/11/2026)

Cette évolution ne transfère **aucun** droit de fusion : R13, ses quatre
marqueurs READY, sa revue distincte et ses contrôles restent intégralement
effectifs. Le contrôleur et ses tests (tools/smartsvg_controller_*,
tests/test_r15_controller_*, fixture R15), ainsi que les branches de journal,
sont des composants de gouvernance, exclus des PR code ordinaires.

Après fusion de cette PR de gouvernance, G0 push exact main PASS et
relecture du prompt B explicitement raccordé, B seul peut utiliser la
branche isolée `r15b/integration-journal-v1` (genesis 3ae1078e65c7fa8052042fe65852c50720ae93e0,
parent 492e44288bfbc0d28defd7ec89cc9367447a2711) pour **un premier pilote opérationnel**. A ne peut jamais
écrire ce journal ni fusionner. Le journal historique owner/r15b-journal-shadow-20261126
reste expérimental. Aucun force push, suppression, reset ou écriture
sur main. L'état public contient uniquement les SHA/numéros/digests
techniques et états bornés, jamais de jetons, identifiants scheduler,
logs bruts ou données privées. Le journal n'est pas une preuve de
permission, ni un verrou protégé par GitHub; les droits réels et CAS
non forcé restent déterminants.

Le paquet R15B_PILOT_V1 est consultatif : lire la provenance du run,
job, SHA main/policy/HEAD, âge, journal et preuves immuables; confirmer
indépendamment tous les contrôles R13, y compris contre-expertise et
scheduler. Un paquet absent/périmé ou une prévision de tree inconnue
n'interdit pas le travail R13. Avant une première tentative pilote,
B relit le journal et toutes les conditions R13; si exact tree prévu,
journal IDLE/terminal, historique valide et contexte frais, enregistrer
PREPARED, puis DISPATCH_UNKNOWN **avant** l'appel squash déjà autorisé
par R13 (une seule tentative avec expected_head_sha). Chaque transition
est un commit à parent unique, state.json seul, canonique, génération
monotone, CAS expected_sha, force=false, relecture exacte.
Si aucune tentative n'a été envoyée et PREPARED est certain, annuler
proprement via CANCELLED_PREPARED; ne pas inventer une autorisation.
Si une tentative peut avoir été envoyée, aucune répétition automatique :
relire PR/parent/tree/main/G0 et utiliser la récupération bornée.
Un résultat ambigu ou nonterminal suspend uniquement les fusions, pas
les corrections, tests, revues ou autres lots permis. Le retour R13
ordinaire est permis avant tout intent pilote si aucun intent non
résolu n'existe; jamais pour contourner une tentative incertaine.
Une clôture QUALIFIED_READBACK exige fusion observée, parent/tree exact,
G0 exact et politique/workflow G0 inchangés; un main successeur exige
requalification et traitement distinct, pas de PASS inventé.

Le pilote n'est pas un intégrateur autonome définitif; il qualifie la
première vraie exécution B et sa reprise. Il n'ajoute ni tâche payante
ni autorité à A. Les limites de l'historique (256 commits), la preuve
de non-réécriture et les erreurs terminales nécessitent un traitement
owner distinct avant généralisation. Ne pas exiger un deuxième clic
humain pour une fusion R13 admissible en dehors d'un intent incertain.


## 8. Délégation technique temporaire R15.2 — décision propriétaire du 29/11/2026

Le propriétaire demande d'accélérer la finalisation F01–F12 en permettant aux deux tâches existantes de produire des corrections réelles, plutôt que des propositions seules. Exception temporaire, exclusivement pour préparer des candidats de gouvernance : elle ne rend pas ces candidats auto-fusionnables et ne modifie pas §§1–7 pour le produit ou le pilote.

**Activation cumulative :** cette PR d'amendement revue et intégrée hors automation sur main, G0 push exact-main PASS, AGENTS et READY concordants (exactement un `R15_2_BRANCH_PREPARATION=AUTHORIZED`), prompts A/B relus et concordants, journal pilote sans intent non terminal. Si absence, désaccord, STOP ou preuve inconnue : conserver le périmètre antérieur, lecture/test/propositions uniquement pour R15.2. Avant promotion, aucun droit nouveau. La promotion peut déplacer le contexte main/policy : requalifier uniquement les preuves affectées, notamment la route et les pins du profil SmartSVG ; ne jamais réutiliser un paquet de pilote périmé. Si le pilote devient admissible avant promotion, terminer le pilote d'abord.

**Périmètre positif, branches exactes existantes (aucune création de branche de gouvernance par les tâches) :**

| Writer | PR | Branche |
|---|---|---|
| A | #203 | owner/r15a-isolate-candidate-failures-20261126 |
| A | #205 | owner/r15-2-t1-cross-role-ci-fallback-20261126 |
| A | #207 | owner/r15-2-t1-objective-planner-20261127 |
| A | #209 | owner/r15-2-t2-mission-checkpoints-20261127 |
| B | #202 | owner/r15b-live-recovery-advice-20261126 |
| B | #206 | owner/r15-2-t1-stable-incident-recovery-20261126 |
| B | #210 | owner/r15-2-t3-cycle-metrics-20261127 |
| B | #211 | owner/r15-2-t2-cycle-ingestion-20261127 |

Sur ces seules PR ouvertes du même dépôt vers main, l'écrivain désigné peut ajouter ou modifier uniquement des fichiers Python `tools/smartsvg_controller_*.py` et leurs tests `tests/test_r15_controller_*.py` (fichiers directs dans ces répertoires, aucun chemin traversant, symlink, suppression ou renommage). Un défaut démontré ou un critère Fxx non satisfait justifie chaque micro-lot. Pas de code qui élargit droits, autorisations de fusion, scope d'écriture, accès secrets, exécution d'ordres non fiables, ou affaiblit les vérifications de provenance, exact HEAD, CAS, isolation, intégrité ou critères de test. Pas de changement de configuration, workflow, politique, admission, AGENTS, READY, docs, fixtures privées, dépendances, journal ou prompt au titre de cette exception. #204 et #208 restent owner-only ; #208 DO NOT MERGE. Ne pas dupliquer des modifications dans plusieurs branches empilées : préparer le correctif au lot d'origine, signaler les dépendances et laisser l'assemblage/promotion au propriétaire. Ne jamais ouvrir ou fusionner une PR de gouvernance à partir des tâches. L'agent ne peut pas modifier le texte de cette exception, sa liste de branches ou sa propre mission.

**Exécution :** lire main, policy, READY et les deux tâches actives avant écriture ; vérifier identité de PR et branche, HEAD/ref exacts, dernier writer et commentaires de passation. Si autre writer ou changement concurrent inexpliqué, isoler cette branche et poursuivre une autre action ; pas de force ni de transfert automatique. Commit à parent HEAD unique, update_ref avec expected_sha strict et force=false, relire le nouveau HEAD et diff. Si résultat ambigu, réconcilier avant autre écriture. Un micro-lot focalisé plus correctif lié par cycle, tests pertinents, preuve vérifiable et risque/réversibilité ; ne pas supprimer/affaiblir les assertions. L'autre agent contre-expertise en cycle ultérieur sur HEAD exact, publie une revue technique (jamais APPROVED fictif). Attente CI ou blocage local : autre travail admissible, revue, diagnostic, F03/F04. Les branches de préparation existantes ne sont pas des places WIP produit et aucune nouvelle branche n'est autorisée par cette exception.

**Intégration :** aucune promotion des PR #202–#211 ni de cet amendement par A/B. La session propriétaire reste responsable de la revue de gouvernance, des intégrations séparées, du G0 exact-main, de la requalification des pins et de la bascule runtime. A jamais de merge ; B seul conserve le squash produit R13 et le pilote §7, une fusion maximum par cycle. Aucun transfert du journal pilote à A. F04, F03 et le travail indépendant du produit ne doivent pas attendre une préparation R15.2 sans rapport.

**Fin :** après Core/Advanced qualifiés (F01–F11 dans leurs périmètres, options et portabilité séparées), proposer le retrait explicite de la délégation, retour des prompts à V3.5 et retrait du marqueur dans une session propriétaire. Aucun maintien automatique, extension de branches, changement de droits ou nouvelle tâche. Les gains d'autonomie restent à mesurer sur les exécutions réelles.

## 9. Proposition de passation R16 — rôle produit ordinaire de Brok (25/12/2026)

Le propriétaire a choisi de **préparer** le transfert du rôle de fusion à Brok. Cette préparation en session propriétaire ne constitue pas un transfert actif. Le contrat [BROK_MERGE_HANDOFF_R16.md](roadmap-v3.5/BROK_MERGE_HANDOFF_R16.md) décrit la recette. Après revue indépendante de cette PR normative, fusion séparée par le propriétaire, G0 push exact-main PASS, présence unique des marqueurs `R16_PRODUCT_HANDOFF=AUTHORIZED` et `R16_MERGE_EXECUTOR=BROK`, et reçu vérifié de la passation du prompt V3.5 de la tâche Brok existante (cadence actuelle, A/B effectivement en pause), Brok devient l'unique exécuteur **produit ordinaire**. Les références à B pour ce rôle dans §§1–6 sont alors remplacées par Brok seulement ; les termes « autre agent » / « revue indépendante » restent une exigence de distinction réelle entre auteur du dernier HEAD et réviseur. Les marqueurs R13 et son reçu antérieur restent des preuves historiques ; ils ne sont ni effacés ni une seconde autorité. Sans reçu vérifié, si un marqueur est absent/dupliqué/contradictoire ou A/B réactivé : NO_MERGE / DRAFT-only, sans retour automatique à B. Ne pas modifier le prompt pour activer cette passation avant la fusion de gouvernance et le G0 exact-main.

Brok produit, teste, propose des micro-lots admis et peut qualifier les HEAD dont il n'est pas le dernier auteur substantiel. Pour un HEAD qu'il produit/corrige, un autre réviseur autorisé et distinct établit, dans un cycle ultérieur au dernier commit, une contre-expertise factuelle du diff complet/consommateurs et preuves exactes ; Brok ne peut jamais être seul réviseur final de son propre correctif. Une auto-relecture à une heure différente ne remplace pas cette indépendance. Un véritable APPROVED GitHub requis reste une preuve distincte. Ne pas réactiver les anciens producteurs, faire appel à un service payant ou inventer de réviseur ; si cette preuve manque, laisser en attente. Un transfert de writer doit être documenté avant correction, qui invalide toute revue de l'ancien SHA. WIP code global <=3, au plus une PR par cycle Brok, squash avec expected_head_sha, contrôles §§1–4 et §3 bis intégralement conservés, G0 push exact-main post-merge avant toute autre fusion. Aucune fusion directe, force, changement de règle, sécurité, source admission, format, dépôt ou diffusion de média/secret. Les docs, marqueurs, tests de gouvernance dont `tests/test_brok_merge_handoff_r16.py` et le contrat R16 restent exclus de l'autofusion.

Le pilote §7 et la préparation §8 R15.2 n'entrent pas dans la passation : aucune des PR #202–#211 n'acquiert une admissibilité automatique, aucun droit d'écriture sur leurs branches, aucune réactivation A/B. Le propriétaire garde seul le pouvoir sur promotions normatives. Cette règle remplace uniquement les références au fusionnaire produit B après activation vérifiée ; toutes autres restrictions restent en vigueur.
