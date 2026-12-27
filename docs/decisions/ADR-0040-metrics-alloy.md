# ADR-0040 — Métriques de l'appliance par l'agent Alloy

- **Statut** : principe et raisons **DÉCIDÉ** (2026-12-27, porteur) ; mise en œuvre **PROPOSÉ** (A35)
- **Liens** : [ADR-0038](ADR-0038-api-reference-contract-first.md) (l'API, référentiel parent), [ADR-0039](ADR-0039-web-interface.md) (interface web), [ADR-0032](ADR-0032-admin-interface-services.md) (services de l'interface d'administration), [ADR-0013](ADR-0013-api-language.md) (dépendances validées au cas par cas), [référentiel des routes](../architecture/api-routes.md)

## Contexte
L'interface web a besoin de métriques (débit des tunnels, état des services), que l'API n'expose pas. Le porteur avait retenu l'agent **Grafana Alloy** dans l'appliance, à l'écoute en local (`127.0.0.1:12345`), pour l'export vers Prometheus et vers S3. Exposer en plus des métriques propres à l'API ferait le travail deux fois.

## Décision (DÉCIDÉ 2026-12-27, porteur)
1. **Une seule chaîne de métriques** : celle de l'agent Alloy de l'appliance. Les métriques montrées par l'interface web viennent d'Alloy ; l'API ne calcule pas de seconde série.
2. **Raisons** :
   1. ne pas faire deux fois le travail ;
   2. rester compatible avec le plus grand nombre de solutions du marché (Prometheus, Grafana, stockage S3, OpenTelemetry) ;
   3. garder la main sur les méthodes d'authentification : Alloy n'est jamais joint directement depuis l'extérieur.
3. **L'API sert de mandataire vers Alloy** pour ses clients (interface web, CLI) : même authentification, mêmes politiques d'accès et même audit que le reste de l'API. Alloy reste à l'écoute sur la seule boucle locale.

## Mise en œuvre (PROPOSÉ, A35)
1. Route en lecture seule sous `/api/v0/metrics/`, qui relaie à Alloy un ensemble **fermé** de requêtes (liste blanche de chemins et de paramètres) ; ni l'interface d'administration d'Alloy ni son point de configuration ne sont relayés.
2. Export sortant (Prometheus `remote_write`, S3) configuré par l'API, avec des secrets en écriture seule (ADR-0026) ; flux sortant par le lien inter-Enclave filtré vers `edge`, comme NTP et DNS.
3. Placement d'Alloy dans une Enclave (`mgmt` ou `system`), utilisateur dédié sans shell, sandbox à définir.
4. **Dépendance** : Alloy est un binaire Go tiers, à valider au cas par cas (ADR-0013) : version, construction depuis les sources, composants compilés réduits au besoin, et contrôle « aucun interpréteur ».
5. Périmètre des premières métriques : tunnels (octets, paquets, IKE_SA, CHILD_SA, renouvellements), interfaces, services de l'appliance ; historique gardé par Alloy ou par la cible d'export, l'appliance ne devenant pas une base de séries temporelles.
