# ADR-0021 — Cible de déploiement initiale : Scaleway multi-AZ

- **Statut** : HYPOTHÈSE de départ (porteur) ; **actif/passif** au lieu d'actif/actif **DÉCIDÉ** (2026-12-30, porteur, [ADR-0043](ADR-0043-multipath-tunnel-active-passive.md))

## Hypothèse
Deux instances FreeBSD dans un **VPC Scaleway**, **deux AZ**, une **Flexible IP** (IPv4 + IPv6) par instance.

## Conséquences
- Flexible IP **zonale** : pas de bascule inter-AZ → deux points d'entrée, pas de VIP partagé. ~~Actif/actif~~ → actif/passif (révision du 2026-12-30).
- Bascule à étudier tôt [OUVERT] : DNS, BGP (si l'offre le permet), load balancer amont. Conditionne le rôle de BIRD2.
- Deux nœuds : base de l'unseal par pair (ADR-0015, proposé).
- Pas de vTPM sur les instances cloud Scaleway ; TPM physique sur Elastic Metal (porteur, 2026-12-26 ; ADR-0015, révision du 2026-12-26). Le cluster s'appuie sur le pair et un second facteur.
