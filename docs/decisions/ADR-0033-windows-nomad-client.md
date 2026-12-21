# ADR-0033 — Client nomade Windows : cœur strongSwan, Wintun, interface légère

- **Statut** : architecture (piste « strongSwan ») et authentification par certificat pour démarrer **DÉCIDÉ** (2026-12-21, porteur) ; réalisation et estimation **PROPOSÉ** ; méthode d'authentification cible **OUVERT** (seconde partie)
- **Liens** : [ADR-0019](ADR-0019-remote-access-vpn.md) (VPN nomade, exigences du client), [ADR-0009](ADR-0009-crypto-policy.md) (RFC 7427, méthode 1 refusée), [ADR-0018](ADR-0018-authentication.md) (authentification), [ADR-0026](ADR-0026-secret-generation-mini-pki.md) (mini-PKI), [ADR-0022](ADR-0022-tooling-names.md) (noms), [étude strongSwan / Libreswan](../history/2026-12-21-ikev2-strongswan-libreswan.md)

## Contexte
Un client nomade doit réunir trois capacités (ADR-0019) :
- signature RFC 7427 en SHA-2 ;
- IKEv2 sur TCP (RFC 9329), ou UDP, au choix explicite ;
- mode configuration avec au moins l'adresse, le masque et le DNS.

Aucun client identifié ne les réunit :
- les clients natifs ne font pas de TCP ;
- FortiClient VPN gratuit ne signe qu'en méthode 1, SHA-1 (banc Cloison-OS/lab#2, ADR-0009).

Pistes étudiées :

| Piste | Effort estimé | Retenue |
|---|---|---|
| 1. Client entièrement nouveau (IKEv2, ESP en espace utilisateur, interface) | 12 à 18 personnes-mois, puis environ une personne à plein temps en maintenance | non |
| **2. Cœur strongSwan, Wintun, interface légère** | **4 à 7 personnes-mois** (détail ci-dessous) | **oui** |
| 3. Client commercial | quelques semaines de banc | non (choix du porteur) |

## Décision (DÉCIDÉ 2026-12-21)
1. **Le client Windows repose sur le cœur de strongSwan** (charon, en service Windows), et non sur le client IKEv2 natif de Windows (IKEEXT).
   - Le cœur est éprouvé : RFC 7427, EAP, authentification multiple RFC 4739, mode configuration.
   - C'est le même cœur que le serveur `cloison-ikev2d` (ADR-0019) : correctifs, veille et interopérabilité sont mutualisés.
2. **ESP en espace utilisateur avec Wintun**, la carte réseau virtuelle signée du projet WireGuard. Windows, comme FreeBSD, ne sait pas mettre l'ESP dans TCP. Le module ESP en espace utilisateur de strongSwan (`kernel-libipsec`, déjà utilisé par son application Android) et Wintun portent les deux transports, sans pilote noyau à écrire ni à faire signer.
3. **Interface graphique légère** : icône de la barre des tâches, import du profil, connexion et déconnexion, état et journaux. Elle pilote le service par VICI.
4. **Authentification, première étape : certificat seul**, en signature RFC 7427 SHA-256 ou plus, clé non exportable. C'est la méthode déjà éprouvée, qui permet de démarrer vite. La méthode cible fait l'objet d'une seconde partie.

## Réalisation (PROPOSÉ)
- **Transport TCP** : réutiliser **`cloison-ikev2-tcpd`** (Rust, Cloison-OS/helpers#5) **en mode client**, en relais local. charon parle UDP en local au relais, qui transporte l'IKE et l'ESP en TCP (RFC 9329) jusqu'à la passerelle. C'est le même code que côté serveur, sans correctif dans charon, et le financement de la RFC 9329 dans strongSwan n'est plus nécessaire pour le client.
- **Clé du certificat** : strongSwan sait utiliser une carte à puce par PKCS#11. Pour une clé non exportable du magasin Windows, il faut **un module d'accès aux clés du magasin (API CNG) à écrire**. C'est le principal développement propre au client.
- **Interface** : processus séparé du service, sans privilège, langage à arrêter (Rust de préférence, cohérent avec la chaîne de compilation).
- **Livraison** :
  - installeur MSI signé (certificat de signature de code) ;
  - déploiement par GPO ou Intune ;
  - import de profil sans secret ;
  - mises à jour signées.
- **Nom** : selon la règle de l'ADR-0022, à arrêter, par exemple `cloison-nomade`.

### Estimation grossière (une équipe expérimentée)

| Lot | Personnes-mois |
|---|---|
| charon sous Windows, ESP en espace utilisateur, Wintun | 1,5 à 2,5 |
| Module d'accès aux clés du magasin Windows (CNG) | 1 à 1,5 |
| Relais TCP en mode client (réutilisation de `cloison-ikev2-tcpd`) | 0,5 à 1 |
| Interface légère | 1 à 1,5 |
| Installeur, signature, déploiement, mises à jour | 0,5 à 1 |
| Tests, interopérabilité, durcissement | 1 |
| **Total** | **environ 4 à 7** (à affiner après un prototype) |

À ajouter : un audit de sécurité externe (30 à 60 k€) et un certificat de signature de code.

## Risques
- **Portage Windows de strongSwan** : moins répandu que sous Linux et BSD. La maturité de `kernel-libipsec` et de l'intégration réseau sous Windows est à valider par un prototype.
- **Débit** : l'ESP en espace utilisateur, et le TCP dans TCP en mode TCP, le limitent. C'est acceptable pour un accès nomade, à mesurer.
- **Licences** :
  - strongSwan est sous GPLv2 : le client qui l'embarque est distribué sous GPLv2, ou sous licence commerciale de l'éditeur ;
  - l'interface, processus séparé qui communique par VICI, peut rester sous BSD-2-Clause, sous réserve d'une vérification juridique ;
  - Wintun est redistribuable selon sa propre licence, à vérifier.
- **Postes gérés** : contrôle d'application, SmartScreen et antivirus, d'où une signature de code et une réputation à établir.

## Seconde partie : méthode d'authentification cible (OUVERT)
Le certificat seul ne constitue qu'un facteur (possession). Options à arbitrer :
1. **Certificat sur carte à puce ou clé PIV, avec code PIN.** Deux facteurs, sans infrastructure de plus.
2. **Certificat puis EAP avec TOTP** (RFC 4739), par RADIUS. C'est la cible proposée dans l'ADR-0019.
3. **Certificat de courte durée** délivré par la mini-PKI (ADR-0026) après une connexion forte (OIDC avec passkey ou TOTP), avec une clé générée dans la puce TPM du poste. C'est résistant à l'hameçonnage, sans saisie à chaque connexion.

Écartés : mot de passe seul ; EAP-MSCHAPv2 (MD4, DES, ADR-0009).
