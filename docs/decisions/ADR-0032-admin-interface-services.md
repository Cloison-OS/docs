# ADR-0032 — Interface d'administration : services exposés et sources admises

- **Statut** : services, sources compilées, principes de SNMPv3 et OID d'entreprise **DÉCIDÉ** (2026-12-21, porteur) ; détails de mise en œuvre **PROPOSÉ**
- **Liens** : [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (§ 2 plages d'adresses, B13 ; § 5 API et relais), [ADR-0009](ADR-0009-crypto-policy.md) (cryptographie, profil TLS), [ADR-0013](ADR-0013-api-language.md) (Go), [ADR-0016](ADR-0016-privilege-model.md) (privilèges), [ADR-0022](ADR-0022-tooling-names.md) (noms `cloison-*`)

## Contexte
L'adresse d'administration est portée par l'Enclave `mgmt`. Les services qu'on y joint et les sources admises n'étaient fixés nulle part. Seules les adresses que l'appliance accepte de **porter** étaient décidées : RFC 1918, ULA et lien local IPv6, `100.64.0.0/10` (ADR-0025 § 2, B13).

## Décision (DÉCIDÉ 2026-12-21)
1. **Services de l'adresse d'administration**, et aucun autre :

   | Service | Protocole | Porté par |
   |---|---|---|
   | API (et interface web) | TCP 443 | relais L4 dans `mgmt` → `cloison-apid` dans `system` (ADR-0025 § 5) |
   | Écho ICMP | ICMP et ICMPv6 echo-request, et leur réponse | pile réseau, pf |
   | SNMPv3 | UDP 161 | `cloison-snmpd` |

2. **Sources admises** : seulement les plages d'administration déjà validées (B13), **fixées à la compilation, non paramétrables par la suite**. Ni l'API, ni la configuration déclarative, ni un fichier ne peuvent les élargir.
   - IPv4 : `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10` ;
   - IPv6 : `fc00::/7`, `fe80::/10`.

   Chaque couche applique la même liste compilée :
   - les règles pf de `mgmt` ;
   - le relais L4 ;
   - `cloison-apid` (en place : connexion refusée avant le TLS si l'origine PROXY sort des plages) ;
   - `cloison-snmpd`.

3. **SNMPv3**, démon `cloison-snmpd`, conçu comme l'API :
   - sans privilège, avec séparation des privilèges et un durcissement propre ;
   - **SNMPv3 seulement** : v1 et v2c ne sont pas compilés ;
   - **MIB privées CloisonOS**, pour la gestion fine, sous le numéro d'entreprise **68176** (`1.3.6.1.4.1.68176`) ;
   - **MIB standard en lecture seule**, pour la compatibilité avec les outils de supervision du marché.
   - Le chantier est regroupé dans une macro-tâche (cloisonos#26).

4. **Numéro d'entreprise IANA (PEN) 68176** : traité comme réservé pour CloisonOS. Le dernier numéro attribué était le 68175 au 2026-12-21. **La demande à l'IANA reste à faire** avant toute publication de MIB.

## Mise en œuvre (PROPOSÉ)
- **ICMP** :
  - echo-request admis seulement depuis les plages, avec un débit limité dans pf ;
  - ICMPv6 nécessaire au fonctionnement du lien conservé : découverte de voisins (NDP) et packet-too-big ;
  - aucun autre type ICMP accepté en entrée.
- **SNMPv3** :
  - USM en `authPriv` seulement ;
  - HMAC-SHA-2 (RFC 7860) et AES. MD5, SHA-1 et DES ne sont pas compilés (ADR-0009) ;
  - pas d'écriture SNMP (`SET`) ;
  - notifications (`INFORM` et `TRAP` v3) : à arbitrer dans la macro-tâche.
- **Génération des règles pf** depuis la même liste compilée que les démons (paquet `mgmtnet` du dépôt cloisonos), pour qu'elles ne puissent pas diverger.

## Conséquences
- Le relais L4 (cloisonos#20) écoute sur TCP 443 et filtre lui aussi les sources.
- En mode mono-interface (ADR-0025 § 2), l'adresse d'administration est déjà forcément dans ces plages. Les sources admises le sont aussi.
- Ajouter une plage exige une nouvelle version de CloisonOS, et non un changement de configuration.

## Révision du 2026-12-29 : écho ICMP (jalon J3, porteur)
DÉCIDÉ : l'écho ICMP et ICMPv6 vers `mgmt` est ouvert en J3, limité en débit et aux plages d'administration compilées. PROPOSÉ (essayé) : 20 demandes par seconde et par famille d'adresses, toutes sources confondues ; pendant une inondation, l'écho d'un autre poste peut donc rester sans réponse. L'administration n'est pas concernée par cette limite.
