# Interopérabilité IPsec : clouds et profils de pairs

## 1. Constat sur les VPN cloud (recherche du 2026-12-11, à revérifier)

Les trois offres sont route-based avec **une seule paire de SA par tunnel** : `default` en 0/0 et `shared` fonctionnent ; **`dedicated` est impossible**. `dedicated` est réservé aux pairs appliance (FortiGate, Stormshield, Palo Alto, OPNsense, strongSwan…).

### Azure VPN Gateway
- Route-based (standard) : TS any-to-any 0/0, une SA ; BGP sur APIPA 169.254.21.x / 169.254.22.x.
- Option **`UsePolicyBasedTrafficSelectors`** : Azure propose des TS précis (produit préfixes locaux × distants) et **refuse le 0/0** → TS de `default` dégradé automatiquement (préfixe du pair ↔ `203.0.113.254/32`), sinon le tunnel ne monte pas.
- GW Azure **policy-based** (IKEv1 uniquement) : **hors périmètre** (DÉCIDÉ, conséquence de la politique crypto).

### AWS Site-to-Site VPN
- Local/Remote network CIDR = 0.0.0.0/0 par défaut ; une paire de SA par tunnel → `shared` uniquement.
- 2 tunnels par connexion, /30 en 169.254.0.0/16 ; statique ou BGP (BGP obligatoire avec Cloud WAN / Concentrator). BFD non supporté à notre connaissance → DPD + timers BGP.

### Scaleway Site-to-Site VPN
- IKEv2, **BGP uniquement** (pas de statique), 2 gateways multi-AZ, IPv4/IPv6.
- Routing policies : tout bloqué par défaut.
- TS non documentés ; modèle fortement indicatif de route-based 0/0 (non vérifié). BFD non documenté.

## 2. Compatibilité portée par le tunnel [PROPOSÉ]

- Pas d'option « compatible CSP » au niveau Enclave ni Perimeter (option rejetée en revue, non contestée).
- Le **tunnel** déclare les capacités du pair via un **peer profile** ; le **binding** choisit le mode, **validé contre ces capacités** (ex. `dedicated` sur AWS → refus à la déclaration).
- Le TS de `default` s'adapte par tunnel (0/0 ou dégradé).
- Les politiques, NAT, routes et exposures du Perimeter sont **identiques quel que soit le transport** ; seule la mécanique de séparation diffère.
- Exception : `require_mode: dedicated` sur un Perimeter.

> Position produit : « Tout est supporté partout, dans la limite des capacités du pair. Ces limites sont connues, vérifiées par l'API et jamais découvertes en production. »

Exemple : Enclave « Agences », Perimeter « Partenaire-X » joint par FortiGate (`dedicated`), AWS (`shared`), Azure (`shared`).

## 3. Profils de pairs

### Liste proposée par le porteur [PROPOSÉ — en attente de validation des ajustements]

`default`, `fortinet-fortigate-policy`, `fortinet-fortigate-route`, `stormshield-eva-policy`, `stormshield-eva-route` (coquille « stromshield » dans l'original), `azure-policy`, `azure-route`, `aws-bgp-no-bfd`, `aws-static-route`, `scaleway-bgp`, `custom`.

Principe accepté : étendre la liste à tous les pairs testés, même équivalents ; templates préconfigurés et prévalidés.

### Ajustements proposés [PROPOSÉ]

1. **Composition par traits** : `ts: any|specific`, `child_sa: single|multi`, `routing: bgp|static`, `bfd: on|off`, `crypto_suite` ; les profils équivalents référencent les mêmes traits.
2. **Suite crypto ANSSI par profil** : S1 par défaut, S2 sur choix explicite (DÉCIDÉ le 2026-12-31, [ADR-0009](../decisions/ADR-0009-crypto-policy.md)) ; `anssi-ikev2-default` désigne S1 dans l'esquisse ci-dessous. (La première formulation « meilleure suite acceptée par le pair, écart documenté » est **REMPLACÉE** par la décision « pas de dégradation : pair non conforme refusé ».)
3. **Versionnage** (ex. `fortinet-fortigate-route@7.4`) + **scénario d'interop CI** par profil (montée du tunnel, sonde `.254`, BGP). Un profil sans test vivant n'est plus « prévalidé ».
4. **Nommage `vendor-produit-mode`** : `aws-vpn-bgp`, `aws-vpn-static`, `azure-vpngw-route`, `azure-vpngw-policy`, `scaleway-s2s-bgp`, `stormshield-sns-route`… ; `aws-bgp-no-bfd` → `aws-vpn-bgp` (BFD off = trait) ; **`default` → `generic-ikev2`** (confusion avec le Perimeter `default`).
5. **`custom`** : tous traits ouverts, tunnel marqué **« non validé »** dans l'audit et les rapports de conformité.

Esquisse indicative (non validée) :

```yaml
peer_profiles:
  aws-vpn-bgp@2026:
    traits: { ts: any, child_sa: single, routing: bgp, bfd: off }
    crypto_suite: anssi-ikev2-default
    default_ts: any            # 0/0
  azure-vpngw-policy@2026:
    traits: { ts: specific, child_sa: single, routing: bgp, bfd: off }
    crypto_suite: anssi-ikev2-default
    default_ts: probe-degraded # <peer>/32 <-> 203.0.113.254/32
  fortinet-fortigate-route@7.4:
    traits: { ts: any, child_sa: multi, routing: bgp, bfd: on }
    crypto_suite: anssi-ikev2-default
```
