# La Coinche — 4 iPad

Prototype multijoueur web : quatre joueurs rejoignent une table privée depuis Safari avec un code.

## Déploiement gratuit (Render)
1. Créez un compte sur https://render.com.
2. Créez un dépôt GitHub et ajoutez tous les fichiers de ce dossier.
3. Dans Render, choisissez **New + → Blueprint**, puis connectez le dépôt.
4. Render détecte `render.yaml` et déploie le serveur.
5. Ouvrez l'adresse `https://...onrender.com` sur les quatre iPad.

Le premier chargement peut prendre un peu de temps si l'hébergement gratuit s'est mis en veille.

## Jouer
- Le premier joueur saisit son pseudo et crée une partie.
- Il partage le code à 4 chiffres.
- Les trois autres saisissent leur pseudo et le code.
- Le créateur touche « Distribuer et commencer ».

## Important : état du prototype
Ce dépôt est une première version jouable pour valider la connexion à quatre appareils et le déroulement de base. Il ne faut pas encore considérer son moteur de règles comme une version officielle ou homologuée de la coinche :
- enchères et fin des enchères simplifiées ;
- pas encore de gestion complète de coinche/surcoinche ;
- les obligations de coupe, de montée et de défausse doivent être complétées ;
- le comptage des contrats, belote-rebelote, dix de der et annonces reste à finaliser ;
- les parties sont stockées en mémoire du serveur : un redémarrage de l'hébergement efface les tables ;
- une seule instance serveur doit être utilisée.

Ne partagez pas de données personnelles : les pseudos suffisent.
