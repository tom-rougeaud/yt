# -*- coding: utf-8 -*-
# =============================================================================
# YT-DL-TR, téléchargeur audio et vidéo (yt-dlp) : serveur local
# Modèle d'IA utilisé pour la rédaction : Claude Haiku 5.5 (Anthropic)
#
# Le serveur tourne uniquement sur ce PC (127.0.0.1). La page web (index.html)
# lui demande la liste des dossiers, crée un dossier si besoin, puis lance
# yt-dlp avec le lien et le mode choisis.
#
# Installation : pip install flask yt-dlp   (FFmpeg conseillé pour l’audio/vidéo)
# Lancement    : python app.py   puis ouvrir http://127.0.0.1:5000
#
# Licences et attributions :
#   - yt-dlp : The Unlicense (domaine public), https://github.com/yt-dlp/yt-dlp
#   - Flask  : licence BSD à 3 clauses, https://github.com/pallets/flask
#   - FFmpeg (optionnel, installé séparément, non inclus) : LGPL 2.1+ avec
#     parties GPL selon la version, https://ffmpeg.org/legal.html
#
# Avertissement : outil fourni sans garantie. L’utilisateur est seul responsable
# de l’usage qu’il en fait. Respectez le droit d’auteur et les conditions d’utilisation
# des sites. Ce logiciel n’est ni affilié ni approuvé par YouTube ni par Google.
# =============================================================================

import glob
import re
import os
import shutil
import string
import subprocess
import sys
import threading
import uuid
import webbrowser

from flask import Flask, Response, jsonify, request, send_from_directory
import yt_dlp

# Version exécutable (.exe PyInstaller) : les fichiers sont dans sys._MEIPASS.
# Sinon : le dossier de ce fichier.
EXE_GELE = getattr(sys, "frozen", False)
DOSSIER_APP = sys._MEIPASS if EXE_GELE else os.path.dirname(os.path.abspath(__file__))

# FFmpeg : dans l’exe (ffmpeg.exe fourni à la compilation), sinon celui du PATH
if EXE_GELE and os.path.exists(os.path.join(DOSSIER_APP, "ffmpeg.exe")):
    CHEMIN_FFMPEG = DOSSIER_APP
else:
    CHEMIN_FFMPEG = shutil.which("ffmpeg")

app = Flask(__name__)
APPLI_VERSION = "1.6.1"

# Audio : débit fixe du MP3 (192 kbit/s, bon compromis qualité / poids)
DEBIT_AUDIO_KBPS = 192
# Découpage en tronçons : durée en secondes pour 10 min, 30 min et 1 h
# Qualités vidéo proposées : hauteur maximale en pixels (None = meilleure disponible)
QUALITES_VIDEO = {"max": None, "1080": 1080, "720": 720, "480": 480, "360": 360}
DECOUPES_SECONDES = {"10": 600, "30": 1800, "60": 3600}
# Limite de poids par tronçon (100 Mo), utilisée par le découpage « par poids »
POIDS_MAX_OCTETS = 100 * 1000 * 1000


def duree_par_poids(fichier):
    # Durée maximale d’un tronçon pour rester sous 100 Mo, calculée à partir du
    # débit réel du fichier (taille × 8 ÷ durée), avec une marge de 5 %, plafonnée à 1 h
    duree = duree_audio(fichier)
    if not duree:
        raise RuntimeError("durée du fichier audio illisible")
    debit_reel = os.path.getsize(fichier) * 8 / duree  # bit/s
    secondes = POIDS_MAX_OCTETS * 8 / debit_reel
    return max(1, min(3600, int(secondes * 0.95)))


def duree_audio(fichier):
    # Lit la durée (en secondes) affichée par FFmpeg : « Duration: 00:01:30.50 »
    sortie = subprocess.run([executable_ffmpeg(), "-hide_banner", "-i", fichier],
                            capture_output=True, text=True).stderr
    correspondance = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", sortie)
    if not correspondance:
        return 0
    h, m, s = correspondance.groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


@app.before_request
def verifier_hote():
    # Anti « DNS rebinding » : refuse les requêtes qui ne visent pas ce PC.
    # Une page web malveillante ne peut ainsi pas piloter l’appli via son propre nom de domaine.
    hote = request.host.split(":")[0]
    if hote not in ("127.0.0.1", "localhost"):
        return jsonify(ok=False, message="Accès refusé."), 403


# -----------------------------------------------------------------------------
# Pages et fichiers de l’appli
# -----------------------------------------------------------------------------

@app.route("/")
def accueil():
    # Page principale
    return send_from_directory(DOSSIER_APP, "index.html")


@app.route("/apropos")
def page_apropos():
    # Pages d’information : à propos, données, confidentialité
    return send_from_directory(DOSSIER_APP, "apropos.html")


@app.route("/donnees")
def page_donnees():
    return send_from_directory(DOSSIER_APP, "donnees.html")


@app.route("/confidentialite")
def page_confidentialite():
    return send_from_directory(DOSSIER_APP, "confidentialite.html")


@app.route("/manifest.json")
def manifeste():
    # Fiche d’installation de l’appli sur l’écran d’accueil (PWA)
    return jsonify({
        "name": "YT-DL-TR, téléchargeur audio et vidéo",
        "short_name": "YT-DL-TR",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#1d1f3b",
        "theme_color": "#1d1f3b",
        "icons": [
            {"src": "/icone-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icone-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    })


@app.route("/icone-192.png")
@app.route("/icone-512.png")
def icone():
    # Fichiers d’icône de l’appli (onglet du navigateur, écran d’accueil)
    return send_from_directory(DOSSIER_APP, request.path.lstrip("/"))


@app.route("/sw.js")
def service_worker():
    # Service worker minimal : indispensable pour l’installation sur PC et Android
    contenu = "self.addEventListener('fetch', () => {});"
    return Response(contenu, mimetype="application/javascript")


# -----------------------------------------------------------------------------
# Navigation dans les dossiers du PC
# -----------------------------------------------------------------------------

def lister_lecteurs():
    # Sous Windows : liste les lecteurs existants (C:\\, D:\\…)
    return [f"{lettre}:\\" for lettre in string.ascii_uppercase
            if os.path.exists(f"{lettre}:\\")]


@app.route("/api/dossiers")
def dossiers():
    # Renvoie le chemin courant, le dossier parent et les sous-dossiers.
    # Sans chemin : affiche les lecteurs (Windows) ou la racine (autres systèmes).
    chemin = (request.args.get("chemin") or "").strip()

    if not chemin:
        if os.name == "nt":
            return jsonify(ok=True, chemin="", parent=None,
                           dossiers=[{"nom": l, "chemin": l} for l in lister_lecteurs()])
        chemin = os.path.abspath(os.sep)

    if not os.path.isdir(chemin):
        return jsonify(ok=False, message="Ce dossier n’existe pas."), 404

    try:
        noms = sorted(os.listdir(chemin), key=str.lower)
    except PermissionError:
        return jsonify(ok=False, message="Accès refusé à ce dossier."), 403

    sous_dossiers = []
    for nom in noms:
        complet = os.path.join(chemin, nom)
        # On cache les dossiers cachés et ceux qu’on ne peut pas lire
        if nom.startswith(".") or not os.path.isdir(complet):
            continue
        if not os.access(complet, os.R_OK):
            continue
        sous_dossiers.append({"nom": nom, "chemin": complet})

    parent = os.path.dirname(chemin.rstrip("\\/"))
    if parent == chemin or not parent:
        # Racine d’un lecteur : le parent est la liste des lecteurs
        parent = "" if os.name == "nt" else None

    return jsonify(ok=True, chemin=chemin, parent=parent, dossiers=sous_dossiers)


@app.route("/api/creer-dossier", methods=["POST"])
def creer_dossier():
    # Crée un nouveau sous-dossier dans le dossier courant
    donnees = request.get_json(silent=True) or {}
    parent = (donnees.get("chemin") or "").strip()
    nom = (donnees.get("nom") or "").strip()

    # Le nom ne doit contenir aucun séparateur de chemin
    interdits = set('\\/:*?"<>|')
    if not nom or any(c in interdits for c in nom) or nom in (".", ".."):
        return jsonify(ok=False, message="Nom de dossier non valide."), 400
    if not os.path.isdir(parent):
        return jsonify(ok=False, message="Dossier parent introuvable."), 404

    nouveau = os.path.join(parent, nom)
    try:
        os.makedirs(nouveau, exist_ok=True)
    except OSError as erreur:
        return jsonify(ok=False, message=f"Création impossible : {erreur}"), 400

    return jsonify(ok=True, chemin=nouveau)


# -----------------------------------------------------------------------------
# Téléchargement
# -----------------------------------------------------------------------------

@app.route("/telecharger", methods=["POST"])
def telecharger():
    # Reçoit le lien, le mode (audio ou vidéo), le dossier et le découpage éventuel
    donnees = request.get_json(silent=True) or {}
    lien = (donnees.get("lien") or "").strip()
    mode = donnees.get("mode", "video")
    dossier = (donnees.get("dossier") or "").strip()
    # Découpage : "" (aucun), "10", "30", "60" (minutes), "poids" (≤ 100 Mo) ou "perso" (tronçons choisis)
    decoupe = (donnees.get("decoupe") or "").strip()
    # Qualité vidéo : "max" (meilleure disponible) ou une hauteur d’image en pixels
    qualite = (donnees.get("qualite") or "max").strip()

    # Contrôles avant de lancer le téléchargement
    if not lien.startswith(("http://", "https://")):
        return jsonify(ok=False, message="Le lien doit commencer par http:// ou https://"), 400
    if mode not in ("audio", "video"):
        return jsonify(ok=False, message="Mode inconnu."), 400
    if decoupe not in ("", "10", "30", "60", "poids", "perso"):
        return jsonify(ok=False, message="Taille de découpage inconnue."), 400
    if qualite not in QUALITES_VIDEO:
        return jsonify(ok=False, message="Qualité vidéo inconnue."), 400
    troncons = []
    if decoupe == "perso":
        troncons, erreur_troncons = parser_troncons(donnees.get("troncons"))
        if erreur_troncons:
            return jsonify(ok=False, message=erreur_troncons), 400
    if not dossier or not os.path.isabs(dossier):
        return jsonify(ok=False, message="Choisissez un dossier de destination."), 400
    # FFmpeg est requis (conversion MP3, fusion audio/vidéo et découpage)
    if not CHEMIN_FFMPEG:
        return jsonify(ok=False, message="FFmpeg est introuvable. Double-cliquez sur Installer.bat, puis relancez Lancer.bat."), 400
    try:
        os.makedirs(dossier, exist_ok=True)
    except OSError as erreur:
        return jsonify(ok=False, message=f"Dossier inutilisable : {erreur}"), 400

    # Avec découpage, le fichier complet est d’abord téléchargé dans un dossier temporaire
    dossier_travail = os.path.join(dossier, "_tmp-" + uuid.uuid4().hex[:8]) if decoupe else dossier

    # Options yt-dlp selon le mode
    options = {
        # Pas de cache yt-dlp : rien n’est conservé sur le PC après le téléchargement
        "cachedir": False,
        # Le % du chemin est doublé pour ne pas être lu comme un modèle yt-dlp
        # Vidéo : la hauteur (360p, 1080p…) est ajoutée au nom, pour garder chaque qualité
        "outtmpl": os.path.join(dossier_travail.replace("%", "%%"),
                                ("%(title)s [%(height)sp].%(ext)s" if mode == "video" else "%(title)s.%(ext)s")),
        # Un fichier déjà présent au même nom est remplacé (sinon yt-dlp ne retélécharge pas)
        "overwrites": True,
        "ffmpeg_location": CHEMIN_FFMPEG,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    if mode == "audio":
        # Son seul, converti en MP3 à 192 kbit/s (FFmpeg requis)
        options["format"] = "bestaudio/best"
        options["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": str(DEBIT_AUDIO_KBPS),
        }]
    else:
        # Meilleure vidéo et meilleur son, fusionnés en MP4 (FFmpeg requis)
        # Hauteur maximale choisie (ou pas de limite) ; repli sur la meilleure qualité si absente
        hauteur = QUALITES_VIDEO[qualite]
        if hauteur:
            options["format"] = f"bestvideo[height<={hauteur}]+bestaudio/best[height<={hauteur}]/best"
        else:
            options["format"] = "bestvideo+bestaudio/best"
        options["merge_output_format"] = "mp4"

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([lien])
        if not decoupe:
            return jsonify(ok=True, message=f"Terminé ! Fichier enregistré dans {dossier}")

        # Découpage : le fichier complet est coupé en tronçons
        extension = ".mp3" if mode == "audio" else ".mp4"
        fichiers = glob.glob(os.path.join(dossier_travail, "*" + extension))
        if not fichiers:
            raise RuntimeError("aucun fichier " + extension + " n’a été produit")
        source = fichiers[0]
        titre = os.path.splitext(os.path.basename(source))[0]
        destination = dossier_sans_doublon(os.path.join(dossier, titre))

        if decoupe == "perso":
            nombre = decouper_personnalise(source, destination, troncons, extension)
        else:
            secondes = duree_par_poids(source) if decoupe == "poids" else DECOUPES_SECONDES[decoupe]
            nombre = decouper_fixe(source, destination, secondes, extension)
            if decoupe == "poids":
                # Contrôle réel : aucun tronçon ne doit dépasser 100 Mo
                trop_lourds = [f for f in glob.glob(os.path.join(destination, "partie-*" + extension))
                               if os.path.getsize(f) > POIDS_MAX_OCTETS]
                if trop_lourds:
                    raise RuntimeError(f"{len(trop_lourds)} tronçon(s) dépassent 100 Mo ; choisissez 30 min")
    except Exception as erreur:
        return jsonify(ok=False, message=f"Échec du téléchargement : {erreur}"), 500
    finally:
        # Le fichier complet temporaire est supprimé dans tous les cas
        if decoupe:
            shutil.rmtree(dossier_travail, ignore_errors=True)

    return jsonify(ok=True, message=f"Terminé ! {nombre} tronçon(s) enregistré(s) dans {destination}")


def temps_en_secondes(texte):
    # Convertit « hh:mm:ss » (ou « mm:ss ») en secondes ; renvoie None si le format est faux
    morceaux = str(texte or "").strip().split(":")
    if len(morceaux) not in (2, 3):
        return None
    try:
        valeurs = [float(m) for m in morceaux]
    except ValueError:
        return None
    if any(v < 0 for v in valeurs) or any(v >= 60 for v in valeurs[1:]):
        return None
    secondes = 0.0
    for valeur in valeurs:
        secondes = secondes * 60 + valeur
    return secondes


def nettoyer_nom(texte):
    # Retire les caractères interdits dans un nom de fichier Windows ou Mac
    interdits = '\\/:*?"<>|'
    propre = "".join(c for c in str(texte or "") if c not in interdits and c.isprintable())
    return propre.strip(" .")[:80]


def parser_troncons(brut):
    # Vérifie la liste des tronçons personnalisés envoyée par la page
    if not isinstance(brut, list) or not brut:
        return [], "Ajoutez au moins un tronçon."
    resultat, noms_utilises = [], set()
    for numero, troncon in enumerate(brut, 1):
        debut = temps_en_secondes((troncon or {}).get("debut"))
        fin = temps_en_secondes((troncon or {}).get("fin"))
        if debut is None or fin is None:
            return [], f"Tronçon {numero} : écrivez le début et la fin au format hh:mm:ss."
        if fin <= debut:
            return [], f"Tronçon {numero} : la fin doit être après le début."
        nom = nettoyer_nom((troncon or {}).get("nom")) or f"partie-{numero:03d}"
        # Deux tronçons ne peuvent pas porter le même nom
        candidat, suffixe = nom, 2
        while candidat.lower() in noms_utilises:
            candidat = f"{nom} ({suffixe})"
            suffixe += 1
        noms_utilises.add(candidat.lower())
        resultat.append((debut, fin, candidat))
    return resultat, ""


def executable_ffmpeg():
    # Chemin complet de ffmpeg : CHEMIN_FFMPEG est un dossier dans l’exe, ou le fichier trouvé dans le PATH
    if os.path.isdir(CHEMIN_FFMPEG):
        nom = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        return os.path.join(CHEMIN_FFMPEG, nom)
    return CHEMIN_FFMPEG


def dossier_sans_doublon(chemin):
    # Évite d’écraser un dossier existant : ajoute « (2) », « (3)… » si besoin
    candidat, numero = chemin, 2
    while os.path.exists(candidat):
        candidat = f"{chemin} ({numero})"
        numero += 1
    return candidat


def decouper_fixe(fichier, destination, secondes, extension):
    # Coupe le fichier en tronçons de « secondes » chacun : partie-001.mp3 (ou .mp4), partie-002…
    # « -c copy » recopie sans réencoder : la qualité est conservée (coupe au plus près d’une image clé en vidéo)
    os.makedirs(destination, exist_ok=True)
    modele = os.path.join(destination, "partie-%03d" + extension)
    subprocess.run(
        [executable_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
         "-i", fichier, "-f", "segment", "-segment_time", str(secondes),
         "-reset_timestamps", "1", "-segment_start_number", "1", "-c", "copy", modele],
        check=True,
    )
    return len(glob.glob(os.path.join(destination, "partie-*" + extension)))


def decouper_personnalise(fichier, destination, troncons, extension):
    # Coupe le fichier aux débuts et fins choisis, un fichier par tronçon, avec le nom donné
    duree = duree_audio(fichier)
    if duree and any(fin > duree + 1 for _, fin, _ in troncons):
        raise RuntimeError(f"un tronçon dépasse la fin du fichier (durée : {int(duree)} s)")
    os.makedirs(destination, exist_ok=True)
    for debut, fin, nom in troncons:
        if extension == ".mp3":
            codecs = ["-c", "copy"]
        else:
            # Vidéo : réencodage pour une coupe exacte à la seconde près
            codecs = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                      "-c:a", "aac", "-b:a", f"{DEBIT_AUDIO_KBPS}k"]
        subprocess.run(
            [executable_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
             "-ss", f"{debut:.3f}", "-i", fichier, "-t", f"{fin - debut:.3f}"]
            + codecs + [os.path.join(destination, nom + extension)],
            check=True,
        )
    return len(troncons)



@app.route("/api/version")
def version():
    # Version du moteur yt-dlp intégré, et version de l’appli (pour savoir si une mise à jour existe)
    return jsonify(ok=True, yt_dlp=yt_dlp.version.__version__, appli=APPLI_VERSION)


@app.route("/api/quitter", methods=["POST"])
def quitter():
    # Arrête le serveur local après avoir répondu à la page (libère le fichier de l’exe)
    threading.Timer(0.5, lambda: os._exit(0)).start()
    return jsonify(ok=True, message="L’appli se ferme. Vous pouvez fermer cet onglet.")


@app.route("/api/effacer-traces", methods=["POST"])
def effacer_traces():
    # Supprime le cache éventuel laissé par d’anciennes versions de yt-dlp
    dossier_cache = os.path.join(os.path.expanduser(os.getenv("XDG_CACHE_HOME", "~/.cache")), "yt-dlp")
    if os.path.isdir(dossier_cache):
        shutil.rmtree(dossier_cache, ignore_errors=True)
    return jsonify(ok=True, message="Traces effacées. Les fichiers téléchargés restent dans leur dossier.")


def ouvrir_navigateur():
    # Ouvre la page dans le navigateur après le démarrage du serveur
    webbrowser.open("http://127.0.0.1:5000/")


if __name__ == "__main__":
    # Écoute seulement sur ce PC, jamais sur le réseau
    if EXE_GELE:
        threading.Timer(2.0, ouvrir_navigateur).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
