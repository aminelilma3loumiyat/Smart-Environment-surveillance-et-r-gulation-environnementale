# Smart Environment — Sujet 1

Projet pédagogique de supervision et de régulation de trois salles. Le système simule des capteurs et des ventilateurs, traite les échanges dans Node-RED, utilise MQTT avec Mosquitto et conserve les mesures et alertes dans MySQL.

## 1. Prérequis

- Docker Desktop (Windows) ou Docker Engine (Ubuntu), démarré.
- Docker Compose v2 (`docker compose` ; pas l’ancienne commande `docker-compose`).
- Navigateur web récent.
- Environ 2 Go de mémoire disponibles pour Docker et une connexion Internet au premier lancement, car Docker doit télécharger les images de base.
- Les ports locaux `1880` (Node-RED) et `1883` (MQTT) doivent être libres. MySQL reste interne au réseau Docker et n’est pas publié sur l’hôte.

Aucune installation locale de Python, Node.js, Node-RED ou MySQL n’est nécessaire pour lancer le projet : les services s’exécutent dans des conteneurs.

## 2. Installation

1. Décompresser l’archive du projet, puis ouvrir un terminal dans le dossier `Sujet1_Smart_Environment`, celui qui contient `docker-compose.yml`.
2. Créer le fichier local `.env` à partir du modèle :

   **Ubuntu :**
   ```bash
   cp .env.example .env
   ```

   **PowerShell :**
   ```powershell
   Copy-Item .env.example .env
   ```

3. Ouvrir `.env` et remplacer les mots de passe de démonstration par des valeurs à vous. Garder les noms des variables tels quels : `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `MQTT_USER`, `MQTT_PASSWORD`, `WEB_USER` et `WEB_PASSWORD`.
4. Enregistrer le fichier. Les valeurs `.env` servent au premier provisionnement de MySQL, du broker et de Node-RED.

> **À savoir pour MySQL :** le compte initial est enregistré dans le volume `dbdata`. Changer `MYSQL_USER` ou `MYSQL_PASSWORD` dans `.env` après la première initialisation ne modifie pas le compte déjà présent. Pour garder les données, mettre à jour le compte MySQL en conséquence. Pour une remise à zéro pédagogique, voir la section « Réinitialiser les données ».

## 3. Lancement et accès

Depuis le dossier du projet :

```bash
docker compose up -d --build
```

Au premier lancement, la construction et le téléchargement des images peuvent prendre quelques minutes. Vérifier ensuite l’état des services :

```bash
docker compose ps
```

Attendre que `db` soit `healthy` et que les autres services soient `Up`. Puis ouvrir :

- **Tableau de bord :** <http://localhost:1880/ui>
- **Éditeur Node-RED :** <http://localhost:1880>

Utiliser `WEB_USER` et `WEB_PASSWORD` définis dans `.env` pour se connecter. Le tableau de bord présente les trois salles, les mesures, le graphique CO2, les alertes et les boutons de commande. Dans l’éditeur, le flow principal s’appelle **Smart Environment - Projet**.

Le compose lance Mosquitto, MySQL, Node-RED et les simulateurs Python AMPHI, BUREAU et LAB. Le scénario LAB comprend une dégradation puis une récupération simulées. Les simulateurs envoient une mesure toutes les cinq secondes et rapportent l’état de leur ventilation.

## 4. Tests et vérifications

Les vérifications ci-dessous utilisent les services du projet. Elles ne nécessitent pas d’installer d’outils locaux supplémentaires.

### 4.1 Vérifier le démarrage

```bash
docker compose ps
docker compose logs --tail=80 nodered
docker compose logs --tail=80 broker
```

Résultat attendu : les conteneurs sont actifs, MySQL devient `healthy`, Node-RED annonce le démarrage des flows, et les connexions MQTT apparaissent dans les journaux. Les captures du rapport montrent un état de services actifs et un flow Node-RED connecté.

### 4.2 Vérifier l’interface

1. Se connecter à <http://localhost:1880/ui>.
2. Confirmer que AMPHI, BUREAU et LAB apparaissent et que leurs mesures évoluent.
3. Vérifier que le graphique CO2 affiche les séries des salles.
4. Observer l’état de ventilation et le mode affichés. Les valeurs changent selon les mesures simulées.

### 4.3 Essayer une commande manuelle

Dans le tableau de bord, sélectionner **ON**, **OFF** ou **AUTO** pour une salle. Vérifier ensuite l’état rapporté par le simulateur et la mise à jour de l’interface. Cette vérification se fait depuis l’interface ; une capture fournie montre les boutons, mais ne constitue pas à elle seule une preuve d’exécution de chaque commande.

### 4.4 Consulter les données stockées

Le volume `dbdata` conserve la base lors d’un arrêt simple. Pour inspecter les journaux liés aux opérations SQL :

```bash
docker compose logs --tail=100 nodered
```

La configuration MySQL du flow est visible dans l’éditeur Node-RED. Le conteneur MySQL n’expose pas son port sur l’hôte.

### 4.5 Interpréter les résultats

Le rapport distingue les éléments visibles sur les captures (services démarrés, flow connecté, mesures instantanées, graphique et configuration) des scénarios qui doivent être déclenchés et observés pendant une démonstration complète, comme les messages invalides, les seuils d’alerte, les commandes manuelles et la reprise après redémarrage. Ne pas considérer un scénario comme testé s’il n’a pas été exécuté et observé.

## 5. Arrêt et réinitialisation

Arrêter les conteneurs en conservant les volumes et les données :

```bash
docker compose down
```

Relancer ensuite avec `docker compose up -d`.

Pour **supprimer les données persistantes** de MySQL et Node-RED et repartir de zéro :

```bash
docker compose down -v
docker compose up -d --build
```

Cette remise à zéro efface la base et l’état Node-RED enregistrés dans les volumes. Les simulateurs recréent alors des données au fur et à mesure de leur exécution.

## 6. Architecture et sécurité

- MQTT utilise Mosquitto sur le réseau Docker `iot`, avec authentification et ACL.
- Node-RED reçoit et valide les mesures, applique un filtrage sur les dernières valeurs, évalue les niveaux et la régulation, publie les commandes et alimente le tableau de bord.
- Node-RED communique avec MySQL sur le réseau Docker interne `backend`.
- Les ports Node-RED et MQTT sont liés à `127.0.0.1`. MySQL n’est pas exposé sur l’hôte.
- `.env` fournit les identifiants au démarrage. Les mots de passe d’exemple doivent être remplacés avant utilisation.

Cette configuration est destinée à un environnement local pédagogique. Elle n’active pas TLS : ne pas l’exposer directement sur Internet. Pour un déploiement réel, ajouter TLS, des comptes MQTT distincts et des règles ACL minimales, et renforcer le chiffrement et les permissions des secrets Node-RED et Mosquitto.

## 7. Dépannage rapide

- **Page inaccessible :** vérifier que Docker tourne et que `docker compose ps` montre Node-RED actif. Lire `docker compose logs --tail=100 nodered`.
- **Port déjà utilisé :** libérer le port 1880 ou 1883, puis relancer les services.
- **Connexion MySQL refusée après changement de `.env` :** le volume existant garde les anciens identifiants. Réutiliser le compte déjà initialisé ou, si les données peuvent être supprimées, réinitialiser avec `docker compose down -v`.
- **Node-RED affiche un flow vide ou un nœud inconnu :** consulter les logs de construction et de démarrage, vérifier que la construction avec `--build` s’est terminée, puis ouvrir le flow **Smart Environment - Projet**.
- **MQTT ne se connecte pas :** vérifier les identifiants `MQTT_USER` et `MQTT_PASSWORD` dans `.env`, puis consulter `docker compose logs --tail=100 broker nodered`.

## 8. Fichiers utiles

- `docker-compose.yml` : services, réseaux et volumes.
- `.env.example` : modèle des variables d’environnement.
- `nodered/flows.json` : flow Node-RED livré avec le projet.
- `nodered/bootstrap.js` : configuration initiale de Node-RED et des identifiants du flow.
- `mosquitto/mosquitto.conf` et `mosquitto/acl` : configuration MQTT.
- `services/simulator.py` : simulateurs des trois salles.
- `architecture.png` : schéma d’architecture.
- `Rapport_Technique_Sujet1.pdf` : rapport technique avec les captures fournies.

Quelques fichiers de la première version Flask restent dans `web/` et `services/gateway.py`. Ils ne sont pas utilisés par `docker-compose.yml` : l’application de cette version tourne dans Node-RED.
