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
import urllib.parse
import urllib.request
import re
import os
import queue
import random
import shutil
import string
import subprocess
import sys
import threading
import time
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
APPLI_VERSION = "1.12.4"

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

def valider_demande(donnees):
    # Contrôle une demande de téléchargement.
    # Renvoie (paramètres, None) si elle est bonne, sinon (None, (message, code HTTP))
    lien = (donnees.get("lien") or "").strip()
    mode = donnees.get("mode", "video")
    dossier = (donnees.get("dossier") or "").strip()
    # Découpage : "" (aucun), "10", "30", "60" (minutes), "poids" (≤ 100 Mo) ou "perso" (tronçons choisis)
    decoupe = (donnees.get("decoupe") or "").strip()
    # Qualité vidéo : "max" (meilleure disponible) ou une hauteur d’image en pixels
    qualite = (donnees.get("qualite") or "max").strip()

    if not lien.startswith(("http://", "https://")):
        return None, ("Le lien doit commencer par http:// ou https://", 400)
    if mode not in ("audio", "video"):
        return None, ("Mode inconnu.", 400)
    if decoupe not in ("", "10", "30", "60", "poids", "perso"):
        return None, ("Taille de découpage inconnue.", 400)
    if qualite not in QUALITES_VIDEO:
        return None, ("Qualité vidéo inconnue.", 400)
    troncons = []
    if decoupe == "perso":
        troncons, erreur_troncons = parser_troncons(donnees.get("troncons"))
        if erreur_troncons:
            return None, (erreur_troncons, 400)
    if not dossier or not os.path.isabs(dossier):
        return None, ("Choisissez un dossier de destination.", 400)
    # FFmpeg est requis (conversion MP3, fusion audio/vidéo et découpage)
    if not CHEMIN_FFMPEG:
        return None, ("FFmpeg est introuvable. Double-cliquez sur Installer.bat, puis relancez Lancer.bat.", 400)
    try:
        os.makedirs(dossier, exist_ok=True)
    except OSError as erreur:
        return None, (f"Dossier inutilisable : {erreur}", 400)

    return {"lien": lien, "mode": mode, "dossier": dossier, "decoupe": decoupe,
            "qualite": qualite, "troncons": troncons}, None


class TelechargementAnnule(Exception):
    # Levée quand l’utilisateur annule un téléchargement en cours
    pass


def executer_telechargement(p, rappel=None, annule=None):
    # Télécharge (et découpe si demandé). « rappel(etape, pourcentage) » informe de l’avancement.
    # Renvoie le message de fin, ou lève une exception en cas d’erreur.
    def dire(etape, pourcentage):
        if rappel:
            rappel(etape, pourcentage)

    lien, mode, dossier = p["lien"], p["mode"], p["dossier"]
    decoupe, qualite, troncons = p["decoupe"], p["qualite"], p["troncons"]

    # Avec découpage, le fichier complet est d’abord téléchargé dans un dossier temporaire
    dossier_travail = os.path.join(dossier, "_tmp-" + uuid.uuid4().hex[:8]) if decoupe else dossier

    # Pendant le téléchargement, yt-dlp signale les octets reçus : on les traduit en pourcentage
    def crochet_progression(d):
        if annule and annule():
            raise TelechargementAnnule("Annulé par l’utilisateur")
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            recu = d.get("downloaded_bytes") or 0
            if total:
                dire("Téléchargement", min(90.0, recu * 90.0 / total))
        elif d.get("status") == "finished":
            dire("Préparation", 90.0)

    # Pendant la conversion ou la fusion, FFmpeg n’indique pas l’avancement : on affiche l’étape
    def crochet_traitement(d):
        nom = d.get("postprocessor", "")
        libelle = {"Merger": "Fusion audio et vidéo", "ExtractAudio": "Conversion en MP3"}.get(nom, "Traitement")
        if d.get("status") == "started":
            dire(libelle, 93.0)
        elif d.get("status") == "finished":
            dire(libelle + " terminé", 97.0)

    # Options yt-dlp selon le mode
    options = {
        # Pas de cache yt-dlp : rien n’est conservé sur le PC après le téléchargement
        "cachedir": False,
        # Titres et textes en français quand YouTube propose une version française
        "http_headers": {"Accept-Language": "fr-FR,fr;q=0.9"},
        # Fusion vidéo + son : index MP4 placé au début du fichier, pour que le curseur marche dès le départ
        "postprocessor_args": {"merger": ["-movflags", "+faststart"]},
        # Une seule pause, celle de la file (aléatoire, entre deux vidéos) : pas de pause supplémentaire
        # La hauteur (360p, 1080p…) est ajoutée au nom vidéo, pour garder chaque qualité
        "outtmpl": os.path.join(dossier_travail.replace("%", "%%"),
                                ("%(title)s [%(height)sp].%(ext)s" if mode == "video" else "%(title)s.%(ext)s")),
        # Un fichier déjà présent au même nom est remplacé (sinon yt-dlp ne retélécharge pas)
        "overwrites": True,
        "ffmpeg_location": CHEMIN_FFMPEG,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        # La barre de progression est affichée dans la page : on coupe celle de la console
        "noprogress": True,
        "progress_hooks": [crochet_progression],
        "postprocessor_hooks": [crochet_traitement],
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
        if annule and annule():
            raise TelechargementAnnule("Annulé par l’utilisateur")
        if not decoupe:
            return f"Terminé ! Fichier enregistré dans {dossier}"

        # Découpage : le fichier complet est coupé en tronçons
        dire("Découpage en tronçons", 98.0)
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
        return f"Terminé ! {nombre} tronçon(s) enregistré(s) dans {destination}"
    except BaseException:
        # Annulation ou erreur : on supprime les fichiers incomplets (.part) laissés par yt-dlp
        for partiel in glob.glob(os.path.join(dossier_travail, "*.part")):
            try:
                os.remove(partiel)
            except OSError:
                pass
        raise
    finally:
        # Le fichier complet temporaire est supprimé dans tous les cas
        if decoupe:
            shutil.rmtree(dossier_travail, ignore_errors=True)


@app.route("/telecharger", methods=["POST"])
def telecharger():
    # Téléchargement direct : la page attend la fin (comportement d’origine, conservé)
    params, erreur = valider_demande(request.get_json(silent=True) or {})
    if erreur:
        return jsonify(ok=False, message=erreur[0]), erreur[1]
    try:
        message = executer_telechargement(params)
    except Exception as erreur_telechargement:
        return jsonify(ok=False, message=f"Échec du téléchargement : {erreur_telechargement}"), 500
    return jsonify(ok=True, message=message)


# -----------------------------------------------------------------------------
# File d’attente : un téléchargement à la fois, avec une pause entre deux
# -----------------------------------------------------------------------------

# Pause (en secondes) entre deux téléchargements, pour ne pas être bloqué par le site
PAUSE_BORNES = {"min": 3, "max": 10}  # pause aléatoire entre deux téléchargements (réglable)
TENTATIVES_MAX = 2     # nouveaux essais après un refus 403 de YouTube
PAUSE_BLOCAGE = 15 * 60  # si YouTube bloque : on attend 15 minutes
PAUSE_JUSQUA = [None]  # date (secondes) jusqu’à laquelle la file est en pause après un blocage
ANNULES = set()        # identifiants à annuler pendant leur téléchargement
TACHES = {}  # identifiant -> état d’un téléchargement (statut, pourcentage, étape, message)
TACHES_VERROU = threading.Lock()
FILE_ATTENTE = queue.Queue()
_file_demarree = False


def dossier_appli():
    # Dossier où se trouvent l’appli (et l’exécutable Windows)
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def journaliser(texte):
    # Ajoute une ligne horodatée au journal local (journal.txt). Rien n’est envoyé ailleurs.
    horodatage = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(os.path.join(dossier_appli(), "journal.txt"), "a", encoding="utf-8") as fichier:
            fichier.write(f"{horodatage}  {texte}\n")
    except OSError:
        pass


def notifier_windows(titre, texte):
    # Bulle de notification Windows (sans rien installer) ; sans effet sur les autres systèmes
    if sys.platform != "win32":
        return
    echappe = lambda s: s.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Windows.Forms;Add-Type -AssemblyName System.Drawing;"
        "$n=New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon=[System.Drawing.SystemIcons]::Warning;$n.Visible=$true;"
        f"$n.ShowBalloonTip(8000,'{echappe(titre)}','{echappe(texte)}',"
        "[System.Windows.Forms.ToolTipIcon]::Warning);"
        "Start-Sleep -Seconds 9;$n.Dispose()"
    )
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        pass


def creer_tache(params, titre=""):
    # Ajoute un téléchargement à la file et renvoie son identifiant
    identifiant = uuid.uuid4().hex[:12]
    with TACHES_VERROU:
        TACHES[identifiant] = {
            "id": identifiant,
            "titre": (titre or params["lien"])[:200],
            "statut": "en attente",
            "pourcent": 0.0,
            "etape": "En attente",
            "message": "",
            "params": params,
            "tentatives": 0,
        }
        # On garde au plus 300 entrées : on retire les plus anciennes terminées
        for vieux in list(TACHES.keys()):
            if len(TACHES) <= 300:
                break
            if TACHES[vieux]["statut"] in ("termine", "erreur"):
                del TACHES[vieux]
    FILE_ATTENTE.put(identifiant)
    return identifiant


def executer_tache(identifiant):
    with TACHES_VERROU:
        tache = TACHES[identifiant]
        if tache["statut"] != "en attente":
            return  # annulé avant de commencer
        tache["statut"] = "en cours"

    def rappel(etape, pourcentage):
        with TACHES_VERROU:
            tache["etape"] = etape
            tache["pourcent"] = round(pourcentage, 1)

    journaliser(f"Début : {tache['params'].get('lien', '')}")
    try:
        message = executer_telechargement(tache["params"], rappel, lambda: identifiant in ANNULES)
        journaliser(f"Terminé : {tache['titre']}")
        with TACHES_VERROU:
            tache.update(statut="termine", pourcent=100.0, etape="Terminé", message=message)
    except TelechargementAnnule:
        with TACHES_VERROU:
            tache.update(statut="annule", etape="Annulé", message="Téléchargement annulé.")
    except Exception as erreur:
        # Texte nettoyé des codes de couleur de la console
        texte = re.sub(r"\x1b\[[0-9;]*m", "", str(erreur))
        # Refus ponctuel de YouTube (403) : on remet la vidéo en fin de file, sans attendre
        if "403" in texte and tache["tentatives"] < TENTATIVES_MAX:
            with TACHES_VERROU:
                tache["tentatives"] += 1
                tache.update(statut="en attente", etape="Nouvel essai", pourcent=0.0,
                             message=f"Refus de YouTube (403). Nouvel essai {tache['tentatives']}/{TENTATIVES_MAX}, à la fin de la file.")
            journaliser(f"Refus 403, nouvel essai {tache['tentatives']}/{TENTATIVES_MAX} : {tache['titre']} | {texte}")
            FILE_ATTENTE.put(identifiant)
            return
        with TACHES_VERROU:
            tache.update(statut="erreur", etape="Erreur", message=f"Échec : {texte}")
        journaliser(f"ERREUR : {tache['titre']} | {texte}")
        notifier_windows("YT-DL-TR : téléchargement en erreur", tache["titre"][:120])
        # YouTube bloque (trop de requêtes ou demande de confirmer qu’on n’est pas un robot) :
        # on met la file en pause longue au lieu de continuer à solliciter le site
        if any(signe in texte for signe in ("429", "Too Many Requests", "confirm you", "not a bot")):
            PAUSE_JUSQUA[0] = time.time() + PAUSE_BLOCAGE
            journaliser("Blocage YouTube : file en pause 15 minutes")
            with TACHES_VERROU:
                tache["message"] += " YouTube a bloqué les requêtes : la file est en pause 15 minutes."
    finally:
        with TACHES_VERROU:
            ANNULES.discard(identifiant)


def boucle_file():
    # Tourne en arrière-plan : traite les téléchargements un par un
    while True:
        identifiant = FILE_ATTENTE.get()
        try:
            executer_tache(identifiant)
        finally:
            FILE_ATTENTE.task_done()
        # Pause après blocage, sinon pause aléatoire entre deux téléchargements
        if PAUSE_JUSQUA[0] and PAUSE_JUSQUA[0] > time.time():
            time.sleep(PAUSE_JUSQUA[0] - time.time())
            PAUSE_JUSQUA[0] = None
        pause = random.uniform(PAUSE_BORNES["min"], PAUSE_BORNES["max"])
        time.sleep(pause)


def demarrer_file():
    # Lance le traitement de la file une seule fois
    global _file_demarree
    with TACHES_VERROU:
        if _file_demarree:
            return
        _file_demarree = True
    threading.Thread(target=boucle_file, daemon=True).start()


@app.route("/api/telechargements", methods=["POST"])
def ajouter_telechargement():
    donnees = request.get_json(silent=True) or {}
    params, erreur = valider_demande(donnees)
    if erreur:
        return jsonify(ok=False, message=erreur[0]), erreur[1]
    identifiant = creer_tache(params, str(donnees.get("titre", ""))[:200])
    demarrer_file()
    return jsonify(ok=True, id=identifiant, message="Ajouté à la file d’attente.")


@app.route("/api/telechargements-liste", methods=["POST"])
def ajouter_liste():
    # Ajoute plusieurs vidéos d’un coup (sans découpage)
    donnees = request.get_json(silent=True) or {}
    liens = donnees.get("liens") or []
    if not isinstance(liens, list) or not liens or len(liens) > 200:
        return jsonify(ok=False, message="Sélectionnez entre 1 et 200 vidéos."), 400
    # On contrôle toutes les demandes avant d’en ajouter une seule
    prets = []
    for entree in liens:
        entree = entree if isinstance(entree, dict) else {}
        params, erreur = valider_demande({
            "lien": entree.get("url", ""),
            "mode": donnees.get("mode", "video"),
            "dossier": donnees.get("dossier", ""),
            "qualite": donnees.get("qualite", "1080"),
            "decoupe": "",
        })
        if erreur:
            return jsonify(ok=False, message=erreur[0]), erreur[1]
        prets.append((params, str(entree.get("titre", ""))[:200]))
    for params, titre in prets:
        creer_tache(params, titre)
    demarrer_file()
    return jsonify(ok=True, message=f"{len(prets)} vidéo(s) ajoutée(s) à la file d’attente.")


@app.route("/api/telechargements")
def etat_telechargements():
    # Renvoie l’état de chaque téléchargement (sans les paramètres internes)
    with TACHES_VERROU:
        taches = [{cle: valeur for cle, valeur in t.items() if cle != "params"} for t in TACHES.values()]
    pause = PAUSE_JUSQUA[0] if PAUSE_JUSQUA[0] and PAUSE_JUSQUA[0] > time.time() else None
    return jsonify(ok=True, taches=taches, pause_jusqua=pause)


@app.route("/api/annuler", methods=["POST"])
def annuler_telechargement():
    # Annule un téléchargement : supprimé s’il attend, interrompu s’il est en cours
    identifiant = str((request.get_json(silent=True) or {}).get("id", ""))
    with TACHES_VERROU:
        tache = TACHES.get(identifiant)
        if not tache or tache["statut"] not in ("en attente", "en cours"):
            return jsonify(ok=False, message="Ce téléchargement ne peut plus être annulé."), 404
        if tache["statut"] == "en attente":
            tache.update(statut="annule", etape="Annulé", message="Téléchargement annulé.")
        else:
            ANNULES.add(identifiant)
    return jsonify(ok=True, message="Annulation demandée.")


@app.route("/api/miniature")
def miniature():
    # Relaie une miniature YouTube (seuls les hôtes ytimg.com sont acceptés)
    adresse = request.args.get("u", "")
    analyse = urllib.parse.urlparse(adresse)
    if analyse.scheme != "https" or not (analyse.hostname or "").endswith("ytimg.com"):
        return Response(status=400)
    try:
        with urllib.request.urlopen(adresse, timeout=10) as reponse:
            type_image = reponse.headers.get_content_type()
            donnees = reponse.read(300_000)
    except Exception:
        return Response(status=404)
    if not type_image.startswith("image/"):
        return Response(status=400)
    resultat = Response(donnees, mimetype=type_image)
    resultat.headers["Cache-Control"] = "max-age=86400"
    return resultat


@app.route("/api/dossier-defaut")
def dossier_defaut():
    # Dossier proposé par défaut : le Bureau (ou Téléchargements) de l’utilisateur, s’il existe
    maison = os.path.expanduser("~")
    for nom in ("Desktop", "Bureau", os.path.join("OneDrive", "Desktop"), os.path.join("OneDrive", "Bureau"),
                "Downloads", "Téléchargements"):
        chemin = os.path.join(maison, nom)
        if os.path.isdir(chemin):
            return jsonify(ok=True, dossier=chemin)
    return jsonify(ok=True, dossier="")


@app.route("/api/reglages", methods=["POST"])
def reglages():
    # Modifie la pause entre deux téléchargements (en secondes, entre 1 et 60)
    donnees = request.get_json(silent=True) or {}
    try:
        mini = float(donnees.get("min", PAUSE_BORNES["min"]))
        maxi = float(donnees.get("max", PAUSE_BORNES["max"]))
    except (TypeError, ValueError):
        return jsonify(ok=False, message="Valeurs de pause invalides."), 400
    if not (1 <= mini <= maxi <= 60):
        return jsonify(ok=False, message="La pause doit être comprise entre 1 et 60 secondes."), 400
    PAUSE_BORNES.update(min=mini, max=maxi)
    journaliser(f"Pause réglée : {mini:g} à {maxi:g} secondes")
    return jsonify(ok=True, message=f"Pause entre vidéos : de {mini:g} à {maxi:g} secondes.")


@app.route("/api/annuler-tout", methods=["POST"])
def annuler_tout():
    # Annule tous les téléchargements : ceux qui attendent sont retirés, celui en cours est interrompu
    with TACHES_VERROU:
        for identifiant, tache in TACHES.items():
            if tache["statut"] == "en attente":
                tache.update(statut="annule", etape="Annulé", message="Téléchargement annulé.")
            elif tache["statut"] == "en cours":
                ANNULES.add(identifiant)
    return jsonify(ok=True, message="Tous les téléchargements sont annulés.")


@app.route("/api/vider-termines", methods=["POST"])
def vider_termines():
    # Retire de la liste les téléchargements terminés, annulés ou en erreur
    with TACHES_VERROU:
        for identifiant in list(TACHES.keys()):
            if TACHES[identifiant]["statut"] in ("termine", "erreur", "annule"):
                del TACHES[identifiant]
    return jsonify(ok=True)


@app.route("/api/lister", methods=["POST"])
def lister_videos():
    # Lit la liste des vidéos d’une chaîne ou d’une playlist, sans rien télécharger
    lien = ((request.get_json(silent=True) or {}).get("lien") or "").strip()
    if not lien.startswith(("http://", "https://")):
        return jsonify(ok=False, message="Le lien doit commencer par http:// ou https://"), 400
    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "playlistend": 200,
        "cachedir": False,
        "http_headers": {"Accept-Language": "fr-FR,fr;q=0.9"},
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(lien, download=False)
    except Exception as erreur:
        return jsonify(ok=False, message=f"Impossible de lire cette page : {erreur}"), 500
    if not info:
        return jsonify(ok=False, message="Aucune vidéo trouvée à ce lien."), 404
    entrees = info.get("entries")
    if entrees is None:
        entrees = [info]
    videos = []
    for entree in entrees:
        if not entree:
            continue
        url = entree.get("webpage_url") or entree.get("url") or ""
        # Sur YouTube, la liste ne donne parfois que l’identifiant de la vidéo
        if not url.startswith("http") and "youtube" in str(entree.get("ie_key", "")).lower():
            url = "https://www.youtube.com/watch?v=" + url
        if url.startswith(("http://", "https://")):
            # Miniature : la dernière (la plus grande) proposée par YouTube
            miniatures = entree.get("thumbnails") or []
            miniature = entree.get("thumbnail") or (miniatures[-1].get("url") if miniatures else "")
            videos.append({
                "titre": (entree.get("title") or url)[:200],
                "url": url,
                "duree": int(entree.get("duration") or 0),
                "miniature": miniature if str(miniature).startswith("https://") else "",
            })
    if not videos:
        return jsonify(ok=False, message="Aucune vidéo trouvée à ce lien."), 404
    message = f"{len(videos)} vidéo(s) trouvée(s)."
    total = info.get("playlist_count") or 0
    if total > 200 or len(videos) >= 200:
        message += " Limite atteinte : seules les 200 premières vidéos sont affichées."
    return jsonify(ok=True, titre=info.get("title", ""), videos=videos, message=message)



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
