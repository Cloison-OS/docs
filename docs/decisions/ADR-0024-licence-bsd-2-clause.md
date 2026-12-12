# ADR-0024 — Licence : BSD-2-Clause

- **Statut** : DÉCIDÉ (2026-12-12, porteur)
- **Liens** : [ADR-0002](ADR-0002-base-os-freebsd.md) (base FreeBSD), [ADR-0023](ADR-0023-branding-cloisonos.md) (nom)

## Contexte
L'organisation GitHub `Cloison-OS` est sur le plan Free. Seuls les dépôts publics y bénéficient gratuitement des protections nécessaires (règles de branche, commits signés obligatoires, analyse des secrets, CodeQL, minutes Actions illimitées). Décision du porteur : seuls les projets publics sont placés sur GitHub ; ce qui est trop sensible reste local ; un dépôt privé moins sensible n'y est placé qu'en l'absence de risque majeur. Une licence est donc requise avant tout code publié.

## Décision
**BSD-2-Clause** pour tous les dépôts publics de l'organisation. Titulaire initial : Jonathan GENTILHOMME (2026).

## Justification
- Alignée sur la licence de la base FreeBSD : pas de friction juridique entre la base et les composants CloisonOS.
- Permissive : adoption facilitée par les intégrateurs et les opérateurs SecNumCloud, sans obligation de publication de leurs modifications.
- Code auditable publiquement, cohérent avec la cible de confiance (BP-028, SecNumCloud).

## Conséquences
- Fichier `LICENSE` dans chaque dépôt public ; mention dans le README.
- [OUVERT] Politique de contribution (DCO ou CLA) à définir avant d'accepter des contributions externes.
- [OUVERT] La marque CloisonOS reste protégée par le droit des marques, indépendamment de la licence du code (ADR-0023).
