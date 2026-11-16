# Obfuscateur GLua — Arsenal de Dromund Kaas

Protège tes scripts GMod avant la vente. Il **chiffre toutes les chaînes de caractères**, **marque chaque acheteur** et **retire les commentaires**.

## Ce qu'il fait
- 🔒 **Chaînes chiffrées** : URLs, clés, messages et logique de licence ne sont plus lisibles ni cherchables (`Ctrl+F` inutile). Décodées au démarrage avec la lib `bit` de GMod.
- 🏷️ **Marquage acheteur** : avec `--watermark CLIENT-1234`, l'identifiant est inscrit en clair en tête et caché chiffré dans le code. Si l'addon fuite, tu sais qui l'a partagé.
- 🧹 **Commentaires retirés** et code aéré.

## Usage
```bash
python3 obfuscate.py mon_addon.lua -o build/ --watermark CLIENT-1234
python3 obfuscate.py lua/ -o build/ --watermark CLIENT-1234   # dossier entier
python3 obfuscate.py --selftest                                # vérifie l'outil
```
Chaque téléchargement de ta boutique lance cette commande avec l'identifiant de l'acheteur.

## Ce qu'il NE fait PAS
- **Pas de renommage des variables** : ça demande un vrai parseur Lua et casse le code s'il est bâclé. Tes clients gardent donc des noms lisibles pour configurer.
- Les **chaînes longues `[[ ]]`** ne sont pas chiffrées (rare dans du code sensible).
- Escapes gérés : `\n \t \r \\ \" \'` et `\ddd`. Pas `\xNN` ni `\u{...}`.

## Limite de sécurité à connaître
Du Lua reste du Lua : le décodeur est dans le fichier, donc quelqu'un de motivé peut toujours récupérer les chaînes à l'exécution. Ça **arrête les curieux et ralentit les autres**, mais ce n'est pas inviolable. La vraie protection vient de la **combinaison** : chiffrement + logique côté serveur + licence vérifiée + marquage pour tracer les leaks.
