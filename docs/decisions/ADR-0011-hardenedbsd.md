# ADR-0011 — HardenedBSD : inspiration, pas base

- **Statut** : PROPOSÉ (en attente de validation)
- **Liens** : ADR-0002, ADR-0010

## Contexte
Évaluer HardenedBSD (ASLR renforcé, PaX NOEXEC/MPROTECT, SafeStack) comme base pour atteindre le niveau maximal. Exigence du porteur : aucun retard sur FreeBSD, pas de dépendance à trop de tiers pour les délais de patch CVE.

## Constats (rapports de statut 2026, à revérifier)
Bus factor critique (~2 contributeurs actifs, dont Shawn Webb) ; synchronisation FreeBSD perturbée mi-2026 (historique ports réécrit, rebase imposé) ; miroir GitHub à l'arrêt, migration Radicle ; correctifs dépendant des advisories FreeBSD puis d'un merge (délai additionnel). Source : hardenedbsd.org/node/287.

## Proposition
- Base **FreeBSD RELEASE/STABLE** (équipe sécurité, FreeBSD Foundation).
- **poudriere propre** : patch et rebuild des ports nous-mêmes en cas de CVE.
- **Patchset CloisonOS minimal et rebasable** pour Locked, reprenant sélectivement des durcissements HBSD (restrictions sysctl/ptrace, auto-init des variables, éléments PaX NOEXEC/MPROTECT). Règle : patch noyau seulement s'il n'existe aucun équivalent en configuration ou en compilation.
- FreeBSD intègre déjà ASLR par défaut, PIE, options W^X.
