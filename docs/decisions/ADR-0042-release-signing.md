# ADR-0042 — Signature des images : deux clés matérielles

- **Statut** : clé propre aux images, deux YubiKey 5 au format NFC, une clé privée distincte dans chacune, images à signer **DÉCIDÉ** (2026-12-28, porteur, A47) ; procédure détaillée **PROPOSÉ**, à valider lors de la répétition
- **Liens** : [ADR-0009](ADR-0009-crypto-policy.md) (ECDSA P-384), [ADR-0010](ADR-0010-release-flavors.md) (Flex et Locked), [ADR-0027](ADR-0027-ssh-policy.md) (famille 25519 écartée pour les signatures), [ADR-0033](ADR-0033-windows-nomad-client.md) (signature du client Windows), [ADR-0036](ADR-0036-package-repositories.md) (signature des dépôts)

## Contexte
Chaque image est livrée avec `SHA256SUMS` et sa signature CMS détachée. Le script de signature attendait le certificat du client Windows, dont la clé est un fichier protégé par une phrase de passe. Une clé partagée étend toute fuite aux deux produits, et un poste compromis pendant la signature peut copier un fichier de clé. Aucune image n'a encore été publiée ni signée.

## Décision (DÉCIDÉ 2026-12-28, porteur)
1. **Clé propre aux images**, distincte de celle du client Windows, qui ne change pas.
2. **Deux YubiKey 5 au format NFC**, une USB-A et une USB-C, conservées hors du poste, dans deux lieux différents.
3. **Une clé privée ECDSA P-384 distincte dans chaque YubiKey**, générée dans la YubiKey. Les deux certificats et leurs empreintes sont publiés ; l'une ou l'autre signature suffit. Si une YubiKey est perdue, l'autre signe et l'empreinte de la première est retirée.
4. **Images signées** : l'image finale de chaque jalon et les versions publiées, pas les brouillons ni les images de banc. L'image J1 sert de répétition, sans publication. Échéance : la pré-version `v0.0.1-rc.1` (build#30).

## Procédure (PROPOSÉ)
1. **Firmware 5.7.0 au moins, vérifié à la réception**. Les versions antérieures sont touchées par YSA-2024-03 : une clé ECDSA peut être recopiée par qui détient la YubiKey et son code PIN. Le firmware d'une YubiKey ne se met pas à jour.
2. **Emplacement PIV 9c**, code PIN et contact physique exigés à chaque signature. Ces réglages se fixent à la création de la clé et ne se changent plus ensuite.
3. **Codes PIN et PUK et clé de gestion** changés avant la création de la clé, conservés dans KeePass.
4. **Attestation** de chaque clé conservée : elle prouve que la clé a été générée dans la YubiKey.
5. **Signature sur une machine hors réseau**, démarrée sur un support Linux. Seuls `SHA256SUMS`, le certificat et la signature y transitent. Le poste habituel vérifie ensuite les empreintes et la signature.

## Écarté
- **YubiHSM 2** pour cet usage : conçu pour un serveur qui signe automatiquement, disproportionné pour quelques signatures par an. À réévaluer pour la signature automatique des paquets (ADR-0036).
- **YubiKey 5 Nano** : prévue pour rester branchée, alors que ces clés se rangent.
- **YubiKey 5 CSPN** : gamme arrêtée, en firmware 5.4.2, donc touchée par YSA-2024-03.
- **Même clé privée dans les deux YubiKey** : elle devrait être créée hors des YubiKey puis importée, donc exister un temps en fichier, et une clé importée n'a pas d'attestation.

## Conséquences
- La signature permet à l'utilisateur de vérifier l'image avant de l'installer. L'appliance ne la vérifie pas au démarrage : le démarrage sécurisé est un autre sujet.
- Aucune certification de la YubiKey n'est revendiquée. Si un contexte l'exige, le choix du matériel est à revoir.

## Sources
- Yubico, [YSA-2024-03](https://www.yubico.com/support/security-advisories/ysa-2024-03/) (consulté le 2026-12-28)
- Yubico, [PIV, manuel technique](https://docs.yubico.com/hardware/yubikey/yk-tech-manual/yk5-apps-piv.html) (consulté le 2026-12-28)
- Yubico, [gamme YubiKey 5 CSPN](https://docs.yubico.com/hardware/yubikey/yk-tech-manual/yk5-cspn-specifics.html) (consulté le 2026-12-28)
