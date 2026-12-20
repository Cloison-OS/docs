# ADR-0030 — Synchronisation de l'heure : ntpd-rs, NTS obligatoire, démon dans `mgmt`

- **Statut** : implémentation, NTS obligatoire et placement **DÉCIDÉ** (2026-12-20, porteur, B6) ; mise en œuvre (privilèges, filtrage du lien inter-Enclave, serveurs par défaut) **PROPOSÉ**
- **Liens** : [ADR-0029](ADR-0029-admin-access-no-ssh.md) (TOTP console, état NTP affiché), [ADR-0025](ADR-0025-bootstrap-default-enclaves.md) (Enclaves `system`/`mgmt`/`edge`), [ADR-0004](ADR-0004-isolation-enclaves.md) (inter-Enclave par epair filtrés), [ADR-0012](ADR-0012-attack-surface-reduction.md) (surface), [ADR-0009](ADR-0009-crypto-policy.md) (politique cryptographique)

## Contexte
Le TOTP de la console (ADR-0029) exige une heure juste ; les codes de secours ne couvrent que le repli. La question B6 laissait ouverts les modules DNS, DHCP et NTP ; seul NTP est tranché ici. Deux contraintes : `system` n'a pas de réseau (ADR-0025), et une jail ne règle l'horloge de l'hôte qu'avec les paramètres `allow.adjtime` et `allow.settime` (présents dans FreeBSD 15.2, vérifié sur le banc le 2026-12-20).

Implémentations disponibles en paquets pour FreeBSD 15.2 (vérifié le 2026-12-20) :

| | Version | NTS | Langage, dépendances |
|---|---|---|---|
| ntpd-rs | 1.9.0 | oui, par défaut | Rust, binaire sans dépendance |
| chrony | 4.9 | oui | C ; gnutls, nettle, libedit |
| openntpd | 7.9p1 | non | C ; libretls |
| ntpd (base) | 4.2.8p18 | non | C, code volumineux |

## Décision (DÉCIDÉ 2026-12-20)
1. **ntpd-rs** : sûreté mémoire, NTS natif, aucune dépendance. Le `ntpd` de la base (paquet `FreeBSD-ntp`) est **retiré de l'image**.
2. **NTS obligatoire** (RFC 8915) : aucun NTP non authentifié, jamais, y compris vers un serveur interne ou celui du fournisseur. Sans source NTS joignable, l'heure n'est pas synchronisée : la console l'affiche et le TOTP se replie sur les codes de secours (ADR-0029).
3. **Placement** : le démon tourne dans l'Enclave **`mgmt`**. Il peut joindre :
   - une source NTS **interne**, par l'interface d'administration ;
   - et/ou une source NTS **sur Internet**, par un **lien inter-Enclave** (epair filtré, ADR-0004) de `mgmt` vers `edge`, qui porte la sortie Internet.

## Mise en œuvre (PROPOSÉ)
- **Lien inter-Enclave `mgmt` → `edge`** : un epair créé par la plateforme, objet explicite et visible dans l'API comme tout lien inter-Enclave. Filtrage des deux côtés :
  - sortant de `mgmt` : seul le démon NTP, seulement NTS-KE (TCP 4460) et NTP (UDP 123) vers les serveurs configurés et ceux que la négociation NTS-KE désigne ;
  - `edge` traduit l'adresse (NAT) vers Internet et n'ouvre **aucun** flux de `edge` vers `mgmt` ;
  - `mgmt` ne reçoit pas de route par défaut générale : seul le trafic du démon NTP emprunte le lien (routage par règle pf ou FIB dédiée).
- **Privilèges horaires** : `allow.adjtime` et `allow.settime` sont accordés à la jail `mgmt` et à elle seule. Une jail enfant dédiée ne suffit pas à les isoler : une jail enfant ne peut pas avoir plus de droits que sa parente. Le démon NTP doit donc être le seul processus root de `mgmt` ; les autres services (relais HTTPS de l'API, etc.) tournent sans privilège. [À vérifier.]
- **Serveurs NTS par défaut** : serveurs européens publics (PTB, Allemagne ; Netnod, Suède), au moins trois sources pour qu'une majorité tranche ; liste remplaçable par configuration, sources internes comprises.
- **Démarrage** : la validation du certificat TLS de NTS-KE suppose une horloge à peu près juste. Les VM reprennent l'horloge de l'hôte au démarrage (Scaleway, OVHcloud, Proxmox) ; si l'écart rend la validation impossible, l'heure reste non synchronisée et la console le signale.
- **Points à vérifier** :
  - ntpd-rs met à jour l'état de synchronisation du noyau (`ntp_adjtime`, `STA_UNSYNC`), que la console lit pour afficher l'état NTP (ADR-0029) ; sinon, la console lit l'état du démon par son socket d'observation ;
  - conformité de la pile TLS de NTS-KE (rustls, TLS 1.3) et de l'AEAD NTS (AES-SIV-CMAC-256) avec l'ADR-0009 ;
  - mode mono-interface (ADR-0025 § 2) : `edge` sans interface, donc seules les sources internes joignables par `mgmt`.

## Conséquences
- B6 : NTP tranché ; DNS et DHCP restent ouverts.
- Première dépendance réseau de `mgmt` vers `edge` : le lien inter-Enclave devient un objet du modèle de configuration (schéma déclaratif, API, audit).
- Le paquet `ntpd-rs` entre dans l'inventaire de la base minimale (ADR-0012).
