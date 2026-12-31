# ADR-0039 — Interface web : mise en page, vues et principes d'usage

- **Statut** : arbitrage A34 **DÉCIDÉ** (2026-12-27, porteur) ; session par cookie (A33) **DÉCIDÉ** (2026-12-27, porteur, voir la révision) ; pile propre, état de santé, densité, exposition, marque, cache (A38) **DÉCIDÉ** (2026-12-27, porteur)
- **Liens** : [ADR-0038](ADR-0038-api-reference-contract-first.md) (l'API, référentiel parent), [référentiel des routes](../architecture/api-routes.md), [ADR-0018](ADR-0018-authentication.md) (authentification), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) § 5 (interface servie par l'API), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (mini-PKI), [ADR-0034](ADR-0034-automatic-tunnel-firewall-rules.md) (règles automatiques), [ADR-0040](ADR-0040-metrics-alloy.md) (métriques), [ADR-0033](ADR-0033-windows-nomad-client.md) (client nomade Windows)

## Contexte
Le premier jet de l'interface web (cloisonos#48, ticket cloisonos#22) couvre la connexion et la page d'état. Il est servi par l'API, sans ressource externe, sous une CSP stricte. Des prototypes des sections à venir (Enclaves, interfaces, tunnels, clients nomades, journaux d'audit) ont été présentés le 2026-12-27, avec deux mises en page contrastées : A, navigation latérale dense, à la manière d'une console d'équipement réseau ; B, navigation supérieure aérée, à cartes. Une interface web minimale fait partie du MVP Flex depuis le 2026-12-27 (jalon J4c, [MVP Flex](../mvp-flex.md)) ; le chantier sera beaucoup révisé.

## Décision (DÉCIDÉ 2026-12-27, porteur, A34)
1. **Mise en page hybride** : la navigation latérale de la variante A pour l'ensemble de l'interface, et les cartes de la variante B pour les pages de détail.
2. **Barre d'état permanente** (hôte, flavor, heure, DNS, expiration de la session) : conservée pour l'instant.
3. **Le mobile est une cible réelle**, pas une simple tolérance (astreinte) : chaque vue doit rester utilisable en largeur de téléphone.
4. **Densité réglable par l'utilisateur** (texte de 14 ou 16 px dans les prototypes), préférence gardée par le navigateur.
5. **Interfaces** : la vue d'une Enclave distingue les interfaces qui lui appartiennent ; une vue dédiée montre toutes les interfaces de l'appliance, comme la collection `/api/v0/interfaces`.
6. **Métriques** (débit des tunnels et suivantes) : elles passent par l'agent Alloy de l'appliance ; voir [ADR-0040](ADR-0040-metrics-alloy.md). L'interface n'a pas de source de métriques qui lui soit propre.
7. **Règles automatiques** : affichées comme les règles de l'utilisateur, dans les mêmes listes, mais **en lecture seule**. Elles se distinguent visuellement, et toutes les règles, automatiques comprises, se filtrent et se trient par type et par catégorie.
8. **Confirmations** :
   - suppression d'un objet : saisie de son nom ;
   - opération groupée (`CloisonOS-API-Force-Delete`, `CloisonOS-API-Force-Create`), si l'utilisateur en a les droits : une case à cocher.
9. **Clients nomades : CSR uniquement**. L'interface ne propose pas de générer une clé sur l'appliance. L'appliance tient le rôle d'**autorité émettrice** (Tier 3) ; voir la révision du 2026-12-27 d'[ADR-0026](ADR-0026-secret-generation-mini-pki.md). Exception (2026-12-31) : pas d'émission pour une population à autorité externe.
10. **Révocation d'un client nomade** : sans motif obligatoire ; un champ de motif facultatif, de 255 caractères au plus, est proposé et gardé à l'audit.
11. **Journaux d'audit** : une route d'audit est à ajouter au référentiel avant toute vue (ADR-0038) ; proposée : `GET /api/v0/audit`.
12. **Export** : JSON uniquement, pas de CSV ; les outils courants, tableur compris, savent lire le JSON.

## Conséquences
- Le référentiel des routes porte les évolutions proposées : route d'audit, motif de révocation, émission sur CSR seulement, métriques par Alloy.
- La PR cloisonos#48 est reprise selon la mise en page hybride, la densité réglable et l'usage mobile ; deux défauts relevés sur mobile (bandeau trop haut, défilement à la prise de focus) sont corrigés à cette occasion.
- Clients nomades pour **Android** et **Linux**, avec IKEv2 sur TCP (RFC 9329) comme le client Windows : ajoutés au backlog.
- Prototypes de référence : galerie locale du porteur du 2026-12-27 (données fictives), non versionnée.

## Révision du 2026-12-27 : session par cookie (A33, porteur)
1. **Session de l'interface web par cookie** (DÉCIDÉ) : champ `transport` (`bearer` par défaut, `cookie`) sur la route de session commune, cookie `__Host-cloison-session` (`Secure`, `HttpOnly`, `SameSite=Strict`, durée de la session), jeton anti-CSRF dérivé du jeton de session et exigé par `CloisonOS-API-CSRF-Token` pour toute écriture par cookie ; le jeton Bearer de la CLI ne change pas. Le détail fait foi dans le [référentiel des routes](../architecture/api-routes.md), § 6.1.
2. **Pile technique** : tranchée, voir la révision suivante (A38.1).
3. **Appliance non initialisée** (DÉCIDÉ, A37) : les fichiers statiques de l'interface restent servis pour qu'elle l'affiche ; les routes de l'API gardent le `503 not_initialized` (référentiel, § 7).
4. **Prototype v2 validé** par le porteur (2026-12-27) : mise en page hybride, barre d'état, densité réglable, tiroir mobile, écran « appliance non initialisée », tels que livrés par cloisonos#48.

## Révision du 2026-12-27 : points ouverts de l'interface (A38, porteur)
1. **Pile technique** (DÉCIDÉ) : **aucun framework externe**, la dépendance serait trop lourde à suivre. CloisonOS écrit sa propre bibliothèque de composants, en HTML, CSS et modules ES natifs, sans étape de construction, sous la CSP stricte.
2. **Nom d'hôte et état de santé** : la barre affiche le **nom court** de l'appliance, jamais le FQDN ni le port. La route d'état est revue (référentiel des routes, A38.2) : état de santé minimal sans authentification, détail avec authentification.
3. **Densité par défaut** (DÉCIDÉ) : 16 px ; 14 px au choix de l'utilisateur.
4. **Interface toujours compilée** (DÉCIDÉ) : c'est un composant clé, pas d'option pour la retirer. Elle peut **ne pas être exposée** : une liste de sources autorisées réduite à `127.0.0.1` la ferme au réseau, et seul `/api` reste joignable.
5. **Marque** (DÉCIDÉ) : en l'état pour le MVP (icône et nom en texte, police du système) ; un designer UX interviendra dans une version ultérieure.
6. **Cache des fichiers** (DÉCIDÉ, A38.6) : revalidation (`no-cache` avec `ETag`), sans noms versionnés. Les exploitants qui le souhaitent mettent leur propre cache sur leurs passerelles ou répartiteurs de charge. Elle évite aussi les `404` pendant une mise à jour progressive d'un cluster.
