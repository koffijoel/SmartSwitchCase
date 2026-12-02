# SmartSwitchCase

**Un switch / case lisible pour Python, sous forme d'expression.** Il sait comparer des valeurs, des
types, des plages, des expressions régulières, des prédicats et la forme de dicts, puis te renvoie une
valeur. Zéro dépendance, entièrement typé, Python 3.9+. [English](README.md)

```python
from smartswitchcase import switch, between, regex

libelle = (switch(statut)
           .case(200, "OK")
           .case(between(500, 599), "Erreur serveur")
           .case(regex(r"E\d+"), lambda code: f"Erreur métier {code}")
           .default("Inconnu"))
```

## Pourquoi, maintenant que Python a `match` ?

Le `match` de Python 3.10 est excellent pour déstructurer des données. SmartSwitchCase couvre ce
qu'il ne fait pas :

- **C'est une expression** : elle renvoie une valeur, donc elle tient dans un `return`, une lambda ou
  une compréhension.
- **Les cas sont des données** : tu peux les construire à l'exécution, depuis une config ou un
  registre de plugins, puis les réutiliser comme table de dispatch.
- **Prédicats, plages et regex sont des citoyens de première classe** : `between(1, 9)`,
  `regex(r"E\d+")`, `lambda v: v > 100`, combinables avec `&`, `|` et `~`.
- **Correspondance partielle de dicts** : pour router des payloads JSON sur les seules clés qui
  comptent, utilise `partial({...})`.
- **Ça fonctionne sous Python 3.9.**

## Installation

```sh
pip install smartswitchcase
```

## Utilisation

```python
from smartswitchcase import switch

switch(7).case(0, "zéro").case(range(1, 10), "chiffre").default("autre")   # 'chiffre'
```

**Ordre d'évaluation.** Les cas sont testés dans l'ordre et **seul le premier qui correspond
s'exécute**. Rien ne s'exécute avant que tu demandes le résultat.

**Résultat d'un cas.** C'est une valeur ou une fonction. Si la fonction prend un argument, elle reçoit
le sujet testé : `.case(int, lambda n: n * 2)`. Sinon, elle est appelée sans argument :
`.case(0, lambda: "zéro")`.

| Appel | Si rien ne correspond |
|---|---|
| `.default(r)` | renvoie `r` (une valeur ou une fonction) |
| `.get(repli=None)` | renvoie `repli` |
| `.run()` | lève `NoMatch` |
| `.value` | renvoie `None` ; le résultat est calculé une seule fois puis mis en cache |
| `.matched` | renvoie `False` ; teste sans rien exécuter |

### Motifs

| Motif | Correspond à |
|---|---|
| `42`, `"texte"`, `[1, 2]`, `{"a": 1}` | une valeur égale (`==`) |
| `int`, `MaClasse` | une instance du type (`bool` n'est pas pris pour un `int`), ou le type lui-même |
| `range(1, 10)`, `{"a", "b"}` | un membre de la collection |
| `regex(r"...")`, `re.compile(...)` | une chaîne qui correspond entièrement |
| `lambda v: ...`, `where(f)` | une valeur pour laquelle le prédicat est vrai (une exception compte comme « non ») |
| `one_of("o", "oui")` | l'une des valeurs |
| `between(min, max)` | une valeur dans l'intervalle `min <= v <= max` |
| `instance_of(int, float)` | une instance de l'un des types |
| `partial({"type": "user", "age": between(18, 99)})` | un dict contenant ces clés, chacune correspondant à son motif, récursivement |
| `ANY` | n'importe quoi (joker, utile dans `partial`) |
| `equals(x)` | `== x`, même si `x` est un type, un ensemble ou une fonction |
| `p1 & p2`, `p1 \| p2`, `~p` | une combinaison de motifs |

### Tables de dispatch réutilisables

```python
from smartswitchcase import SwitchTable

commandes = SwitchTable(strict=True)

@commandes.case("start")
def start():
    return "démarrage"

commandes("start")   # 'démarrage' ; un cas inconnu lève NoMatch (mode strict)
```

D'autres exemples sont dans [`examples/`](examples/).

## Migrer depuis la 1.x

L'API 1.x fonctionne toujours. Elle affiche un `DeprecationWarning`, et ses bugs dangereux sont
corrigés :

| Comportement 1.x | 2.0 |
|---|---|
| un `case()` ou un `default()` invalide appelait `exit()` et **arrêtait ton programme** | lève `ValueError` |
| `0`, `""`, `False` et `None` ne pouvaient pas servir de valeur de cas | c'est possible |
| `result()` **ré-exécutait la fonction** | renvoie le résultat déjà calculé |
| `exc()` ne renvoyait rien | renvoie le résultat |

```python
# 1.x
swc = SmartSwitchCase(valeur)
swc.case(Case(1, lambda: "un"))
swc.default(lambda: "autre")
swc.exc()
resultat = swc.result()

# 2.0
resultat = switch(valeur).case(1, "un").default("autre")
```

Une différence à connaître : la 1.x exécutait **tous** les cas qui correspondaient, alors que
`switch()` n'exécute que le premier, comme un vrai switch.

## Soutenir

Si cette bibliothèque te fait gagner du temps, tu peux soutenir mon travail sur
[Patreon](https://www.patreon.com/koffijoel).

## Licence

[MIT](LICENSE), par [Koffi Joel](https://github.com/koffijoel).
