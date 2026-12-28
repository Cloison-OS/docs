# ADR-0031 — Résolution DNS de la plateforme : DNS over TLS vers FDN par défaut

- **Statut** : résolveurs amont par défaut, protocole et règle de sortie **DÉCIDÉ** (2026-12-21, porteur, B6) ; mise en œuvre (DoT strict, validation DNSSEC locale, `local-unbound`, placement, serveurs NTS dans `/etc/hosts`) **DÉCIDÉ** (2026-12-21, porteur), réalisée sur l'hôte et vérifiée sur le banc (build #18) ; module DNS proposé aux usagers (B6) **OUVERT**
- **Liens** : [ADR-0030](ADR-0030-time-sync-ntpd-rs-nts.md) (le démon NTP résout les noms des serveurs NTS), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclaves `system`/`mgmt`/`edge`), [ADR-0004](ADR-0004-isolation-enclaves.md) (inter-Enclave par epair filtrés), [ADR-0009](ADR-0009-crypto-policy.md) (politique cryptographique), [ADR-0012](ADR-0012-attack-surface-reduction.md) (surface)

## Contexte
La plateforme résout elle-même des noms : serveurs NTS (ADR-0030), dépôts de paquets, cibles de sauvegarde. La question B6 laissait ouverts les modules DNS et DHCP. Cet ADR ne tranche que la résolution **de la plateforme** vers l'amont. Le service DNS proposé aux réseaux des usagers (module DNS) reste ouvert.

## Décision (DÉCIDÉ 2026-12-21)
1. **Résolveurs amont par défaut** : les résolveurs publics de FDN (French Data Network, France), AS20766 (Gitoyen, 80.67.160.0/19) :

   | Résolveur | IPv4 | IPv6 |
   |---|---|---|
   | `ns0.fdn.fr` | 80.67.169.12 | 2001:910:800::12 |
   | `ns1.fdn.fr` | 80.67.169.40 | 2001:910:800::40 |

   La liste reste remplaçable par configuration, résolveurs internes compris.
2. **DNS over TLS** (DoT, RFC 7858), TCP 853, avec vérification du certificat sur le nom du résolveur.
3. **Règle de sortie par défaut** : deux /32, 80.67.169.12/32 et 80.67.169.40/32, et leurs équivalents IPv6, deux /128, 2001:910:800::12/128 et 2001:910:800::40/128, en TCP 853 seulement.

Vérifié le 2026-12-21 depuis le poste de travail :
- les deux résolveurs répondent en DoT, en IPv4 et en IPv6 (TLS 1.3, certificats Let's Encrypt valides, `ns0.fdn.fr` et `ns1.fdn.fr` dans le SAN) ;
- ils valident DNSSEC : réponse authentifiée (bit AD) pour `fdn.fr`, `SERVFAIL` pour `dnssec-failed.org`.

## Mise en œuvre (DÉCIDÉ 2026-12-21)
- **DoT strict**, par cohérence avec NTS obligatoire (ADR-0030) : aucun repli vers DNS en clair sur le port 53, ni vers un résolveur fourni par DHCP. Sans résolveur DoT joignable, la résolution échoue et la console le signale.
- **Validation DNSSEC locale** en plus de celle de FDN : le résolveur local ne fait pas confiance au bit AD reçu.
- **Résolveur local** : `local-unbound` de la base FreeBSD (paquet `FreeBSD-local-unbound`, unbound 1.26.2 dans FreeBSD 15.2), en transfert TLS vers l'amont (`forward-tls-upstream`, `adresse@853#nom` pour vérifier le certificat sur le nom). Pas de nouveau paquet. Configuration écrite par la plateforme et non par `local-unbound-setup`, qui reprendrait les résolveurs fournis par DHCP.
- **Ancres DNSSEC** : ancres de la racine (KSK-2017 et KSK-2024, publiées par l'IANA) livrées dans l'image, puis tenues à jour par unbound (RFC 5011). Sans elles, le script de démarrage irait chercher l'ancre par `local-unbound-anchor`, en DNS clair.
- **`resolv.conf`** : seulement `127.0.0.1` et `::1`. `resolvconf` est désactivé (`resolvconf=NO`) : `dhclient` lui confie l'écriture, et il ne remplace plus le résolveur local par ceux du DHCP ou des annonces IPv6.
- **Placement** : comme le démon NTP, dans l'Enclave **`mgmt`**, avec une sortie Internet par le lien inter-Enclave vers `edge` (ADR-0030). Le filtrage sortant de `mgmt` ajoute TCP 853 vers les deux /32 et les deux /128.

## Démarrage
La validation TLS de DoT comme celle de NTS-KE suppose une horloge à peu près juste, et le démon NTP a besoin du DNS pour trouver ses serveurs. Pour rompre la dépendance, les adresses des six serveurs NTS sont inscrites dans `/etc/hosts` (DÉCIDÉ 2026-12-21, réalisé dans build #18) : l'heure ne dépend pas du DNS. Le certificat NTS-KE reste vérifié sur le nom. Si l'opérateur change ces adresses, la table doit suivre, comme la règle de sortie.

## Vérifié sur le banc (2026-12-21, flex0)
- Aucun paquet sur le port 53 pendant la résolution ; tout le trafic passe en TCP 853 vers les quatre adresses de FDN (IPv4 et IPv6).
- Validation locale : bit AD pour `fdn.fr`, `SERVFAIL` pour `dnssec-failed.org`.
- Avec un faux nom d'authentification, unbound refuse le certificat (`certificate verify failed`) et répond `SERVFAIL`, sans repli.
- Après redémarrage, le DHCP ne réécrit pas `resolv.conf`, unbound démarre, et ntpd-rs se synchronise sur les six sources NTS (stratum 3) avec les adresses de `/etc/hosts`.

## Conséquences
- B6 : résolution de la plateforme tranchée ; module DNS pour les usagers et DHCP restent ouverts.
- Les deux résolveurs relèvent d'un seul opérateur : une panne de FDN coupe la résolution, sauf résolveur interne configuré.
- Le lien inter-Enclave `mgmt` → `edge` porte un second flux : DoT, en plus de NTS.

## Révision du 2026-12-28 : résolveur dans la jail `mgmt` (jalon J2)
DÉCIDÉ (A46, 2026-12-28, porteur), avec la révision du même jour de l'[ADR-0025](ADR-0025-bootstrap-default-enclaves.md).

1. `local-unbound` quitte l'hôte pour `mgmt` et sort par le lien vers `edge`. Essayé en IPv4 : résolution en DoT par le lien, autre port vers le même serveur bloqué.
2. `system` interroge le résolveur par un relais d'octets dans `mgmt`, sur un socket Unix. Il n'a pas d'autre accès au DNS.
3. Avec une seule interface, DoT sort par la passerelle de `mgmt`, vers les destinations de la décision 3 seulement.
4. **Canal de contrôle d'unbound désactivé** (build#27) : `local-unbound-control` ne fonctionne plus, et la surface d'attaque est réduite.
