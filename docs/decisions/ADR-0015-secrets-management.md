# ADR-0015 — Gestion des secrets : cloison-secretd, cache scellé, KEK

- **Statut** : cible `cloison-secretd` + cache local scellé obligatoire **DÉCIDÉ** ; schéma de clés **PROPOSÉ** (contre-proposition au schéma du porteur, en attente)
- **Liens** : [security-model.md §1](../architecture/security-model.md)

## Décidé
- Pas de secret en clair au repos ; injection en mémoire (VICI, HAProxy runtime API, include BIRD sur tmpfs).
- `cloison-secretd` (Go, mlock, socket Unix, politique par Enclave, Capsicum) ; OpenBAO source de vérité ; cache avec leases.
- **Cache local scellé toujours requis** (OpenBAO potentiellement injoignable au boot).

## Proposition du porteur
Clé symétrique CBC compilée dans `cloison-secretd` ; 2 slots numérotés ; rotation à chaque release ; rechiffrement à la montée de version ; source externe OpenBAO/Vault optionnelle.

## Contre-proposition [PROPOSÉ]
- Garder la rotation 2 slots + rechiffrement.
- Pas de clé compilée commune (seulement pepper HKDF) ; AEAD AES-256-GCM / ChaCha20-Poly1305 au lieu de CBC.
- DEK → KEK par appliance → facteur de scellement : vTPM / **unseal par le pair du cluster (Shamir, défaut recommandé)** / OpenBAO Transit / mode dégradé (socle seul).
- Standalone : vTPM > KEK lisible seulement par l'uid de `secretd` (ugidfw, securelevel ≥ 2, `schg`, dataset dédié) > unseal opérateur optionnel. Limite : pas de protection contre un snapshot disque sans facteur matériel/externe.
- Locked : aucun secret sur disque ; Flex : fallback fichier chiffré toléré.

## Références
FortiGate CVE-2019-6693, `private-data-encryption` (FortiOS 6.4+), TPM physique uniquement, fuite ~15k configs (janv. 2025).
