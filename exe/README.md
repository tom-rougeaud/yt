# YT-DL-TR : téléchargement en un clic (Windows)

YT-DL-TR est une **interface simplifiée** pour yt-dlp. yt-dlp est un outil puissant, mais il s’utilise dans une fenêtre de commandes, avec des options à retenir. YT-DL-TR en est l’intermédiaire : vous collez un lien, vous choisissez **Audio** ou **Vidéo**, vous choisissez un dossier, et l’appli fait le reste. YT-DL-TR n’est pas une copie de yt-dlp : il l’appelle **tel quel**, sans en modifier le code.

> ⚠️ **Dépendance à yt-dlp et limite importante.** YT-DL-TR repose sur **yt-dlp**, un outil libre développé par une communauté de bénévoles. L’appli ne fonctionne que tant que le site de la vidéo laisse yt-dlp télécharger ses contenus. Si ce site change **son fonctionnement ou sa politique**, l’outil peut **cesser de fonctionner, sans préavis**, et **rien ne garantit une correction**. Ce téléchargement peut aussi être **contraire aux conditions d’utilisation du site**.

Ce dossier explique comment installer **YT-DL-TR** sans rien configurer, sans Python.

## 1. Télécharger

**[➡️ Cliquez ici pour télécharger YT-DL-TR.exe](https://github.com/tom-rougeaud/yt/releases/download/exe-latest/YT-DL-TR.exe)**

Le fichier (environ 77 Mo) arrive dans votre dossier **Téléchargements**.

## 2. Ouvrir le programme

1. Ouvrez le dossier **Téléchargements**.
2. Double-cliquez sur **YT-DL-TR.exe**.
3. Votre navigateur s’ouvre sur la page du téléchargeur.

## 3. Si Windows affiche un avertissement

Windows peut dire « Windows a protégé votre PC ». C’est normal pour un logiciel gratuit qui n’est pas signé par une entreprise. Pour continuer :

1. Cliquez sur **Informations complémentaires**.
2. Cliquez sur **Exécuter quand même**.

Le code du programme est public et visible sur la page principale de ce dépôt.

## 4. Utiliser le programme

1. Collez le lien de la vidéo.
2. Choisissez **Vidéo** ou **Audio**.
3. Choisissez le dossier de destination, ou créez-en un.
4. Cliquez sur **Télécharger**.

**Ne fermez pas** la fenêtre noire qui s’ouvre avec le programme pendant l’utilisation.

## Avant la première utilisation : installer Deno (une seule fois)

YouTube a besoin de **Deno**, un petit programme qui permet à yt-dlp de proposer toutes les qualités. Sans lui, certaines vidéos peuvent échouer ou afficher moins de choix.

1. Appuyez sur la touche **Windows**, tapez `cmd`, puis appuyez sur **Entrée**. Une fenêtre noire s’ouvre.
2. Copiez cette ligne, collez-la dans la fenêtre (clic droit), puis appuyez sur **Entrée** :
   `winget install --id DenoLand.Deno -e`
3. Attendez la fin de l’installation, puis fermez la fenêtre.
4. Relancez **YT-DL-TR.exe**.

Si la commande affiche « winget introuvable », Windows est trop ancien ou la fonction est désactivée. Dites-le-moi, je vous donnerai une autre méthode.

## Problème ?

- **La page ne s’ouvre pas** : relancez YT-DL-TR.exe, puis ouvrez `http://127.0.0.1:5000` dans votre navigateur.
- **Le téléchargement échoue** : mettez à jour le programme en téléchargeant la dernière version par le lien ci-dessus.

## Désinstaller et effacer vos données (droit à l’effacement)

YT-DL-TR ne s’installe pas au sens classique : c’est un seul fichier. Pour tout supprimer :

1. **Fermez le programme** : fermez la fenêtre noire (ou Ctrl + C).
2. **Effacez les traces** : cliquez sur **Effacer les traces** en bas de la page (ou ouvrez le bouton dans la page).
3. **Supprimez le fichier** `YT-DL-TR.exe` (ou le dossier du code si vous utilisez la version Python).
4. **Supprimez le raccourci** sur le Bureau, s’il existe (clic droit, **Supprimer**).
5. **Retirez l’appli du navigateur** si vous l’avez installée : dans Chrome ou Edge, menu **⋮**, puis **Applications**, puis **Désinstaller**.
6. **Supprimez les fichiers téléchargés** dans vos dossiers : ils ne sont pas gérés par le programme, il faut les effacer vous-même.

**Ce qui est conservé** : rien, sauf les fichiers que vous avez téléchargés vous-même. Le programme ne stocke ni compte, ni historique, ni donnée personnelle, et n’envoie rien à l’extérieur. Pour un droit à l’effacement, il suffit donc de suivre les étapes ci-dessus.

## À savoir



- Respectez le droit d’auteur. Ne téléchargez que des contenus libres de droits ou dont l’auteur autorise la copie.
- Le programme fonctionne uniquement sur votre ordinateur. Rien n’est envoyé ailleurs.
