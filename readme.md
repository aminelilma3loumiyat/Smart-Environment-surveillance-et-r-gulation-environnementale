# Smart Environment — Sujet 1

Projet pédagogique de surveillance et de régulation de trois salles avec Docker Compose, MQTT/Mosquitto, Node-RED, MySQL et des simulateurs Python.

## Lancer le projet

Prérequis : Docker Engine avec Docker Compose v2 sous Ubuntu, ou Docker Desktop démarré.

Dans un terminal, depuis le dossier qui contient `docker-compose.yml` :

```bash
docker compose up -d --build
```

Attendez une minute environ au premier démarrage. Ouvrez ensuite :

- **Tableau de bord du projet Node-RED :** http://localhost:1880/ui
- **Éditeur de flows Node-RED :** http://localhost:1880

Connectez-vous avec `WEB_USER` et `WEB_PASSWORD` du fichier `.env` (valeurs de démonstration). La page `/ui` montre les mesures et le niveau de chaque salle, le graphique CO₂, les alertes et les commandes ON/OFF/AUTO. L'éditeur Node-RED contient le flow principal `Smart Environment - Projet`.

Au démarrage, le service remet le flow du projet en place si le volume Node-RED contient encore l'ancien flow vide. Cette mise à jour ne supprime pas le volume MySQL.

Le flow Node-RED s'abonne aux mesures MQTT, ignore les messages invalides, filtre les trois dernières mesures, applique les niveaux normal/attention/critique et l'hystérésis de ventilation, écrit dans MySQL, envoie les commandes MQTT et enregistre les états réels rapportés par les actionneurs. Les tables MySQL sont créées au démarrage par le flow.

Le Compose actuel n'exécute aucun serveur Flask ni passerelle Python. Quelques fichiers de la première version restent dans `web/` et `services/gateway.py`, mais ne participent pas au lancement de cette version Node-RED.

## Salles et démonstration

- **AMPHI** : amphithéâtre, occupation forte, exposition sud.
- **BUREAU** : bureau, occupation faible, exposition nord.
- **LAB** : laboratoire, occupation moyenne, exposition ouest; son scénario simule une dégradation puis une récupération par ventilation.

Les simulateurs publient température, humidité et CO₂ toutes les cinq secondes. Chaque simulateur écoute les commandes, met à jour son actionneur virtuel et publie l'état rapporté. Les seuils sont des valeurs pédagogiques modifiables dans le nœud Function Node-RED `Valider, filtrer, alerter et réguler`.

## Vérifier et arrêter

```bash
docker compose ps
docker compose logs -f nodered
```

Arrêter les services en gardant les données :

```bash
docker compose down
```

Réinitialiser aussi les données MySQL et l'état Node-RED (à utiliser uniquement si vous voulez repartir à zéro) :

```bash
docker compose down -v
```

## Sécurité

Le fichier `.env` inclus contient uniquement des mots de passe de démonstration. Remplacez-les avant toute réutilisation. Mosquitto exige une authentification et une ACL; l'éditeur et le tableau de bord Node-RED sont protégés par authentification. Les ports de service sont limités à localhost. Les secrets Node-RED sont provisionnés depuis `.env` dans son volume local. Ce montage est pédagogique; un déploiement réel doit aussi utiliser TLS et des comptes séparés.

## Limites

Les capteurs/actionneurs sont simulés. Les captures d'écran du rapport sont des emplacements à compléter avec des captures réelles pendant la démonstration.
