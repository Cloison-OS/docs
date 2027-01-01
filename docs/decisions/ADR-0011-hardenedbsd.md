# ADR-0011 — HardenedBSD : inspiration, pas base

- **Statut** : DÉCIDÉ (2026-12-29, porteur, A2), révisé le même jour pour le noyau ; noyaux modifiés dans Flex et Locked à terme **DÉCIDÉ** (2027-01-01, porteur, A59)
- **Liens** : ADR-0002, ADR-0009, ADR-0010, ADR-0012

## Contexte
Évaluer HardenedBSD (ASLR renforcé, PaX NOEXEC/MPROTECT, SafeStack) comme base pour atteindre le niveau maximal. Exigence du porteur : aucun retard sur FreeBSD, pas de dépendance à trop de tiers pour les délais de patch CVE.

## Constats (rapports de statut 2026, à revérifier)
Bus factor critique (~2 contributeurs actifs, dont Shawn Webb) ; synchronisation FreeBSD perturbée mi-2026 (historique ports réécrit, rebase imposé) ; miroir GitHub à l'arrêt, migration Radicle ; correctifs dépendant des advisories FreeBSD puis d'un merge (délai additionnel). Source : hardenedbsd.org/node/287.

## Décision
- Base **FreeBSD RELEASE/STABLE** (équipe sécurité, FreeBSD Foundation).
- **poudriere propre** : patch et rebuild des ports nous-mêmes en cas de CVE.
- **Patchset CloisonOS minimal et rebasable** pour Locked, après sa première version (voir la révision), reprenant sélectivement des durcissements HBSD (restrictions sysctl/ptrace, auto-init des variables, éléments PaX NOEXEC/MPROTECT). Règle : patch noyau seulement s'il n'existe aucun équivalent en configuration ou en compilation.
- FreeBSD intègre déjà ASLR par défaut, PIE, options W^X.

## Révision du 2026-12-29 : trajectoire du noyau (porteur)

| Édition | Noyau |
|---|---|
| **Flex** | noyau `GENERIC` d'origine de FreeBSD ; les modules propres à CloisonOS restent séparés |
| **Locked**, dès la première version | noyau allégé, compilé par le projet depuis les sources officielles de la même version de FreeBSD |
| **Banc d'essai**, dès J3 | noyau de test avec les vérifications internes de FreeBSD (`INVARIANTS`, `WITNESS`, et `KASAN` si la mémoire le permet) ; jamais livré |

**Première version Locked** :

1. **Retrait** de ce qui ne sert pas à l'appliance : pilotes sans usage, NFS, Wi-Fi, compatibilités binaires, débogueur du noyau. Liste à justifier élément par élément (ADR-0012).
2. **Modules nécessaires intégrés au noyau** : ils ne peuvent plus manquer au démarrage.
3. **Mise à zéro des variables non initialisées** à la compilation (`WITH_INIT_ALL_ZERO`), si le coût mesuré est acceptable.
4. **Aucun correctif repris de HardenedBSD** dans cette première version. Le retrait de SHA-1 et du chiffrement nul d'IPsec (ADR-0009) demande un correctif du code : étudié à part.
5. **Horloge calée avant `securelevel` 2** ([ADR-0015](ADR-0015-secrets-management.md)) : à ce niveau, le noyau borne à une seconde chaque saut d'horloge vers l'avant et refuse tout recul de plus d'une seconde. Le premier calage de l'heure doit donc précéder le passage à ce niveau.

**Motifs** : moins de code exposé, et une protection qui ne dépend pas du chargement d'un module. Flex garde le noyau d'origine, le plus éprouvé, et ses mises à jour officielles.

**Contreparties** :

- À chaque avis de sécurité FreeBSD qui touche le noyau, le projet recompile, teste, signe et publie le sien. La chaîne de construction doit donc être automatisée et reproductible avant la première version Locked.
- Un noyau allégé ne corrige pas les défauts des parties conservées, comme pf, IPsec ou netlink. Les essais d'attaque sur le noyau de test servent à les trouver.

**Pas encore essayé** : la configuration allégée, le coût de la mise à zéro et le noyau de test.

## Révision du 2026-12-30 : `filtertunnel` compilé à 1 en Locked (DÉCIDÉ, porteur, A50)
Dès la première version Locked, le noyau fixe `net.inet.ipsec.filtertunnel` et `net.inet6.ipsec6.filtertunnel` à 1, en lecture seule, et n'inclut pas `if_enc`. C'est la première modification de code du noyau : quelques lignes, reportées à chaque version. Flex garde le noyau d'origine et verrouille ces valeurs par le module `mac_cloisonpf`. Motifs et contrôle : [ADR-0044](ADR-0044-pf-if-ipsec-nat.md).

## Révision du 2027-01-01 : noyaux modifiés dans les deux éditions, à terme (DÉCIDÉ, porteur, A59)

| Étape | Flex | Locked |
|---|---|---|
| **MVP** | noyau `GENERIC` d'origine ; les protections propres à CloisonOS sont dans des modules séparés (`mac_cloisonpf`) | pas encore livrée |
| **À terme** | noyau modifié par le projet | noyau modifié et allégé par le projet |

Cette révision remplace, à terme, la règle « Flex garde le noyau d'origine » du 2026-12-29.

1. **Contenu** : durcissements, corrections de failles, adaptations à CloisonOS, retrait de ce que l'appliance n'emploie pas.
2. **Rythme** : une version de noyau par mois, alignée sur les pratiques de FreeBSD. Une faille grave donne lieu à une version urgente, sans attendre le mois suivant.
3. **Le moins de modifications de code possible** : chacune est à reprendre à chaque version. Dans l'ordre : configuration, retrait à la compilation, module, puis correctif du noyau.
4. **Dépôt dédié et privé** pour préparer les correctifs. Leur code et une note de sécurité sont publiés après un délai laissé aux clients pour se mettre à jour.

**Préalable** : construction, essais, signature et publication du noyau automatisés et reproductibles avant la première version modifiée, dans l'une ou l'autre édition.

**Ouvert** : durée du délai avant publication (B37), date de passage de Flex au noyau modifié.
