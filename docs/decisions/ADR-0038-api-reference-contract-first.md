# ADR-0038 — L'API, référentiel parent : le contrat d'abord

- **Statut** : principe, règle de travail et révision de l'API (A32) **DÉCIDÉ** (2026-12-26, porteur)
- **Liens** : [référentiel des routes](../architecture/api-routes.md), [ADR-0013](ADR-0013-api-language.md) (API en Go), [ADR-0014](ADR-0014-cloison-init.md) (`cloison:` appliqué par l'API), [ADR-0018](ADR-0018-authentication.md) (authentification, CLI), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) § 5 (placement de l'API), [ADR-0034](ADR-0034-automatic-tunnel-firewall-rules.md) (double notation, objets automatiques), [MVP Flex](../mvp-flex.md)

## Contexte
Tout passe par l'API : la CLI, l'interface web et `cloison-init` en sont des clients (ADR-0014, ADR-0025), et l'automatisation passera par un provider Terraform/OpenTofu et une collection Ansible (backlog P4, cloisonos#13). Les routes n'étaient décrites que dans le code et, par fragments, dans plusieurs ADR. Sans référentiel commun, chaque client risque d'inventer ses propres formes, et les intégrations divergent.

## Décision (DÉCIDÉ 2026-12-26, porteur)
1. **L'API est le référentiel parent.** La CLI, l'interface web, la console, `cloison-init`, le provider Terraform/OpenTofu et la collection Ansible n'utilisent que des routes du référentiel ; aucun client n'a de route ni de format qui lui soit propre.
2. **Le contrat d'abord.** Toute évolution d'une intégration qui demande une capacité nouvelle de l'API met d'abord à jour le **référentiel des routes**, puis l'API, puis les clients. Une PR qui ajoute, modifie ou retire une route sans mettre à jour le référentiel est incomplète.
3. **Révision par le porteur.** Le référentiel lisible ([api-routes.md](../architecture/api-routes.md)) porte le statut de chaque route et de chaque convention (DÉCIDÉ, PROPOSÉ, implémentée), pour que le porteur puisse le réviser.
4. **Conçue pour l'automatisation.** Les routes doivent permettre une gestion efficace par Terraform/OpenTofu et Ansible : ressources stables et importables, écritures idempotentes, validation à blanc, détection des modifications concurrentes. Le détail est dans le référentiel.
5. **MVP Flex** : un provider et une collection en version minimale, **après la révision de l'API** dans son état actuel (A32).

## Forme du référentiel (DÉCIDÉ 2026-12-26, A32)
1. **Deux formes, synchronisées** : une spécification **OpenAPI 3.1** dans le dépôt `cloisonos`, à côté du code, source machine ; la page [api-routes.md](../architecture/api-routes.md), source de révision. La spécification fait foi pour les schémas ; la page, pour les statuts et les arbitrages.
2. **Contrôle en CI** : un test compare les routes réellement enregistrées par l'API (méthode et chemin) à la spécification ; une route absente de l'une ou de l'autre fait échouer la CI. Les clients maintenus dans les dépôts CloisonOS sont testés contre la spécification.
3. **Versions** : `v0` reste instable jusqu'au MVP ; à partir de `v1`, une route publiée ne change plus de façon incompatible, et une route retirée est annoncée une version à l'avance.

## Conséquences
- [Principes](../architecture/principes.md) : règle de travail ajoutée pour toutes les intégrations.
- Tâche : spécification OpenAPI de l'existant et test de conformité en CI (dépôt `cloisonos`).
- Les ADR qui décrivent des routes renvoient désormais au référentiel ; c'est lui qui les recense.

## Révision du 2026-12-26 : arbitrage A32 (porteur)
La révision de l'API est arbitrée : désignation par nom, UUID v7 (forme longue ou courte) ou identifiant numérique ; identifiant réutilisable et fixé seulement à la création ; préfixe `/api/v0/` ; pas de routes courtes ; méthodes `GET`, `POST` (création multiple atomique), `PUT`, `PATCH` (RFC 7396), `DELETE` ; opérations groupées par les en-têtes `CloisonOS-API-Force-Create` et `CloisonOS-API-Force-Delete` ; principes REST, pagination par curseur, erreurs RFC 9457 ; OpenAPI 3.1 et interface de documentation servie par l'API en Flex seulement ; routes du MVP. Le détail fait foi dans le [référentiel des routes](../architecture/api-routes.md).

## Révision du 2026-12-27 : alignement des pratiques (porteur)
DÉCIDÉ (2026-12-27, porteur). Toute route ajoutée, modifiée ou retirée suit trois étapes, vérifiées en revue de PR :

1. **Déclaration** dans le [référentiel des routes](../architecture/api-routes.md), avec son statut, avant le code ou dans la même PR.
2. **Impact sur l'interface web et la CLI** : évalué et noté dans la table de correspondance du référentiel, y compris « aucun impact », avec la raison.
3. **Provider Terraform/OpenTofu et collection Ansible** : si la route les concerne, prise en charge prévue (ressource, source de données, module) et ticket ouvert dans le dépôt concerné (`terraform-provider-cloisonos`, `ansible-collection-cloisonos`) ; sinon « non concerné », avec la raison.

Un modèle de PR du dépôt `cloisonos` reprend ces trois points en liste de contrôle.

## Révision du 2026-12-27 : jeu d'attaques à chaque livraison (porteur)
DÉCIDÉ (2026-12-27, porteur).

1. **Chaque livraison de l'API**, pendant les essais, est accompagnée d'un **jeu de scripts d'attaque typiques par route** : sécurité (JSON strict, ADR-0041 ; authentification ; session web et CSRF ; chemins et méthodes ; TLS et en-têtes), **limites de débit** (`429`, `Retry-After`, délai plancher) et **robustesse** (tailles, rafales, connexions simultanées, disponibilité après chaque famille). Outil commun du banc : `bin/attaque-api` (Cloison-OS/lab#19).
2. Une PR qui ajoute ou modifie une route ajoute ses cas au jeu, au même titre que le référentiel, l'impact web et CLI, Terraform et Ansible (révision précédente).
3. **Bannissements croissants** (principe DÉCIDÉ, mise en œuvre après le MVP, cloisonos#67) : pas encore de bannissement automatique ; à terme, les tentatives frauduleuses sur le service web aboutissent à des bannissements de durée croissante par récidive. L'architecture ne doit pas l'empêcher : chaque refus significatif est journalisé avec une cause stable.

## Révision du 2026-12-27 : découverte, versions, documentation (porteur, A41, A42)
DÉCIDÉ (2026-12-27, porteur) ; détail dans le [référentiel des routes](../architecture/api-routes.md), § 2 bis et § 5.2.

1. **Pas de redirection** sur la surface de l'API, sauf `GET /api` d'un navigateur en Flex, vers la documentation en ligne.
2. **Découverte** : `/api` et `/api/v0` répondent selon que la requête est authentifiée ou non (`404`, `401`, ou la liste des versions et des routes enfants) ; `400` sur une version de forme invalide, `404` sur une version inconnue ; `405` et `406` sur toute route.
3. **Versions** : la majeure dans le chemin (obligatoire) ; **révisions mensuelles** par l'en-tête `CloisonOS-API-Version: AAAA-MM`.
4. **Documentation de l'API en ligne** (website#9), rendu écrit pour le projet ; révisé le 2026-12-28 : interface interne plus tard en Flex, sur la vraie API seulement, sans Service Worker ; aucune en Locked.
5. **Casse** : sensible par défaut, exceptions au cas par cas.
6. **Complété le 2026-12-28 (porteur)** : `Deprecation` et `Sunset` (RFC 9745, RFC 8594) avec `Link` vers la base de connaissances ; version jamais dans `Accept` ; version complète `v0.2026-12` dans chaque réponse ; `Vary` sans `Origin`, le CORS n'étant jamais ouvert ; pas de compression des réponses portant un secret (BREACH).
7. **Norme des en-têtes** (A43, 2026-12-28) : en-têtes standard quand une norme existe, sinon `CloisonOS-<DOMAINE>-<Nom>` (`CloisonOS-API-Force-Create`, `CloisonOS-API-Force-Delete`, `CloisonOS-API-CSRF-Token`, `CloisonOS-API-Version` ; `CloisonOS-HTTP-*` et `CloisonOS-ALLOY-*` réservés), jamais `X-` ; en-têtes `CloisonOS-*` inattendus refusés à l'entrée.
