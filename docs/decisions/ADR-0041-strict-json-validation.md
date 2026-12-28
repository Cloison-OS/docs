# ADR-0041 — Validation stricte du JSON reçu par l'API

- **Statut** : principes, règles, valeurs et mise en œuvre **DÉCIDÉ** (2026-12-27, porteur, A40)
- **Liens** : [ADR-0038](ADR-0038-api-reference-contract-first.md) (l'API, référentiel parent), [référentiel des routes](../architecture/api-routes.md) (A32.17, A32.20), [ADR-0013](ADR-0013-api-language.md) (Go, dépendances au cas par cas), [ADR-0039](ADR-0039-web-interface.md) (interface web, CSP), RFC 8259 (JSON), RFC 7493 (I-JSON), RFC 9457 (erreurs)

## Contexte
Tout passe par l'API (ADR-0038) : chaque corps JSON reçu est une surface d'attaque. Les parseurs JSON courants tolèrent des écarts (clés en double, UTF-8 invalide, nombres hors limites, champs inconnus) que deux composants interprètent parfois différemment, et les attaques connues en profitent : corps énormes ou très imbriqués, affectation de champs non prévus, jonglage de types, pollution de prototype côté navigateur, injections stockées. L'appliance ne doit accepter que du JSON strict, conforme au schéma de la route, et ne jamais transmettre au gestionnaire autre chose qu'une valeur propre.

## Décision (DÉCIDÉ 2026-12-27, porteur)
1. **Tailles** :
   - session 4 Kio, objet 64 Kio, **opération groupée 2 Mio** (au lieu de 1 Mio) ;
   - **plafond absolu compilé de 2 Mio** pour toute requête du service web (API et interface), posé avant tout routage, `Content-Length` absent ou faux compris : au-delà, `413` (protection contre les « bombes JSON »).
2. **JSON strict, I-JSON (RFC 7493)** :
   - **UTF-8 exclusif** : UTF-8 invalide, marque d'ordre des octets, substituts isolés (`\uD800` seul) refusés ;
   - **octet nul refusé**, brut ou échappé (`\u0000`), dans les clés comme dans les valeurs (pas de troncature) ;
   - **nombres** : précision IEEE 754 ; entiers sûrs seulement, de -(2^53)+1 à (2^53)-1, soit -9007199254740991 à 9007199254740991 ; chaque nombre est validé par expression régulière stricte avant conversion, puis par l'intervalle du champ ;
   - **aucune extension non standard** : ni commentaire, ni virgule finale, ni guillemet simple, ni `NaN`, `Infinity`, nombre hexadécimal, clé sans guillemets, ni donnée après la valeur racine.
3. **Différentiel de parseur** :
   - **clé en double : requête refusée** ;
   - les valeurs multiples ne passent que par un tableau, de 0 à n éléments : liste vide `[]`, ou clé absente si le champ est facultatif.
4. **Schéma strict par route** :
   - **affectation de masse** : tout champ non prévu par le schéma fait refuser la requête ;
   - **écart assumé à la RFC 7493 (§ 4.3, « Must-Ignore »)** : la RFC recommande d'ignorer les membres inconnus pour qu'un protocole évolue. L'API étant **versionnée** (`/api/v0/`, puis `v1`…, ADR-0038), aucun champ inconnu n'est jamais ignoré : il fait refuser la requête. Un champ nouveau n'existe que dans une version de l'API qui le déclare ;
   - **jonglage de types** : chaque champ a un seul type ; ni conversion, ni chaîne pour un nombre ou un booléen, ni `null` sauf si le schéma le permet ;
   - **imbrication profonde** : profondeur bornée ;
   - **pollution de prototype** : clés `__proto__`, `constructor` et `prototype` refusées, à tout niveau ;
   - **injections NoSQL, SQL, XSS stocké** : aucun code, langage ou requête n'est accepté ni interprété dans le JSON, jamais. Les clés suivent la forme des champs de l'API (`snake_case`), sans `$` ni `.` ; chaque chaîne est validée par le motif ou la liste fermée de son champ.
5. **Traitement obligatoire de tout corps JSON** :
   1. lecture bornée par la taille de la route et le plafond absolu ;
   2. analyse stricte (points 2 et 3) ;
   3. validation du schéma de la route (point 4) ;
   4. **re-sérialisation** d'un JSON propre, à partir de la valeur validée ;
   5. transmission de cette seule valeur au gestionnaire.

   Un seul point d'entrée dans le code ; aucun gestionnaire ne lit le corps lui-même.
6. **Représentation des données**, recommandations de la RFC 7493 :
   - **données binaires** encodées en chaîne **base64url** (RFC 4648 § 5, RFC 7493 § 4.4), sans remplissage `=` (PROPOSÉ) : certificats, demandes de signature (CSR), listes de révocation et empreintes binaires circulent en DER encodé ainsi, jamais en PEM dans le JSON. L'interface web et la CLI acceptent un PEM collé par l'utilisateur et le convertissent avant l'envoi ;
   - **dates** au format RFC 3339 (profil d'ISO 8601), en UTC ; **durées** au format de durée ISO 8601 (`PT15M`, `P1Y`, RFC 3339 annexe A ; RFC 7493 § 4.3) ; remplace « durées en secondes » du référentiel (A32.17) ;
   - **nombres hors de l'intervalle des entiers sûrs** (identifiants de 64 bits, compteurs d'octets) : en chaîne décimale, validée par motif (RFC 7493 § 2.2) ;
   - **valeur racine** : toujours un objet (RFC 7493 § 4.1) ;
   - **toute autre recommandation de la RFC 7493 s'applique**, sauf écart mentionné explicitement dans cet ADR (seul écart à ce jour : le « Must-Ignore », point 4).
7. **Refus** : erreur RFC 9457 avec un `code` stable par cause et le champ fautif, sans jamais renvoyer la valeur reçue ; événement d'audit pour les refus de structure (clé en double, octet nul, profondeur, champ inconnu, prototype).

## Mise en œuvre (DÉCIDÉ 2026-12-27, porteur, A40)
1. **Valeurs** : profondeur 16 au plus ; 64 clés au plus par objet ; tableau de 1 000 éléments au plus, sauf opération groupée (taille du corps) ; chaîne de 4 Kio au plus par défaut, moins selon le champ ; clé de 63 caractères au plus, motif `^[a-z][a-z0-9_]{0,62}$`.
2. **Nombres** : motif `^-?(0|[1-9][0-9]*)$` pour un entier ; décimal seulement si le schéma du champ le prévoit (`^-?(0|[1-9][0-9]*)(\.[0-9]+)?$`, sans exposant) ; `-0` refusé.
3. **`Content-Type`** : `application/json` exact, paramètre `charset=utf-8` toléré seul ; sinon `415`.
4. **Re-sérialisation canonique** (RFC 8785, JCS) : sortie déterministe, utile aussi pour l'empreinte des déclarations à l'audit.
5. **Schémas** : déclarés en Go à côté des types (contraintes par champ), source du schéma de la spécification OpenAPI (cloisonos#45), qui ne les recopie pas. Validateur écrit pour le projet, avec la bibliothèque standard seulement (aucune bibliothèque de schéma JSON, ADR-0013) ; `encoding/json/v2` de Go s'il est disponible dans la chaîne `go127` sans option expérimentale.
6. **Sortie** : l'API ne renvoie que du JSON qu'elle a produit elle-même ; l'interface web n'insère jamais de valeur reçue autrement que comme texte (`textContent`, Trusted Types, ADR-0039).
7. **Tests** : corpus d'attaques (chaque point ci-dessus), fuzzing du parseur en CI, comme celui de `cloison-init`.

## Implémentation (cloisonos#66, 2026-12-28)
**Implémentés** : points 1 à 5 et 7 de la décision, points 1 à 5 et 7 de la mise en œuvre (`internal/ijson`, `internal/schema`, `internal/api/body.go`). Point 6 de la décision : le validateur contrôle base64url et les dates RFC 3339 en UTC dès qu'un champ les déclare ; aucun corps reçu n'en porte encore. Le point 6 de la mise en œuvre (sortie) relève de l'interface web (ADR-0039).

- **`encoding/json/v2` écarté** : actif d'office dans Go 1.27 (`go127`), mais derrière une option expérimentale dans Go 1.26, version de la CI et de `go.mod`. Analyseur écrit pour le projet, en une passe, de coût linéaire.
- **Ordre** : l'analyse écrit directement la forme canonique (RFC 8785) ; c'est elle qui est validée contre le schéma, puis décodée. Ce qui est validé est donc, à l'octet près, ce qui est transmis ; le corps d'origine n'est jamais relu.
- **Non-caractères Unicode** (`U+FFFE`, `U+FDD0`…) refusés : la RFC 7493 § 2.1 les exclut avec les substituts, et toute règle de la RFC s'applique sauf écart mentionné.
- **Codes** : aucun nouveau code. `invalid_body` pour l'analyse et le champ inconnu, `invalid_field` pour une valeur refusée par le schéma ; la cause précise est dans `detail` pour un humain, et stable à l'audit.
- **Audit** : `request.refused` avec `cause` (`duplicate_key`, `nul_byte`, `too_deep`, `too_many_keys`, `too_many_items`, `invalid_key`, `prototype_key`, `unknown_field`), `route`, `origin` et `user` s'il y a une session ; ni nom de champ ni valeur. Utile à cloisonos#67.

**DÉCIDÉ (2026-12-28, porteur)**, choix faits en écrivant le code :
1. **« Un `code` stable par cause »** (décision, point 7) lu comme : deux codes pour les clients, une cause stable par règle à l'audit. Un client ne se corrige pas autrement selon la règle enfreinte ; un code par règle ferait une dizaine de pages de plus dans la base de connaissances.
2. **Longueur des chaînes en octets UTF-8**, comme `cloison-authd` et les helpers, publiée en `x-cloison-max-bytes` à côté de `maxLength` (en caractères). Un texte compte toujours au moins autant d'octets que de caractères : ce que l'API admet tient dans les deux bornes, et n'est jamais tronqué ni refusé plus loin pour sa longueur.
3. **Motifs de `POST /session`** : compte `^[A-Za-z0-9_][A-Za-z0-9_.-]*$` (plus large que les noms créés à la console), code `^[0-9A-Za-z ]*$`, phrase de passe sans caractère de contrôle (`cloison-authd` les refuse déjà). Un champ vide, absent ou trop long reçoit `400` au lieu du `401`, sans entrer au compteur d'échecs : le verdict ne dépend que de la forme, jamais du compte.
4. **Opération groupée** : seul un tableau placé directement dans l'objet racine dépasse 1 000 éléments ; un tableau imbriqué garde la borne.
5. **Aucun nombre décimal** pour l'instant : aucun champ ne peut en déclarer dans `internal/schema`. À ajouter à l'analyse et au schéma avec le premier champ qui en a besoin. De même pour `null` : aucun champ ne sait encore le permettre, il est refusé partout.

6. **Corps d'une création groupée** : `{"items": [...]}`, le tableau placé dans un objet racine, puisque la racine est toujours un objet (point 6 de la décision). Repris dans le [référentiel](../architecture/api-routes.md) (§ 3).

**À arbitrer avant les routes concernées** :
- **`PATCH` en JSON Merge Patch** (RFC 7396) : `null` y supprime un champ. Il faudra une déclaration explicite par champ dans `internal/schema`.

**`cloison-init`** (déclaration `cloison:`) : elle n'envoie aujourd'hui aucun corps à l'API, et sa source est du YAML, déjà strict (clés en double, clés inconnues, ancres et étiquettes refusées, profondeur 24). Quand elle passera par les routes (ADR-0014), il suffira que `cloison-init` produise un objet JSON aux types de la route : l'API le validera comme tout autre corps. Restera à lever un écart : l'analyse YAML accepte un nombre ou un booléen non cité là où une chaîne est attendue ; il faudra le refuser ou le citer à la conversion. Rien de plus n'est nécessaire.

## Conséquences
- Point d'accroche préparé par cloisonos#46 (décodage centralisé) ; validateur : cloisonos#66.
- Le référentiel des routes (A32.20) porte les nouvelles tailles et renvoie à cet ADR.
- `cloison-init` (déclaration `cloison:`, ADR-0014) suit les mêmes règles, puisqu'il passe par les mêmes routes.
