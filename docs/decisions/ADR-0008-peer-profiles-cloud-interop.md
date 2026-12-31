# ADR-0008 — Profils de pairs et interopérabilité cloud

- **Statut** : PROPOSÉ (liste du porteur + ajustements en attente) ; exclusion GW Azure IKEv1 **DÉCIDÉ** (via ADR-0009)
- **Liens** : [ipsec-interop.md](../architecture/ipsec-interop.md)

## Contexte
Une Enclave peut avoir des VPN vers FortiGate, Azure et AWS. Question du porteur : option « compatible CSP » au niveau `default`/Enclave, ou non-support de certains modes ?

## Proposition
- Ni l'un ni l'autre : compatibilité **au niveau tunnel** via **peer profile** ; mode du binding validé contre ses capacités ; TS de `default` adapté par tunnel ; politiques du Perimeter identiques quel que soit le transport ; `require_mode: dedicated` optionnel sur Perimeter.
- Liste du porteur : `default`, `fortinet-fortigate-policy`, `fortinet-fortigate-route`, `stormshield-eva-policy`, `stormshield-eva-route`, `azure-policy`, `azure-route`, `aws-bgp-no-bfd`, `aws-static-route`, `scaleway-bgp`, `custom`.
- Ajustements proposés : traits composables ; suite ANSSI par profil ; versionnage + interop CI ; nommage `vendor-produit-mode` ; `default` → `generic-ikev2` ; `custom` marqué « non validé ».

## Constats (recherche 2026-12-11, à revérifier)
Azure route-based / AWS / Scaleway : une paire de SA → `shared` uniquement. Azure `UsePolicyBasedTrafficSelectors` refuse 0/0. Scaleway S2S : BGP seul, routing policies deny-all. AWS : 0/0 par défaut, 2 tunnels, pas de BFD (à confirmer).

## Décision liée
`azure-policy` = GW **route-based avec `UsePolicyBasedTrafficSelectors`** (IKEv2) ; GW Azure policy-based IKEv1 hors périmètre.

## Révision du 2026-12-31 : suites par défaut (DÉCIDÉ, porteur, A54)
Tout tunnel de sites propose la suite S1 d'[ADR-0009](ADR-0009-crypto-policy.md) ; S2 se choisit par tunnel, explicitement. PROPOSÉ : un futur profil de pair ne pourra désigner que l'une des deux.

D'après la documentation d'Azure, une passerelle de référence Basic n'admet pas de politique IPsec personnalisée : elle ne peut donc pas prendre S1. Tunnels réels à monter avant de figer ces suites dans le code.
