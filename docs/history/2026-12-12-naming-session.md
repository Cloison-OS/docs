# Session du 2026-12-12 — Recherche d'un nouveau nom

Suite du [journal du 2026-12-11](2026-12-11-design-session.md). Décision résultante : [ADR-0023](../decisions/ADR-0023-branding-cloisonos.md).

| Étape | Sujet | Échange | Issue |
|---|---|---|---|
| 1 | Constat | Q : aegix.fr, .com et .io sont pris, ainsi que GitHub `aegix`, et des sociétés trop proches existent. Il faut un autre nom. | AegiX OS à remplacer |
| 2 | Première série | R : mots de fortification (Barbacane, Vallum, Merlon, Glacis, Ravelin…) presque tous pris ; mots forgés (Oppidix, Teichix, Pavois…). Barbacane est une API gateway open source. | Oppidix en tête, Pavois en second |
| 3 | SovSense | Q : SovSense ? R : « -sense » reprend l'élément distinctif des marques pfSense et OPNsense, pour les mêmes produits ; « Sov » est lu « Soviet » en anglais. | REJETÉ |
| 4 | Trois candidats | Q : SecSense, RempartOS, AegisBSD ? R : SecSense, même problème que SovSense ; RempartOS déjà rejeté (ADR-0001) ; AegisBSD libre, mais « Aegis » saturé et confusion avec les chiffrements AEGIS. | REJETÉ |
| 5 | Deuxième série | R : noms forgés sans -ix ni -sense : OppidOS, CloisonOS, Brigantis, Bretesk libres partout. | OppidOS en tête |
| 6 | Cloison | Q : « Cloison » ? R : cohérent avec le cloisonnement ANSSI et les Enclaves ; risque de marque descriptive ; prononciation anglaise. | CloisonOS en second |
| 7 | OppiDom | Q : OppiDom (Oppidum + Domain) ? R : écho au VDOM FortiGate ; confusion orale avec « oppidum ». oppidom.com à vendre (4 888 USD) ; oppidom.fr appartient à Oppidum Communication (agence de publicité, sans conflit). | non retenu |
| 8 | Famille oppid- | R : Oppidum Security (cybersécurité, Courbevoie) et Oppida (Apave, CESTI et PASSI). | risque identifié |
| 9 | OppidOS | Q : « OppidOS — the sovereign stronghold for isolated domains », validé ; contrôle le plus large possible. R : domaines et comptes libres ; marques OPPIDA (classes 9 et 42, chiffrement) et OPPIDUM (USA et Madrid, sécurité informatique). | validé puis abandonné |
| 10 | Alternatives | Q : abandon d'OppidOS, alternatives ? R : PavoisOS (recommandé pour la marque) ou CloisonOS (impact auprès des RSSI français). | — |
| 11 | Choix | Q : « Partons sur CloisonOS. » R : contrôle large sans obstacle trouvé. | **DÉCIDÉ CloisonOS** |
| 12 | Corpus | Q : ADR-0023, révision de l'ADR-0022, renommage du corpus, commit. | fait |
