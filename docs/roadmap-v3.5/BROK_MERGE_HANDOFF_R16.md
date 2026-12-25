# R16 — Proposition de passation du rôle de fusion produit à Brok

**Statut : PREPARED / OWNER_REVIEW_PENDING / NO_MERGE.** Décision du propriétaire en session interactive le 25 décembre 2026 : préparer le transfert à Brok. Ce dossier ne s'autorise pas lui-même. Base inspectée : main `49c56f74d6d357077fbd7103f4ac4ab46a4e23c8`. A et B historiques étaient en pause, la seule tâche Brok existante active à :17/:47 Europe/Paris. Ces états sont datés, à relire avant activation et avant toute fusion ; aucun identifiant privé ni jeton reproduit ici.

## 1. Objet et non-objectifs

Débloquer la réception des trois PR produit déjà ouvertes (#192, #194, #195) et des micro-lots code/test suivants, sans reprendre les anciennes tâches R15.2 ni publier les fichiers privés. Brok succédera à B comme **unique exécuteur de fusion produit ordinaire** sous politique V3.5, uniquement après la recette ci-dessous. Le rôle de revue exige de distinguer le dernier auteur substantiel de la revue ultérieure ; le rôle produit ne confère pas d'approbation indépendante GitHub. Les PR #202–#211 sont réservées (dont #208 explicitement DO NOT MERGE) ; aucune autorisation de pilote §7, préparation §8, gouvernance, droits, workflows, dépendances, format projet, release ou accès accordée. Aucun autre projet ou tâche planifiée concerné.

## 2. Conditions cumulatives (fail-closed)

| Contrôle | Critère avant activation | Preuve |
|---|---|---|
| Propriétaire | revue distincte et fusion de la PR normative par le propriétaire sur HEAD exact après CI | URL, SHA, décision |
| Main | relecture des quatre fichiers normatifs et contrat ; marqueurs R16 exacts, uniques, V34 désactivé et V35 activé ; R13 en historique ; aucun conflit | blobs et SHA main |
| CI | G0 push completed/success sur le SHA main de promotion, pas seulement PR | run et SHA |
| Planificateur | A et B historiques toujours paused ; tâche Brok existante seule reconnue pour ce rôle, cadence :17/:47 ; prompt V3.5 concordant après mise à jour séparée | lu avant/après, digest, état, heure et reçu privé |
| Reçu | état réellement vérifié consigné dans la description de la PR de promotion, référence durable du main exact et des checks ; aucun reçu inventé | reçu owner/handoff |
| En cas d'écart | NO_MERGE / DRAFT-only ; aucune restauration automatique de droits A/B, aucune relance de tâche | diagnostic, action minimale |

Les marqueurs `R16_PRODUCT_HANDOFF=AUTHORIZED` et `R16_MERGE_EXECUTOR=BROK` ne remplacent ni les autres contrôles V35 ni une preuve de mise en service. Les marqueurs R13 restent inchangés pour conserver les reçus historiques ; après activation R16 ils ne donnent plus mandat produit simultané. Le registre historique EXECUTION_STATE et ses pins ne sont pas modifiés dans cette proposition ; l'activation réelle sera enregistrée en reçu séparé, jamais anticipée.

## 3. Exécution de chaque fusion produit

1. Relire main, l'état des tâches, les marqueurs et la preuve de passation ; vérifier le WIP produit global <=3. Reprendre d'abord le lot admissible existant, non une quatrième PR. Réconcilier la base actuelle, HEAD, dernier writer, diff entier, auteur, périmètre, données sensibles, autres PR.
2. Revue indépendante dans un cycle ultérieur : si Brok n'a pas écrit/corrigé ce HEAD, il peut produire la contre-expertise technique ; s'il l'a fait, attendre une contre-expertise d'un réviseur distinct autorisé, par exemple propriétaire ou agent distinct explicitement mandaté. Aucun faux APPROVED, aucune relance payante ou réactivation A/B par défaut. Une vraie approbation GitHub requise doit exister de façon indépendante.
3. Vérifier tests réels et pertinents non SKIP, G0/prévol/CPU/Windows pertinents exact-HEAD, absence de P0/P1, review bloquante ou threads non résolus, règles GitHub selon §3/§3 bis, mergeable non-draft. Les flux privés candidats et les tests cumulés sont utiles contre la régression, mais ne remplacent pas les preuves exactes de chaque PR. Si la preuve est manquante : NO_MERGE.
4. Relire immédiatement HEAD et main ; squash avec expected_head_sha. Au maximum une PR produit par cycle Brok. Si HEAD, base, règles ou preuve changent, réévaluer ; un refus de GitHub n'autorise aucun autre moyen.
5. Contrôler le nouveau main et G0 push completed/success sur exactement ce SHA. PENDING / FAIL / UNKNOWN = aucune autre fusion. Reprendre les tranches privées et essais indépendants sans prétendre qu'ils sont intégrés.

## 4. Recette et rollback

- A/B accidentellement actifs, reçu manquant, marqueur absent/dupliqué, rôle discordant : aucun acteur d'autofusion. Test documentaire de cohérence prévu, pas exécution native du planificateur à ce stade.
- Brok auteur et seul réviseur, correction après revue, HEAD différent, CI pertinente ignorée/absente, règles positives ou inconnues, WIP plein, post-merge non vert : bloque la fusion et conserve les branches. Aucune diminution des protections.
- Tentative de mutation de #208, #202–#211, du pilote §7, du code d'admission ou de politique : hors périmètre, même avec CI verte.
- Retour : arrêter le rôle R16 par décision propriétaire, préserver les branches, annuler ou modifier la gouvernance par PR owner séparée et revoir la correspondance des prompts. Aucun retour automatique à B, aucun effacement de produit, aucune restauration forcée de main.

Le but est une succession bornée, pas une permission GitHub supplémentaire. Tout nécessite les droits et protections réels déjà en place. Aucun matériel Windows, GPU, Cricut ou Design Space certifié par ce dossier.
