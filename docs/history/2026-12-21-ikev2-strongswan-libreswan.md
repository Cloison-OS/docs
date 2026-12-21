# strongSwan ou Libreswan pour CloisonOS : étude comparative IKEv2 (FreeBSD 15.2)

*Étude du 2026-12-21, pièce justificative de l'[ADR-0019](../decisions/ADR-0019-remote-access-vpn.md). Les constats de terrain cités (FortiClient, Libreswan sous Linux) viennent du porteur. Les points non testés sur le banc sont signalés comme tels.*

## 0. Sources de première main lues

Les dépôts ont été clonés en lecture, et les fichiers cités ci-dessous viennent de ces révisions :

| Projet | Révision lue | Date du commit |
|---|---|---|
| strongSwan (`github.com/strongswan/strongswan`, `master`) | `b969ce45d05c` (NEWS en tête : **6.2.0**) | 2026-12-11 |
| Libreswan (`github.com/libreswan/libreswan`, `main`) | `e385be94a1d9` (CHANGES : **v5.5 non publiée**, dernière publiée **5.4.1** du 2026-10-05) | 2026-12-20 |
| FreeBSD (`github.com/freebsd/freebsd-src`, `main` = 16.0-CURRENT) | `8e5e62096c22`, extraits `sys/netipsec`, `sys/netinet/{tcp,udp}.h`, `if_ipsec.4` | 2026-12-21 |
| AOSP, bibliothèque IKE d'Android (`android.googlesource.com/platform/packages/modules/IPsec`) | `5c964bbdc7cd` | 2025-03-20 (le développement d'AOSP n'est plus public en continu : à revérifier) |

Les chemins de fichiers cités sont relatifs à ces dépôts.

---

## 1. Les deux constats du porteur, vérifiés

### 1.1 « Libreswan ne renvoie en mode configuration que l'adresse IP, sans masque ni DNS »

**Le constat est en partie exact. Il mélange une limite du code et une limite de configuration.**

Le code de la réponse CP est dans `programs/pluto/ikev2_cp.c`, fonction `emit_v2CP_response()`. Le serveur Libreswan émet :

| Attribut | Émis ? | Nature de la limite |
|---|---|---|
| `INTERNAL_IP4_ADDRESS` / `INTERNAL_IP6_ADDRESS` (+ longueur de préfixe en v6) | Oui (bail du pool `addresspool=`) | — |
| `INTERNAL_IP4_DNS` / `INTERNAL_IP6_DNS` | **Oui, si `modecfgdns=` est renseigné** | **Configuration**. Un correctif de 5.5 (non publiée) corrige la taille de `INTERNAL_IP6_DNS` : 16 octets et non 17 (#3134, CHANGES). Il y avait donc un bogue réel en IPv6 jusqu'à 5.4.x. |
| `INTERNAL_DNS_DOMAIN` (25, RFC 8598) | **Oui, si `modecfgdomains=` est renseigné** | **Configuration** (IKEv2 depuis la 3.x : « Add support for modecfgdns= and modecfgdomains= like for IKEv1 », CHANGES) |
| `INTERNAL_IP4_NETMASK` | **Non, jamais** | **Code**. Le commentaire « For IKEv4, also emits the mask when needed » d'`emit_v2CP_attribute_cidr()` ne correspond pas au code, qui n'écrit que l'adresse en IPv4. `addresspool=v4/mask` (5.0) ne change rien au CP. |
| `INTERNAL_IP4_SUBNET` / `INTERNAL_IP6_SUBNET` | **Non, jamais** (en IKEv2, ils n'apparaissent que dans `ikev1_xauth.c`) | **Code**. Le tunnel partagé passe uniquement par le rétrécissement des sélecteurs (`leftsubnet=a,b,...` dans une seule Child SA depuis 5.0) |
| `modecfgbanner` | IKEv1 seulement (`ikev1_xauth.c`) | **Code** (sans objet puisque IKEv1 est exclu) |
| NBNS, DHCP, SERVER, P-CSCF, attributs Unity | Non | **Code** |

Sur la portée réelle :
- **Masque.** Le RFC 7296 §3.15.1 fait d'`INTERNAL_IP4_NETMASK` un attribut presque redondant avec `INTERNAL_IP4_SUBNET` (« means roughly the same thing as INTERNAL_IP4_SUBNET… but also implies a link boundary »). La pile IKE d'Android, quand le masque manque, retient l'adresse en /32 (`ChildSessionConfiguration.java`, `IPv4_DEFAULT_PREFIX_LEN`) et fonctionne. L'absence de masque gêne surtout les clients qui en déduisent une route connectée : clients anciens, certains clients propriétaires, et Windows dans son calcul de route par classe. Effet exact à mesurer sur le banc, client par client.
- **DNS.** Si « pas de DNS » a été observé, la cause la plus probable est `modecfgdns`/`modecfgdomains` non renseignés. Autres causes possibles : la connexion de test était en IPv6 avant 5.5 (bogue de longueur ci-dessus), ou le client attendait le DNS par DHCPINFORM (Windows). **À revoir avec la configuration et les traces du test.**
- **Tunnel partagé.** Libreswan l'exprime par les sélecteurs, non par `INTERNAL_IP4_SUBNET`. Windows ignore les sélecteurs et prend ses routes par DHCPINFORM, option 249 (https://docs.strongswan.org/docs/latest/interop/windowsClients.html). Le problème Windows ne dépend donc pas du démon.

**Conclusion.** Pour le DNS et les domaines, une configuration suffit. Pour le masque et `INTERNAL_IP4/6_SUBNET`, un correctif de code est nécessaire. Il est petit : quelques dizaines de lignes dans `emit_v2CP_response()` plus deux options de configuration, et il serait recevable en amont.

### 1.2 « strongSwan répond de façon plus complète, mais ne gère pas TCP »

**Les deux parties sont exactes.**

- **Mode configuration.** strongSwan émet tous les attributs du RFC 7296 et davantage. Le greffon `attr` (`src/libcharon/plugins/attr/attr_provider.c`) prend `address, dns, nbns, dhcp, netmask, server, subnet`, en v4 et v6. Les pools en mémoire chargés par VICI `load-pool` (`src/libcharon/plugins/vici/README.md`, `vici_attribute.c`) prennent aussi `p_cscf`, `split_include`/`split_exclude` (Unity) **et tout type numérique**, donc `25` pour `INTERNAL_DNS_DOMAIN`, comme le documente strongSwan pour iOS (https://docs.strongswan.org/docs/latest/interop/ios.html). Les greffons `dhcp` et `farp` couvrent le cas Windows (DHCPINFORM).
- **TCP.** Les mots `8229`, `9329`, `espintcp` et `TCP_ENCAP` n'apparaissent nulle part dans `src/` de strongSwan au 2026-12-11, et `NEWS` n'annonce aucune fonction TCP jusqu'à 6.2.0. Le mainteneur Tobias Brunner a écrit le 2023-03-01 : « There are currently no plans to do so. If anybody is interested in sponsoring this feature, please contact us. » (https://github.com/strongswan/strongswan/discussions/1566). Aucune réponse plus récente de l'équipe : le dernier message, du 2025-12-10, vient d'un utilisateur. Le ticket historique est https://wiki.strongswan.org/issues/2189.

---

## 2. FreeBSD, le point décisif

### 2.1 Le noyau FreeBSD ne sait pas encapsuler l'ESP dans TCP

Vérifié dans `freebsd-src` `main` (16.0-CURRENT, 2026-12-21), donc *a fortiori* en 15.2 :
- `sys/netipsec/` ne contient aucune encapsulation ESP dans TCP. `xform_tcp.c` traite **TCP-MD5** (RFC 2385), pas le RFC 9329. Il n'y a ni `espintcp` ni `TCP_ULP` dans `sys/netinet/tcp.h`.
- Seule l'encapsulation **UDP** existe : `UDP_ENCAP_ESPINUDP` dans `sys/netinet/udp.h` et `udpencap.c`.
- Algorithmes ESP/AH du noyau : AES-CBC, AES-CTR, AES-GCM-16, AES-GMAC, ChaCha20-Poly1305, HMAC-SHA2-256/384/512, **HMAC-SHA1** et **NULL**. Il n'y a plus de DES ni de 3DES. Pour ADR-0009, un correctif du noyau retirant `SHA1HMAC` et `NULL` est faisable et limité.

**Conséquence : sur FreeBSD, tout ESP-dans-TCP se fait en espace utilisateur**, quel que soit le démon IKE. Il y a deux façons de le faire :
(a) l'ESP entier en espace utilisateur (pile libipsec de strongSwan, interface TUN) ;
(b) un relais qui retire le cadrage TCP et rend au noyau de l'ESP-dans-UDP ordinaire. C'est la piste du § 7.3.

### 2.2 Libreswan sur FreeBSD

- **Code amont.** Le support BSD est réel et récent. Le moteur PF_KEY v2 (`kernel_pfkeyv2.c`, `kernel_pfkeyv2_kame.c`) a remplacé l'ancien `bsdkame` en 4.7. Puis sont arrivés : l'interface IPsec FreeBSD/NetBSD/OpenBSD, en 5.2 (février 2025) ; **le correctif « host-to-host » et « on-demand » sur FreeBSD, en 5.4 (août 2026)** ; une machine de test FreeBSD 14.4 dans le banc KVM (CHANGES ; `testing/kvm/base/freebsd.py`). Le portage repose essentiellement sur un seul développeur, Andrew Cagney. Il se crée et se configure en exécutant `ifconfig` (`kernel_ipsec_interface_freebsd.c` : `server_runv("ifconfig add", …)`, et `freebsd_ipsec_interface_has_cidr()` qui « always true »). La gestion du `reqid` par interface `if_ipsec`, au cœur d'ADR-0006, n'est pas éprouvée en production.
- **TCP sur FreeBSD : non fonctionnel en l'état.** `programs/pluto/iface_tcp.c` appelle `setsockopt(fd, IPPROTO_TCP, TCP_ULP, "espintcp")` après le préfixe `IKETCP`, et **ferme la socket en cas d'échec** (« closing socket; setsockopt(…TCP_ULP, "espintcp") failed »). `TCP_ULP` vaut 31 par défaut s'il n'est pas défini, et FreeBSD n'a pas cette option. Lu dans le code, **l'atout TCP de Libreswan disparaît donc sur FreeBSD**. *Non testé sur le banc* : vérifier avec `listen-tcp=yes` sur FreeBSD 15.2 et un client Libreswan Linux en `enable-tcp=yes`.
- **Le port `security/libreswan` est en retard.** Il est en **4.12_4** alors que l'amont est en 5.4.x, il est **marqué vulnérable dans VuXML**, et il dépend de python3.12 à l'exécution (https://www.freshports.org/security/libreswan/, consulté le 2026-12-21). Il faudrait le reprendre entièrement. Il tire aussi NSS, NSPR, unbound, ldns, libevent et curl.

### 2.3 strongSwan sur FreeBSD

- **Moteurs** `kernel-pfkey` et `kernel-pfroute`. Le code contient des branches `__FreeBSD__` ciblées (`kernel_pfkey_ipsec.c` : NAT-T, SADB_UPDATE des SA mûres, compteurs). Documentation officielle : https://docs.strongswan.org/docs/latest/os/freebsd.html.
- **CI amont sur FreeBSD 15.1 et 14.5** (`.github/workflows/freebsd.yml`).
- **Port `security/strongswan` à jour** : 6.2.0_1 au 2026-12-09, mainteneur `rcm@FreeBSD.org`, options VICI, SWANCTL, ML… (https://www.freshports.org/security/strongswan/). Le port a brièvement activé `KERNELLIBIPSEC` par défaut « for vnet jail support » (2026-08-29), puis en a coupé le chargement (2026-09-12). Il existe donc un signal sur IPsec noyau dans les jails VNET, à vérifier pour les Enclaves.
- **Route-based avec `if_ipsec`** : association par `reqid` (`if_ipsec.4` : `ifconfig ipsec0 create reqid 100`), en production depuis des années chez **OPNsense et pfSense**, tous deux sur FreeBSD avec strongSwan (https://docs.opnsense.org/manual/how-tos/ipsec-s2s-conn-route.html, https://docs.netgate.com/pfsense/en/latest/vpn/ipsec/ipsec-routed.html). Problèmes connus : un `reqid` reste fixe quand une connexion nomade est instanciée plusieurs fois, ce qui empêche « une interface par client » (https://lists.freebsd.org/archives/freebsd-net/2023-April/003187.html) ; une route erronée sous OPNsense 26.7.2 / FreeBSD 15.1 (https://forum.opnsense.org/index.php?topic=52810.0). Pour le nomade, la conception « une interface par reqid » doit donc viser une interface par **pool** ou par **profil**, pas par client.
- **`kernel-libipsec`**, l'ESP en espace utilisateur sur TUN, compile sur FreeBSD (`tun_device.c`, branches `__FreeBSD__`).

**Verdict FreeBSD.** strongSwan est la seule des deux implémentations éprouvée en production sur FreeBSD. Libreswan y est fonctionnel depuis peu, en dépend d'une seule personne, et **sans TCP**.

---

## 3. IKEv2 sur TCP (RFC 8229, devenu RFC 9329)

Le **RFC 9329** (novembre 2022) rend le RFC 8229 obsolète (https://www.rfc-editor.org/rfc/rfc9329.html). Il précise l'interaction avec MOBIKE et fait de TCP un **repli** quand UDP échoue. Le port de référence est 4500/TCP. 443/TCP reste possible par configuration explicite, puisque l'usage n'est pas négocié.

| Implémentation | État au 2026-12-21 | Source |
|---|---|---|
| Libreswan (Linux) | Depuis 4.0 (octobre 2020). `listen-tcp=yes`, `enable-tcp={no,yes,fallback}`, `tcp-remoteport=`. La documentation se réclame du RFC 9329. Elle recommande elle-même `fallback` : « performance over TCP is much less… vulnerable to simply RST resets ». CVE-2026-94453 (UAF « EOF in IKETCP ») corrigée en 5.4.1 et 5.3.3 | `configs/d.ipsec.conf/{setup/listen-tcp,conn/enable-tcp,conn/tcp-remoteport}.xml`, CHANGES |
| Libreswan (FreeBSD) | **Non fonctionnel** (§ 2.2) | `iface_tcp.c` |
| strongSwan | **Absent**, aucun projet de l'équipe | discussion #1566 |
| Noyau Linux | `espintcp` depuis 5.6 (IPv6 ensuite) ; corrections encore en 2026 (UAF à la fermeture) | ticket strongSwan #2189 ; netdev 2026 |
| Noyau FreeBSD | **Absent** | § 2.1 |
| FortiOS / FortiClient | Mode RFC 8229 standard depuis FortiOS 7.4.4, FortiClient ≥ 7.4.1, IKEv2 seulement, `fortinet-esp disable` ; port par défaut 443 ; FortiOS 7.6.5 ajoute IKE sur UDP/443 | https://community.fortinet.com/t5/FortiGate/Technical-Tip-How-to-configure-FortiGate-to-use-TCP/ta-p/313367 ; https://docs.fortinet.com/document/fortigate/7.6.6/administration-guide/351073 |

**Clients du marché (accès nomade) :**

| Client | IKEv2 sur TCP | Remarques |
|---|---|---|
| Windows natif (y compris Always On VPN) | **Non.** UDP 500/4500 seulement. Le repli de Microsoft est SSTP (VPN SSL, exclu) | https://directaccess.richardhicks.com/2019/01/14/always-on-vpn-ikev2-and-sstp-fallback/ ; https://learn.microsoft.com/en-us/windows-server/remote/remote-access/troubleshoot-always-on-vpn. *Aucune annonce Microsoft contraire trouvée.* |
| Android natif (`Ikev2VpnProfile`, module IPsec d'AOSP) | **Non.** Aucune occurrence de `8229`/`9329`/« TCP encap » dans le module | AOSP `packages/modules/IPsec` (révision de 2025, à revérifier) |
| macOS / iOS natifs | **Non vérifié.** Aucune clé de transport ou d'encapsulation trouvée dans les profils IKEv2 publics. Le RFC a pour auteur un ingénieur Apple (T. Pauly), mais rien ne montre une exposition aux profils VPN | https://support.apple.com/guide/deployment/depdeca2fabe/web. **À tester** |
| Application strongSwan (Android, macOS, NetworkManager) | **Non** (c'est charon) | — |
| Client Libreswan / NetworkManager-libreswan (Linux) | **Oui** | — |
| NCP Secure Entry / Enterprise | **Pas de RFC 9329 documenté.** NCP propose **VPN Path Finder**, propriétaire : IPsec dans TCP avec en-tête de type SSL sur 443, qui demande une passerelle NCP ou Juniper | Brochure NCP « product features » ; https://www.ncp-e.com/fileadmin/_NCP/pdf/exclusive/Juniper_Config_Guide_NCP_Path_Finder.pdf |
| FortiClient | Oui face à FortiGate. **Face à un tiers : non vérifié** (EMS, licences, contrôles propres à Forti) | voir plus haut |
| Palo Alto GlobalProtect, Cisco Secure Client, Check Point | Pas de RFC 9329 connu ; repli SSL ou propriétaire (« Visitor Mode ») | *Non vérifié en détail* |

**Constat sur le marché.** Aucun client natif grand public ne fait d'IKEv2 sur TCP. Avec un serveur RFC 9329, les clients utilisables aujourd'hui sont Libreswan sur Linux et, peut-être, FortiClient. Le risque noté dans ADR-0019 est **confirmé et aggravé** : le choix du démon ne règle pas, à lui seul, la question des postes Windows et Android.

---

## 4. Mode configuration et clients natifs

| Besoin | strongSwan | Libreswan | Clients |
|---|---|---|---|
| Adresse IPv4 / IPv6 | oui / oui | oui / oui | tous |
| Masque IPv4 | oui (`netmask`) | **non (code)** | Android : /32 par défaut ; autres : à tester |
| DNS v4 / v6 | oui | oui si configuré (v6 corrigé en 5.5) | Windows, Apple, Android |
| Domaine DNS (25) | oui (attribut numérique) | oui si configuré | iOS ≥ 10.3.1 : DNS partagé (domaine + DNS) ; Windows : suffixe par DHCPINFORM ou profil |
| `INTERNAL_IP4/6_SUBNET` | oui | **non (code)** | Android l'exploite (`mSubnetAddressList`). Windows : routes par DHCPINFORM 249 ou `Add-VpnConnectionRoute`. Apple : sélecteurs et split |
| DHCPINFORM (Windows) | greffons `dhcp` / `farp`, ou serveur DHCP derrière le tunnel | aucun équivalent, serveur DHCP externe nécessaire | Windows |
| Pools injectés par l'API | **VICI `load-pool`** | fichier `ipsec.conf` + `whack` | — |

Contraintes des clients natifs qui touchent les décisions déjà prises :
- **Windows** propose par défaut `modp1024`, SHA-1, 3DES, voire DES et NULL en ESP (page strongSwan Windows citée). Avec ADR-0009 (pas de DH < 2048, pas de SHA-1), le poste Windows doit être configuré par `Set-VpnConnectionIPsecConfiguration` ou par la clé de registre `NegotiateDH2048_AES256=2`. Cette clé propose encore SHA-1 à côté de SHA-2, ce qui est acceptable puisque la passerelle refuse SHA-1. **Windows ne gère pas l'authentification multiple RFC 4739** (même page : « does not currently support … multiple authentication rounds »). Le schéma « certificat puis EAP » d'ADR-0019 est donc impossible avec le client natif Windows : il faut EAP-TLS avec carte à puce seul, ou un client tiers.
- **Apple** : DNS partagé par `INTERNAL_DNS_DOMAIN`. Les certificats ECDSA sont mal acceptés en configuration manuelle, mieux par profil. Les propositions iOS 16.5 et macOS 13.4 sont documentées par strongSwan.

---

## 5. Code, sécurité, compilation

| Critère | strongSwan 6.2.0 | Libreswan 5.4.x / 5.5-dev |
|---|---|---|
| Langage | C | C |
| Taille (lignes `.c`/`.h`, comptage brut) | ≈ 634 000 pour tout `src/`, dont ≈ 217 000 pour `libcharon`+`charon` et ≈ 247 000 pour `libstrongswan` (beaucoup de greffons facultatifs : la surface réelle dépend de la configuration de compilation) | ≈ 212 000 pour `programs`+`lib`+`include`, dont ≈ 136 000 pour `pluto` |
| Architecture | Démon `charon` (ou `charon-systemd`) multithread, greffons ; contrôle par socket VICI ; pas de séparation de privilèges native (capabilities Linux seulement ; `charon-tkm` sépare l'IKE des clés, mais en Ada/SPARK et pour Linux) | Démon `pluto` monoprocessus avec boucle d'événements (libevent) ; contrôle par `whack` sur socket Unix ; helpers lancés par `fork/exec` (`_updown` en sh, `ifconfig` sur BSD) ; crypto par **NSS** |
| CVE dans le journal des versions (indicatif : les deux journaux n'en listent qu'une partie) | 2017 : 3 ; 2018 : 6 ; 2021 : 3 ; 2022 : 1 ; 2023 : 2 ; 2025 : 2 ; **2026 : 30** | 2016 : 2 ; 2019 : 2 ; 2020 : 1 ; 2022 : 1 ; 2023 : 5 ; 2024 : 2 ; **2026 : 10** |
| Nature des CVE de 2026 | 6.0.7, 6.1.0, 6.2.0 : plusieurs « potentially remote code execution » (UAF lors des collisions de rekey, double free sur les identités), contournements (Child SA avant authentification, ID EAP-PEAP/TTLS, parsing d'OID X.509 menant à un contournement d'authentification), plusieurs DoS | Surtout des DoS par déréférencement NULL ; un UAF dans IKETCP ; un contournement IKE_INTERMEDIATE addke (5.5) |
| Analyse | **OSS-Fuzz** (projet présent ; `fuzz/` couvre IKE, certificats, CRL, OCSP, RADIUS, TNC), CodeQL, SonarCloud, CI Linux, FreeBSD, macOS, Windows, Android | CodeQL, Semgrep, gros banc KVM d'interopérabilité ; **pas de projet OSS-Fuzz** (`google/oss-fuzz/projects/libreswan` répond 404) ; annotations `__counted_by__` (5.4) |
| Compiler sans IKEv1 | `--disable-ikev1`, désactivé par défaut à la compilation (« enable deprecated IKEv1 ») ; désactivé par défaut à l'exécution depuis 6.1.0, suppression annoncée | `USE_IKEv1=false`, réparé en 5.5 (« fix USE_IKEv1=false » : à vérifier une fois publié) |
| Compiler sans algorithmes faibles | Greffons `--disable-des/md4/md5/sha1`, mais le greffon `openssl` fournit encore MD5, SHA-1 et 3DES : **correctif ou build OpenSSL restreint nécessaire** ; 3DES et SHA-1 retirés des propositions par défaut en 6.2.0 | `USE_3DES`, `USE_MD5`, `USE_SHA1`, `ALL_ALGS` ; DH2 et DH22 retirés en 5.5 ; NSS fournit néanmoins tout |
| Limite commune | **SHA-1 est imposé par le protocole pour la détection de NAT** (`NAT_DETECTION_*_IP`, RFC 7296 §2.23). On ne peut pas l'exclure de la bibliothèque. La règle d'ADR-0009 doit viser SHA-1 comme algorithme **négociable** (PRF, intégrité, signature), pas comme primitive interne | idem |
| Méthodes EAP | MSCHAPv2, GTC, TLS, TTLS, PEAP, MD5, AKA/SIM, **RADIUS** (proxy), dynamic | **EAP-TLS seulement** (`ikev2_eap.c`), ni RADIUS, ni GTC, ni TTLS |
| RFC 4739 (authentification multiple) | **Oui** (`remote-1`/`remote-2` dans swanctl ; ajouté à charon-nm en 6.2.0) | **Non** (aucune occurrence) |
| Post-quantique | ML-KEM (6.0+, greffon `ml`), ML-DSA (6.2.0), RFC 9370 | ML-KEM-768 (5.4, NSS ≥ 3.118.1), RFC 9370, PPK |

**Lecture.** Le nombre de CVE de 2026 est très élevé des deux côtés, avec un net pic de signalements (audits outillés, fuzzing). La surface de strongSwan est plus grande, mais elle se réduit beaucoup à la compilation (greffons). Les moyens de détection de strongSwan sont plus solides (OSS-Fuzz). Pour CloisonOS, la seule réponse raisonnable est un **build minimal** : IKEv2, `openssl`, `vici`, `kernel-pfkey`, `kernel-pfroute`, `eap-radius`, `eap-tls`, `x509`, `pem`, `pkcs1`, `nonce`, `random`, `attr` si besoin. Pas de `stroke`, de `ha`, de `tnc`, de `eap-peap`, de `eap-ttls` (côté serveur, sauf besoin), ni de `hash-and-url`. Ce build minimal aurait évité une bonne partie des CVE de 2026 (`ha`, `tnc`/`pt-tls`, `eap-aka`, IKEv1, `gmp`/`botan`…).

---

## 6. Maturité, gouvernance, licence

| | strongSwan | Libreswan |
|---|---|---|
| Propriété et soutien | Droits de propriété intellectuelle **acquis par secunet Security Networks AG en juin 2022** ; mainteneurs Tobias Brunner (codelabs GmbH) et Andreas Steffen (strongSec GmbH) ; secunet et codelabs sont les principaux sponsors (https://www.strongswan.org/about.html). secunet est un fournisseur allemand de défense et de chiffrement (SINA) : un acteur européen, gage de pérennité | Projet communautaire. Red Hat le livre dans RHEL : RHEL 10 a la 5.2 puis la 5.3, avec des errata de sécurité RHEL réguliers en 2026 (https://issues.redhat.com/browse/RHEL-81045, https://access.redhat.com/errata/RHSA-2026:89923). Contributeurs Red Hat : Daiki Ueno, Ondrej Moris. Employeur d'Andrew Cagney : **non vérifié** |
| Activité sur 12 mois (au 2026-12-21) | 693 commits, 26 auteurs, **Tobias Brunner : 615 (≈ 89 %)** | 2 564 commits, 36 auteurs, **Andrew Cagney : 2 148 (≈ 84 %)** ; Paul Wouters : 105 |
| Facteur bus | **≈ 1 des deux côtés** | idem |
| Cadence | 6.0.0 → 6.2.0 ; correctifs de sécurité rapides (6.0.7, 6.1.0, 6.2.0 en 2026) ; le port FreeBSD suit sous quelques jours | 5.0 (2024-04) → 5.4.1 (2026-10-05), branche 5.3.x maintenue en parallèle |
| Licence | GPLv2+ (sauf les greffons des/md4/md5, sous licences propres) ; la bibliothèque Go officielle VICI `strongswan/govici` est sous **MIT** | GPLv2+ |

**GPL et distribution sous BSD-2-Clause.** Livrer un démon GPL comme programme séparé dans une distribution BSD est une **agrégation**, comme pour OPNsense et pfSense. Les obligations portent sur le démon : fournir ses sources et celles de nos correctifs, sous GPL. Le plan de contrôle Go parle à charon par socket (VICI) au moyen de `govici` (MIT) : il n'y a pas d'édition de liens avec du code GPL, et le code CloisonOS reste sous BSD-2-Clause. Avec Libreswan, `whack` est aussi un programme séparé, et la situation est la même. *Ceci n'est pas un avis juridique.*

**Santé à 5 ans.** strongSwan est porté par un propriétaire industriel européen, a une base installée massive (OPNsense, pfSense, Android, nombreux équipementiers), et le port FreeBSD est actif. Libreswan a le soutien de Red Hat pour Linux, mais **pas de motivation commerciale connue pour FreeBSD**.

---

## 7. API de contrôle et secrets en mémoire

- **strongSwan / VICI** : `load-conn`, `load-key`, `load-token` (PKCS#11), `load-shared` (PSK et secrets EAP), `load-pool`, `load-authority`, plus les évènements, tout en mémoire, sans fichier (`src/libcharon/plugins/vici/README.md`). Le client Go officiel `govici` est sous MIT. Cela correspond exactement à ADR-0019 et B5.
- **Libreswan** : `whack` crée les connexions à la volée, mais **les secrets restent dans des fichiers**. Les PSK sont dans `ipsec.secrets`, relus par `--rereadsecrets`. Les clés privées et les certificats sont dans la **base NSS sur disque** (`/usr/local/etc/ipsec.d`). On ne trouve pas d'injection de PSK ou de clé par la socket de contrôle (`programs/whack/whack.c` : uniquement `--listpsks`, `--rereadsecrets`). Pour tenir la décision « secrets en mémoire », il faudrait un tmpfs plus un fichier éphémère, ou un module PKCS#11 servi par `cloison-secretd`. C'est faisable, mais c'est un écart par rapport à la décision.

---

## 8. Interopérabilité site à site

Les deux implémentations sont des IKEv2 généralistes et toutes deux interopèrent avec AWS, Azure (route-based et `UsePolicyBasedTrafficSelectors`), GCP et les pare-feu (Fortinet, Palo Alto, Stormshield).
- strongSwan a pour lui une très large base sur FreeBSD (OPNsense, pfSense) et une documentation d'interopérabilité fournie (https://docs.strongswan.org, section « Interoperability »). Les fiches des fournisseurs cloud citent souvent strongSwan.
- Libreswan est le démon IPsec de RHEL et a un banc d'interopérabilité automatisé (KVM, OpenBSD `iked`…), mais **sur Linux**.
- **Pour le site à site, le facteur limitant est FreeBSD et ADR-0009, pas le démon.** Il faut vérifier, profil par profil (ADR-0008), que le pair accepte des suites ANSSI sans SHA-1 ni DH < 2048 (en particulier les anciennes passerelles Azure en `GCMAES256`/`DHGroup24`, à revérifier). Il faut aussi vérifier le TS 0/0 et le `reqid` par `if_ipsec`.
- *Aucune campagne d'interopérabilité n'a été menée dans cette étude.* À faire sur le banc dans la CI d'interopérabilité prévue par A5.

---

## 9. Pistes pour concilier TCP et mode configuration complet

### 9.1 strongSwan avec RFC 9329 en amont
- **État** : rien en cours (§ 1.2). L'équipe attend un sponsor.
- **Faisabilité** : sur Linux, côté charon, il faut une socket TCP, le cadrage, la gestion des sessions et `espintcp` via netlink. Sur FreeBSD, il n'y a pas d'`espintcp` : il faut soit `kernel-libipsec` (ESP en espace utilisateur dans charon, peu performant, monothread), soit un relais (§ 9.3).
- **Avantages** : un seul composant ; amont commun. Ce serait aussi **la seule voie qui apporte TCP aux clients strongSwan (Android, Linux NetworkManager, macOS)**, donc qui crée l'écosystème de clients qui manque aujourd'hui.
- **Risques et coût** : délai et prix d'un développement financé, dont nous ne maîtrisons pas le calendrier. Nouveau code C exposé (Libreswan a déjà eu un UAF dans IKETCP).
- **À faire** : contacter strongSwan, **par le porteur et non par cet agent**, pour un devis de sponsoring RFC 9329 couvrant charon (serveur et client) et l'application Android.

### 9.2 Libreswan avec un mode configuration complété
- **Correctif** : émettre `INTERNAL_IP4_NETMASK` et `INTERNAL_IP4/6_SUBNET` (nouvelle option, par exemple `modecfgsubnets=`, ou réutiliser `leftsubnet=`). Coût faible, et l'amont est probablement réceptif.
- **Mais cela ne règle pas le reste sur FreeBSD** : pas de TCP (pas d'`espintcp`), port obsolète et vulnérable, **pas de RFC 4739, EAP-TLS seulement, pas de RADIUS** (donc ni TOTP par EAP-GTC ni privacyIDEA), pas d'injection de secrets en mémoire. Il faudrait aussi développer un équivalent d'`espintcp` (noyau FreeBSD ou relais), ce qui revient au § 9.3, et l'authentification multiple.
- **Verdict** : coût total le plus élevé, contraire à trois décisions déjà prises. Non recommandé.

### 9.3 Relais RFC 9329 en Go devant strongSwan (futur `cloison-iketcpd`, nom à arrêter)

**Principe.** Après le champ de longueur de 16 bits, le contenu d'un flux RFC 9329 est **exactement** la charge d'un datagramme UDP/4500 : l'IKE précédé du marqueur non-ESP de 4 octets à zéro, ou l'ESP qui commence par le SPI. Le relais :
1. accepte la connexion TCP (443 ou 4500), attend le préfixe `IKETCP` et vérifie que le premier message est un `IKE_SA_INIT` valide (en-tête IKEv2, type d'échange 34) avant d'accepter de l'ESP ;
2. associe à chaque session TCP une socket UDP locale (adresse interne dédiée et port propre) et envoie chaque message comme datagramme vers `charon:4500` ;
3. relaie en sens inverse les datagrammes reçus sur cette socket : l'IKE vient de charon, l'**ESP-dans-UDP est produit par le noyau**, puisque charon voit un pair derrière NAT et que le noyau encapsule en UDP. Le relais les préfixe de leur longueur et les écrit dans le flux TCP ;
4. jette les keepalives NAT-T (datagramme d'un octet `0xFF`). Le RFC 9329 les interdit sur TCP, et Libreswan les coupe aussi (`.send_keepalive = false` dans `iface_tcp.c`).

**Avantages :**
- le noyau garde le chiffrement ESP, avec l'offload `ipsec_offload.c` et `if_ipsec` ; **le relais ne voit aucune clé** ;
- le relais, en Go donc sûr en mémoire, ne fait qu'un cadrage trivial ;
- strongSwan reste inchangé (amont pur) ; le mode configuration est complet ; VICI, RFC 4739 et EAP-RADIUS sont conservés ;
- seule option **faisable dès maintenant sur FreeBSD 15.2** sans toucher au noyau ;
- même modèle que le relais L4 déjà validé pour l'API (A20) et que `cloison-*`.

**Points délicats, à valider sur le banc :**
- *Adresse réelle du client* : charon voit l'adresse du relais. Il faut donc que le relais journalise la correspondance (session ↔ IP:port réel) et que le plan de contrôle l'utilise, pour l'audit, CrowdSec et l'attribut RADIUS `Calling-Station-Id`. Une adresse interne par session (par exemple une ULA `/64` sur la loopback de la jail) facilite la corrélation dans les journaux de charon. Le filtrage par IP source se fait au relais et dans pf.
- *NAT-T forcé* : `encap = yes` dans le profil TCP. La détection de NAT le déclenchera de toute façon, puisque l'adresse ne correspond pas.
- *MOBIKE et bascule UDP ↔ TCP* (RFC 9329 §§ 7 et 8) : un changement de session TCP se présente à charon comme un changement de port. À tester avec chaque client.
- *Performances* : copies en espace utilisateur, et effondrement TCP-dans-TCP. C'est inhérent à la technique : Libreswan lui-même recommande `fallback`. Le débit attendu tient dans quelques centaines de Mb/s par cœur, **chiffre non mesuré** : à mesurer.
- *Déni de service* : limites de sessions par IP, délai avant le premier `IKE_SA_INIT`, contre le Slowloris, et taille maximale des messages. Les cookies IKEv2 de charon protègent l'aval.
- *TLS facultatif* : le RFC 9329 autorise un habillage TLS pour traverser les mandataires. Le relais peut le faire avec la pile TLS de CloisonOS. Le 443 du WAN ne doit pas entrer en conflit avec l'API, qui écoute sur `mgmt`.
- *Emplacement* : dans la jail ou l'Enclave qui porte charon, ou reliée à elle par epair, pour que la socket UDP locale atteigne charon. À aligner avec ADR-0025.

**Coût.** Quelques milliers de lignes de Go, plus des tests de fuzzing du cadrage et des tests d'interopérabilité. C'est un composant CloisonOS à maintenir, au même titre que `cloison-snmpd` et `cloison-ntpd`.

**Limite.** Le relais résout le côté serveur, **pas l'absence de clients RFC 9329** (§ 3).

### 9.4 Autres pistes
- **IKE sur UDP/443.** charon accepte des ports IKE et NAT-T non standard (`charon.port`, `charon.port_nat_t`). Une adresse WAN dédiée écoutant en UDP/443 passe les réseaux qui laissent sortir QUIC. FortiOS 7.6.5 l'a aussi introduit. **Coût quasi nul**, mais les clients natifs Windows et Apple ne permettent pas de changer le port, contrairement à l'application strongSwan. Ce complément est utile, mais il ne remplace pas TCP.
- **ESP-dans-TCP dans le noyau FreeBSD** (équivalent d'`espintcp` dans `netipsec`). C'est la solution la plus performante, mais c'est un gros chantier en C noyau, à faire accepter par FreeBSD (le développeur IPsec historique est ae@). Le risque de sécurité est porté dans le noyau. **À envisager à long terme seulement**, si le relais devient un goulet.
- **`kernel-libipsec` de strongSwan + TCP dans charon.** Pas de relais, mais tout l'ESP passe en espace utilisateur dans charon, en C : performances faibles et surface plus grande. Moins bon que le § 9.3.
- **OpenIKED (portable)** : il existe un port FreeBSD, mais aucune trace de RFC 9329 n'a été trouvée, et des échecs d'interopérabilité sont rapportés (https://forums.freebsd.org/threads/openiked.59448/). Non retenu.
- **Client fourni ou recommandé.** Pour Windows, l'état du marché impose de choisir et de qualifier un client compatible RFC 9329, ou de **financer le support TCP dans les clients strongSwan** (§ 9.1). C'est la question de produit la plus importante, et elle est indépendante du démon.

---

## 10. Recommandation

**Garder strongSwan** comme démon IKEv2 de CloisonOS, et **ajouter l'IKEv2 sur TCP par un relais RFC 9329 en Go** devant charon. **Ne pas retenir Libreswan.**

Raisons, par ordre de poids :
1. **FreeBSD.** strongSwan y tourne en production depuis des années (OPNsense, pfSense), avec un port à jour et une CI amont. Le port Libreswan est en 4.12, vulnérable, et la prise en charge BSD de la 5.x est jeune et repose sur une seule personne.
2. **L'avantage TCP de Libreswan n'existe pas sur FreeBSD** : il dépend d'`espintcp`, propre à Linux, et la socket est fermée en cas d'échec. Les deux projets partent donc à égalité sur TCP, et la solution passe dans les deux cas par l'espace utilisateur.
3. **Décisions déjà prises** : RFC 4739, EAP-RADIUS pour TOTP, injection des secrets par VICI, mode configuration complet. strongSwan les satisfait toutes, Libreswan aucune sans développement.
4. **Pratiques de sécurité** : OSS-Fuzz, build modulaire qui réduit la surface, propriétaire industriel européen. Contrepartie : un volume de CVE élevé en 2026, d'où le build minimal et la veille des correctifs.

### Plan par étapes
1. **Banc FreeBSD 15.2** :
   - strongSwan 6.2.0 en build minimal (IKEv2 seul, `--disable-ikev1`, sans `stroke`, `ha`, TNC ni EAP serveur inutiles) dans une jail VNET ;
   - `if_ipsec` avec `reqid` ;
   - profils ADR-0009 ;
   - interopérabilité AWS, Azure, GCP, Scaleway, OVHcloud, FortiGate et Palo Alto (ADR-0008, A5).
   Vérifier au passage l'IPsec noyau dans les jails VNET (signal du port en août et septembre 2026).
2. **Nomade en UDP** : RFC 4739 (certificat puis EAP-RADIUS vers privacyIDEA) ; pools par VICI avec DNS, domaine (25), `subnet` et `netmask` ; Windows via DHCPINFORM (greffon `dhcp` ou serveur derrière le tunnel) et configuration IPsec renforcée par PowerShell ; Apple par profil `.mobileconfig` ; Android natif et application strongSwan. Mesurer la tenue de chaque client face aux suites ANSSI.
3. **Complément peu coûteux** : IKE et NAT-T sur **UDP/443**, sur une adresse dédiée.
4. **Prototype du relais RFC 9329 en Go** : cadrage, validation du premier `IKE_SA_INIT`, une socket UDP par session, abandon des keepalives, limites anti-DoS, journal de corrélation. Fuzzing du cadrage. Mesures de débit et de latence. Client de test : Libreswan Linux en `enable-tcp=yes`. Puis FortiClient ≥ 7.4.1 face au relais, en mode RFC 8229 standard.
5. **Côté clients**, en parallèle :
   - demander à strongSwan (secunet, codelabs) un devis de sponsoring RFC 9329 dans charon, côté client et côté serveur Linux, et dans l'application Android. Contact à prendre par le porteur ;
   - qualifier ou écarter NCP (Path Finder propriétaire) et FortiClient face à un tiers ;
   - tester le comportement natif d'Apple.
6. **Conformité** (ADR-0009) : établir la liste des algorithmes jamais compilés pour strongSwan (correctif du greffon `openssl` ou build OpenSSL restreint), pour le noyau (retrait de `SHA1HMAC` et `NULL` dans `netipsec`) et pour les propositions. Documenter l'exception protocolaire de SHA-1 pour la détection de NAT.
7. **Mettre à jour ADR-0019 et la question B4** : RFC 9329 au lieu de 8229 ; relais ; absence de RFC 4739 sur Windows natif.

---

## 11. Points non vérifiés et moyen de les lever

| Point | Comment le vérifier |
|---|---|
| Libreswan, TCP sur FreeBSD : échec effectif de `setsockopt(TCP_ULP)` | Banc : Libreswan 5.4.x compilé depuis les sources sur FreeBSD 15.2, `listen-tcp=yes`, client Libreswan Linux |
| Origine exacte du « pas de DNS » observé chez Libreswan | Relire la configuration du test (`modecfgdns`, `modecfgdomains`, version, IPv6) et la trace `ikev2` |
| Effet de l'absence de masque sur Windows, Apple, NCP et FortiClient | Banc avec Libreswan Linux (UDP) et chacun des clients |
| Apple natif et RFC 9329 | Documentation des profils Apple les plus récents, plus une capture réseau d'un client iOS/macOS avec UDP bloqué |
| NCP et RFC 9329 standard (hors Path Finder) | Notes de version NCP les plus récentes, ou question au support NCP |
| FortiClient face à une passerelle non Fortinet en TCP | Banc avec le relais |
| Débit du relais Go et effets TCP-dans-TCP | Mesures iperf à travers le relais, avec pertes simulées |
| IPsec noyau dans les jails VNET sur 15.2 (signal du port strongSwan d'août et septembre 2026) | Banc : charon `kernel-pfkey` dans une jail VNET, SA et `if_ipsec` dans la jail |
| Exhaustivité des CVE (les journaux ne les listent pas toutes) | Croiser avec cve.org/NVD et les avis de sécurité de chaque projet |
| Android natif : absence de TCP dans les versions 2026 (révision AOSP de 2025 lue) | Notes de version Android et API `Ikev2VpnProfile` à jour |
| Employeur d'Andrew Cagney et soutien réel de Red Hat à Libreswan | Pages du projet et CREDITS ; secondaire vu la recommandation |
| Interprétation de la GPL | Avis du conseil juridique (pratique alignée sur OPNsense et pfSense) |
