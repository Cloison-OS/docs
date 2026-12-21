# ADR-0031 — Résolution DNS de la plateforme : DNS over TLS vers FDN par défaut

- **Statut** : résolveurs amont par défaut, protocole et règle de sortie **DÉCIDÉ** (2026-12-21, porteur, B6) ; mise en œuvre (strict ou non, logiciel du résolveur local, placement) **PROPOSÉ** ; module DNS proposé aux usagers (B6) **OUVERT**
- **Liens** : [ADR-0030](ADR-0030-time-sync-ntpd-rs-nts.md) (le démon NTP résout les noms des serveurs NTS), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclaves `system`/`mgmt`/`edge`), [ADR-0004](ADR-0004-isolation-enclaves.md) (inter-Enclave par epair filtrés), [ADR-0009](ADR-0009-crypto-policy.md) (politique cryptographique), [ADR-0012](ADR-0012-attack-surface-reduction.md) (surface)

## Contexte
La plateforme résout elle-même des noms : serveurs NTS (ADR-0030), dépôts de paquets, cibles de sauvegarde. La question B6 laissait ouverts les modules DNS et DHCP. Cet ADR ne tranche que la résolution **de la plateforme** vers l'amont. Le service DNS proposé aux réseaux des usagers (module DNS) reste ouvert.

## Décision (DÉCIDÉ 2026-12-21)
1. **Résolveurs amont par défaut** : les résolveurs publics de FDN (French Data Network, France), AS20766 (Gitoyen, 80.67.160.0/19) :

   | Résolveur | IPv4 | Nom vérifié dans le certificat |
   |---|---|---|
   | `ns0.fdn.fr` | 80.67.169.12 | `ns0.fdn.fr` |
   | `ns1.fdn.fr` | 80.67.169.40 | `ns1.fdn.fr` |

   La liste reste remplaçable par configuration, résolveurs internes compris.
2. **DNS over TLS** (DoT, RFC 7858), TCP 853, avec vérification du certificat sur le nom du résolveur.
3. **Règle de sortie par défaut** : deux /32, 80.67.169.12/32 et 80.67.169.40/32, en TCP 853 seulement.

Vérifié le 2026-12-21 depuis le poste de travail :
- les deux résolveurs répondent en DoT (TLS 1.3, certificats Let's Encrypt valides, `ns0.fdn.fr` et `ns1.fdn.fr` dans le SAN) ;
- ils valident DNSSEC : réponse authentifiée (bit AD) pour `fdn.fr`, `SERVFAIL` pour `dnssec-failed.org`.

## Mise en œuvre (PROPOSÉ)
- **DoT strict**, par cohérence avec NTS obligatoire (ADR-0030) : aucun repli vers DNS en clair sur le port 53, ni vers un résolveur fourni par DHCP. Sans résolveur DoT joignable, la résolution échoue et la console le signale.
- **Validation DNSSEC locale** en plus de celle de FDN : le résolveur local ne fait pas confiance au bit AD reçu.
- **Résolveur local** : `local-unbound` de la base FreeBSD (paquet `FreeBSD-unbound`), en transfert TLS vers l'amont (`forward-tls-upstream`). Pas de nouveau paquet. [À vérifier : version, prise en charge de l'authentification par nom.]
- **Placement** : comme le démon NTP, dans l'Enclave **`mgmt`**, avec une sortie Internet par le lien inter-Enclave vers `edge` (ADR-0030). Le filtrage sortant de `mgmt` ajoute TCP 853 vers les deux /32.

## Points à vérifier
- **IPv6** : les deux résolveurs ont aussi une adresse IPv6 (2001:910:800::12 et 2001:910:800::40). La règle décidée est IPv4 ; il reste à choisir entre deux /128 équivalents et l'IPv4 seule.
- **Démarrage** : la validation TLS de DoT comme celle de NTS-KE suppose une horloge à peu près juste, et le démon NTP a besoin du DNS pour trouver ses serveurs. Pour rompre la dépendance, proposition : inscrire les six serveurs NTS dans `/etc/hosts`, pour que l'heure ne dépende pas du DNS. Le certificat NTS-KE reste vérifié sur le nom.

## Conséquences
- B6 : résolution de la plateforme tranchée ; module DNS pour les usagers et DHCP restent ouverts.
- Les deux résolveurs relèvent d'un seul opérateur : une panne de FDN coupe la résolution, sauf résolveur interne configuré.
- Le lien inter-Enclave `mgmt` → `edge` porte un second flux : DoT, en plus de NTS.
