# YT-DL-TR, téléchargeur audio et vidéo

> **Vous ne voulez rien installer ?** [➡️ Télécharger YT-DL-TR.exe](https://github.com/tom-rougeaud/yt/releases/download/exe-latest/YT-DL-TR.exe) puis suivez le guide [exe/README.md](exe/README.md).

Petite appli pour télécharger l’audio (MP3) ou la vidéo (MP4) d’un lien, dans le dossier de votre choix.

YT-DL-TR est une **interface simplifiée** pour yt-dlp. yt-dlp est un outil puissant, mais il s’utilise dans une fenêtre de commandes, avec des options à retenir. YT-DL-TR en est l’intermédiaire : vous collez un lien, vous choisissez **Audio** ou **Vidéo**, vous choisissez un dossier, et l’appli fait le reste. YT-DL-TR n’est pas une copie de yt-dlp : il l’appelle **tel quel**, sans en modifier le code.

> ⚠️ **Dépendance à yt-dlp et limite importante.** YT-DL-TR repose sur **yt-dlp**, un outil libre développé par une communauté de bénévoles. L’appli ne fonctionne que tant que le site de la vidéo laisse yt-dlp télécharger ses contenus. Si ce site change **son fonctionnement ou sa politique**, l’outil peut **cesser de fonctionner, sans préavis**, et **rien ne garantit une correction**. Ce téléchargement peut aussi être **contraire aux conditions d’utilisation du site**.
Elle tourne **sur votre ordinateur uniquement** : rien n’est envoyé ailleurs.

GitHub ne peut pas faire tourner l’appli. Il sert seulement à stocker les fichiers. Il faut donc les copier sur votre PC une fois.

## Découpage en tronçons (option, audio ou vidéo)

Cochez **Découper en tronçons**, puis choisissez :
- **Tronçons de 10 min, 30 min ou 1 heure** : découpe à intervalles réguliers.
- **Tronçons par poids (≤ 100 Mo)** : durée calculée pour rester sous 100 Mo par tronçon.
- **Tronçons personnalisés** : cliquez sur **+ Ajouter un tronçon**, puis écrivez le **début** et la **fin** au format `hh:mm:ss` (par exemple `00:31:20`). Donnez un **nom** facultatif. Sans nom, le fichier s’appelle `partie-001`, `partie-002`…

Sans cette case, le fichier reste entier.

- **Audio** : MP3 à 192 kbit/s. Le découpage ne réencode pas le son : la qualité reste la même.
- **Vidéo** : MP4. Les tronçons personnalisés sont réencodés pour une coupe exacte à la seconde, ce qui est plus lent.
- Les tronçons vont dans un dossier au nom du titre.

## Qualité vidéo

En mode **Vidéo**, choisissez la résolution : **meilleure disponible** (par défaut), **1080p**, **720p**, **480p** ou **360p** (fichier plus léger). Si la résolution choisie n’existe pas pour la vidéo, l’appli prend la plus proche disponible.

**Sites autres que YouTube (Dailymotion, Vimeo…) :** l’installation et le lancement ajoutent automatiquement la bibliothèque `curl_cffi`, nécessaire à certains sites. L’exe Windows l’inclut déjà : rien à installer.

**YouTube et Deno :** YouTube demande un moteur JavaScript, **Deno**, pour que yt-dlp propose tous les formats. `Installer.bat` l’installe avec winget. Avec l’exe, installez-le une fois dans une invite de commandes : `winget install --id DenoLand.Deno -e`, puis relancez l’exe.

## Suivi et téléchargements en série

**Refus de YouTube (erreur 403) :** la vidéo est remise en fin de file, sans attente, et réessayée jusqu’à **deux fois**. Si elle échoue encore, elle reste en rouge dans la file, avec le message exact de YouTube. Sur Windows, une bulle de notification apparaît aussi, et le titre de l’onglet indique le nombre d’erreurs.

**Journal :** le fichier `journal.txt`, dans le dossier de l’appli, note chaque début, fin, nouvel essai et erreur. Il reste sur votre PC. Vous pouvez le lire ou l’effacer à tout moment.

**Pause entre les vidéos :** réglable en haut de la file (1 à 3 secondes, 3 à 10 secondes, ou 10 à 20 secondes). Les réglages plus courts vont plus vite, mais peuvent provoquer davantage de refus : le journal permet de comparer.

**Parcours du formulaire (dans l’ordre) :** 1. une vidéo ou plusieurs ; 2. Audio ou Vidéo ; 3. qualité (vidéo seulement) ; 4. le lien. Le dossier de destination est proposé par défaut (Bureau, s’il existe) et peut être changé. Pour une liste, chaque vidéo affiche sa **miniature** et sa **durée**. Les miniatures passent par l’appli : votre navigateur ne contacte pas directement YouTube pour les afficher.

- **Barre de progression** : chaque téléchargement apparaît dans la **File d’attente**, avec son avancement et son étape (téléchargement, conversion, découpage).
- **Un téléchargement à la fois** : les vidéos sont traitées l’une après l’autre, avec une **pause aléatoire de 3 à 10 secondes** entre deux. Une pause variable ressemble moins à un robot qu’un rythme régulier.
- **Annuler** : chaque téléchargement de la file a un bouton **Annuler**. Une vidéo en cours est interrompue et son fichier incomplet supprimé. **Vider les terminés** retire de la liste les téléchargements finis, annulés ou en erreur.
- **Blocage de YouTube** : si YouTube refuse les requêtes (erreur « 429 » ou demande de confirmer qu’on n’est pas un robot), la file se met en **pause de 15 minutes**. La page indique l’heure de reprise. Ne relancez pas l’appli en boucle pendant cette pause.
- **Liste de liens** : choisissez « Une liste de liens », collez un lien, cliquez sur **Ajouter à la liste** (ou Entrée), et recommencez avec un autre lien, même d’une autre chaîne. Puis **Ajouter la liste à la file**. Les liens sont téléchargés **un par un**, dans l’ordre.
- **Téléchargements en série** : collez le lien de la **chaîne** (page « Vidéos ») ou d’une **playlist**, cliquez sur **Lister**, cochez les vidéos voulues, puis **Ajouter la sélection à la file**. Choisissez le dossier de destination avant de lister. La liste est limitée à **200 vidéos** : au-delà, l’appli le signale.
- **Fermer l’appli pendant un téléchargement** l’interrompt : relancez-la et réessayez la vidéo.

> ⚠️ **Attention.** Ne téléchargez que des vidéos dont vous êtes l’auteur, ou dont la licence autorise la copie. Le téléchargement en série peut être contraire aux conditions d’utilisation de YouTube. L’appli n’utilise ni compte Google ni cookies, et n’envoie aucune donnée à l’éditeur.

## Version portable (.exe), sans Python

Un fichier `YT-DL-TR.exe` est compilé automatiquement à chaque mise à jour du dépôt (onglet **Actions** de GitHub, puis le dernier run, puis **Artifacts**). Il contient Python, yt-dlp et FFmpeg. Il suffit de :

1. Télécharger `YT-DL-TR-exe.zip` depuis l’onglet **Actions**, puis l’extraire.
2. Débloquer le `.exe` (clic droit, **Propriétés**, **Débloquer**), puis double-cliquer dessus.
3. Le navigateur s’ouvre sur la page. Ne fermez pas la fenêtre noire pendant l’utilisation.

Ne pas oublier : Windows peut afficher « Windows a protégé votre PC ». Cliquez sur **Informations complémentaires**, puis **Exécuter quand même**.

FFmpeg inclus dans le `.exe` est sous licence LGPL (build BtbN, voir [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html)). Son code source est disponible sur [ffmpeg.org](https://ffmpeg.org).

## Ce qu’il vous faut (version Python, Windows)

- **Python** : installé depuis python.org, avec la case « Add Python to PATH » cochée.
- **Une connexion internet**.

Le reste (Flask, yt-dlp, FFmpeg) est installé automatiquement.

## Première utilisation (une seule fois)

1. Sur la page du dépôt, cliquez sur le bouton vert **Code**, puis **Download ZIP**.
2. Dans Téléchargements, faites un clic droit sur le ZIP, puis **Propriétés**. Cochez **Débloquer** en bas de la fenêtre, puis **OK**. Cette étape évite les avertissements de Windows sur les fichiers téléchargés.
3. Faites un clic droit sur le ZIP, puis **Extraire tout**.
4. Ouvrez le dossier extrait (`yt-main` ou `yt`). Il doit contenir `Installer.bat`, `Lancer.bat`, `app.py`, `index.html` et les icônes.
5. Double-cliquez sur **Installer.bat** et attendez la fin. Il crée une icône **YT-DL-TR** sur le Bureau.
6. Si Windows demande l’accès pour l’installation de FFmpeg, acceptez.
7. Fermez la fenêtre. Elle vous demande de relancer `Lancer.bat` si FFmpeg vient d’être installé.

### Avertissement « Windows a protégé votre PC » ou « pas de signature numérique »

Les scripts `.bat` ne sont pas signés numériquement, car cela demande un certificat payant. Windows affiche donc souvent un avertissement. Ce n’est pas un virus détecté. Pour l’ouvrir :

1. Cliquez sur **Informations complémentaires**.
2. Cliquez sur **Exécuter quand même**.

Si l’avertissement revient à chaque fois, refaites l’étape **Débloquer** de la première utilisation.

### Icône du Bureau

Si l’icône n’apparaît pas, faites un clic droit sur **Lancer.bat**, puis **Envoyer vers**, puis **Bureau (créer un raccourci)**. Renommez ensuite le raccourci en « YT-DL-TR ».

## Utilisation courante

1. Double-cliquez sur **Lancer.bat**.
2. Le navigateur s’ouvre sur la page de l’appli.
3. Collez le lien, choisissez **Audio** ou **Vidéo**.
4. Cliquez sur **Parcourir**, choisissez un dossier existant ou créez-en un, puis **Choisir ce dossier**.
5. Cliquez sur **Télécharger**.

**Ne fermez pas** la fenêtre noire pendant l’utilisation. Pour arrêter l’appli, revenez dans cette fenêtre et appuyez sur **Ctrl + C**, puis **O**.

## Mise à jour

Retéléchargez le ZIP et remplacez les fichiers, puis relancez **Installer.bat** si la liste des outils a changé.

## Problèmes fréquents

| Message ou symptôme | Solution |
|---|---|
| « ce site est inaccessible » / connexion refusée | La fenêtre de **Lancer.bat** est fermée. Relancez-le. |
| « Impossible de lire les dossiers » | Même cause : relancez **Lancer.bat**. |
| « FFmpeg est introuvable » | Double-cliquez sur **Installer.bat**, puis fermez et relancez **Lancer.bat**. |
| « python » ou « pip » non reconnu | Installez Python depuis python.org, avec « Add Python to PATH ». |
| Le lien ne marche pas | Le site a peut-être changé. Mettez yt-dlp à jour : ouvrez `cmd` dans le dossier et tapez `python -m pip install -U yt-dlp`. |

## Remarques


- Respectez le droit d’auteur et les conditions d’utilisation des sites. Le téléchargement de contenus protégés peut être interdit.
- L’appli n’écoute que sur votre PC (`127.0.0.1`).

## Fichiers

| Fichier | Rôle |
|---|---|
| `Installer.bat` | Installe Flask, yt-dlp et FFmpeg (une seule fois) |
| `Lancer.bat` | Démarre l’appli et ouvre la page |
| `app.py` | Serveur local : dossiers, création de dossier, téléchargement |
| `index.html` | Page web (tout est intégré, aucune ressource externe) |
| `icone.ico`, `icone-*.png` | Icône du Bureau, de l’onglet et de l’écran d’accueil |

## Désinstaller et effacer vos données

YT-DL-TR ne s’installe pas au sens classique : c’est un seul fichier. Pour tout supprimer :

1. **Fermez le programme** : cliquez sur **Quitter l’appli** en bas de la page, puis fermez la fenêtre noire s’il en reste une (ou Ctrl + C). Si le fichier reste bloqué, la page **Comment arrêter et supprimer l’appli ?** (en bas) explique comment forcer l’arrêt sous Windows et sous Mac.
2. **Effacez les traces** : cliquez sur **Effacer les traces** en bas de la page (ou ouvrez le bouton dans la page).
3. **Supprimez le fichier** `YT-DL-TR.exe` (ou le dossier du code si vous utilisez la version Python).
4. **Supprimez le raccourci** sur le Bureau, s’il existe (clic droit, **Supprimer**).
5. **Retirez l’appli du navigateur** si vous l’avez installée : dans Chrome ou Edge, menu **⋮**, puis **Applications**, puis **Désinstaller**.
6. **Supprimez les fichiers téléchargés** dans vos dossiers : ils ne sont pas gérés par le programme, il faut les effacer vous-même.

**Ce qui est conservé** : rien, sauf les fichiers que vous avez téléchargés vous-même. Le programme ne stocke ni compte, ni historique, ni donnée personnelle, et n’envoie rien à l’extérieur. Pour un droit à l’effacement, il suffit donc de suivre les étapes ci-dessus.

## Transparence

- [À propos](http://127.0.0.1:5000/apropos) : fonctionnement simple, puis technique.
- [Données](http://127.0.0.1:5000/donnees) : tout ce que le site fait avec vos données.
- [Confidentialité](http://127.0.0.1:5000/confidentialite) : politique au sens du RGPD.

Ces liens fonctionnent lorsque l’appli tourne sur votre ordinateur. Les mêmes pages sont aussi accessibles depuis le pied de page de l’appli.

## Licences et attributions

- **yt-dlp** : distribué sous [The Unlicense](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE), une dédicace au domaine public. Le projet est téléchargé séparément à l’installation.
- **Flask** : distribué sous licence BSD à 3 clauses. Il est installé séparément.
- **FFmpeg** (optionnel, mais nécessaire pour l’audio MP3 et la fusion vidéo) : n’est pas inclus dans ce dépôt. FFmpeg est sous LGPL 2.1 ou plus, avec des parties sous GPL selon la façon dont il est compilé. Voir [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html).
- **Icône et page** : créées pour ce projet, sans éléments tiers.
- Rédigé avec l’aide de l’IA Claude Haiku 5.5 (Anthropic).

## Avertissement

Cet outil est fourni tel quel, sans garantie. L’utilisateur est seul responsable de l’usage qu’il en fait. Téléchargez uniquement des contenus libres de droits, des contenus que vous avez le droit de copier, ou des contenus dont l’auteur autorise le téléchargement. Respectez les conditions d’utilisation des sites concernés. Ce logiciel n’est ni affilié, ni approuvé, ni soutenu par YouTube, Google ni aucune plateforme. Ce texte n’est pas un avis juridique.
