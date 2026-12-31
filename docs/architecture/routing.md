# Routage : BGP, BFD, FIB

Statut global : **PROPOSÉ** (étagement), sauf la parenté Enclave → Tunnels/BGP/BFD qui est **DÉCIDÉ**.

## 1. Problème

BGP/BFD est lié au tunnel (la session monte et tombe avec lui) alors que le porteur veut que les **Perimeters portent les éléments de routage**. Solution : séparer **la session** (transport) de **la portée des routes**.

## 2. Trois niveaux

| Niveau | Porte |
|---|---|
| **Enclave** | Identité de routage : ASN local, router-id ; **profils BFD** (intervalles, multiplicateur) et **profils BGP** réutilisables (timers, authentification TCP-AO/MD5, max-prefix). |
| **Tunnel** | La **session** : voisin BGP (adresse de transit dans le tunnel, /31), ASN distant, profil BGP et profil BFD appliqués. |
| **Binding** | La **portée des routes** : **import** (préfixes appris acceptés dans la FIB du Perimeter ; défaut = `remote_prefixes` du binding) ; **export** (ce que le Perimeter annonce ; défaut = `exposures` post-BINAT) ; local-pref, communities, préférence entre tunnels redondants. |

## 3. Implémentation BIRD2

```
session BGP (tunnel) ──► table bird du tunnel
                              │ pipe filtré (binding A) ──► table Perimeter A ──► kernel ──► FIB A
                              │ pipe filtré (binding B) ──► table Perimeter B ──► kernel ──► FIB B
```

Une même session alimente plusieurs Perimeters sans fuite : c'est la « portée de diffusion » voulue.

## 4. Où vit la session en `dedicated`

- **Défaut** : une session par tunnel, dans la **SA de `default`** (plan de contrôle, /31 de transit) — conséquence directe du modèle « les tunnels ne quittent jamais `default` ».
- **Option** : une session **par binding**, chacune dans sa SA : cloisonnement jusqu'au plan de contrôle (deux entités du pair ne partagent même pas BGP).

## 5. Sonde et BGP

La sonde `203.0.113.254/32` doit être **annoncée en BGP** depuis `default` et **acceptée par les filtres du pair** (routing policies Scaleway, propagation AWS, Azure), sinon le ping échoue sur un tunnel sain. Attention aux filtres bogons (TEST-NET) : surcharge possible par Enclave.

## 6. Contraintes

- `net.fibs` se relève à chaud dans une jail VNET, jamais à la baisse : pool par Enclave, allocation par l'API.
- Une **FIB par interface LAN** (DÉCIDÉ le 2026-12-31, [ADR-0005](../decisions/ADR-0005-perimeter.md)) : dans le schéma du § 3, « table Perimeter » et « FIB » se lisent par LAN cité.
- Un même réseau distant par deux tunnels d'un Perimeter est refusé dans le MVP ; la préférence entre tunnels redondants viendra avec BGP ou une priorité déclarée.
- AWS VPN : pas de BFD (à confirmer) → DPD + timers BGP.
- Scaleway S2S : BGP uniquement ; routing policies deny-all par défaut ; BFD non documenté.
