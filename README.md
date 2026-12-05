# Téléchargeur audio et vidéo

Petite appli locale pour télécharger l’audio (MP3) ou la vidéo (MP4) d’un lien, grâce à [yt-dlp](https://github.com/yt-dlp/yt-dlp).

Elle tourne **uniquement sur votre ordinateur** : le serveur écoute sur `127.0.0.1` et rien n’est envoyé ailleurs.

## Ce que fait l’appli

- Choix du format : **Audio** (MP3) ou **Vidéo** (MP4).
- Choix du dossier de destination en naviguant dans vos dossiers, avec création d’un nouveau dossier si besoin.
- Installation possible sur l’écran d’accueil (Chrome, Edge, Android). Sur iPhone : Partager, puis « Sur l’écran d’accueil ».

## Prérequis

- Python 3.9 ou plus, avec l’option « Add Python to PATH » cochée à l’installation.
- **FFmpeg** pour la conversion audio et la fusion audio/vidéo (conseillé).

## Installation (Windows)

Dans l’invite de commandes (`cmd`), placé dans le dossier de l’appli :

```
pip install flask yt-dlp
```

## Lancement

```
python app.py
```

Puis ouvrez `http://127.0.0.1:5000` dans votre navigateur.

Pour arrêter le serveur, revenez dans l’invite de commandes et appuyez sur **Ctrl + C**.

## Utilisation

1. Collez le lien de la vidéo.
2. Choisissez **Audio** ou **Vidéo**.
3. Cliquez sur **Parcourir**, naviguez jusqu’au dossier voulu (ou créez-le), puis **Choisir ce dossier**.
4. Cliquez sur **Télécharger**.

## Fichiers

| Fichier | Rôle |
|---|---|
| `app.py` | Serveur local : liste des dossiers, création de dossier, téléchargement |
| `index.html` | Page web (tout est intégré, aucune ressource externe) |

## Remarques

- Respectez le droit d’auteur et les conditions d’utilisation des sites. Le téléchargement de contenus protégés peut être interdit.
- yt-dlp évolue souvent : mettez-le à jour avec `yt-dlp -U` (ou `pip install -U yt-dlp`) si un site ne fonctionne plus.

## Crédits

Rédigé avec l’aide de l’IA Claude Haiku 5.5 (Anthropic).
