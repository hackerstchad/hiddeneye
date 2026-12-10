# CyberEye 👁️

**Un œil cybernétique vivant en fond d'écran, qui suit la souris.**

CyberEye affiche un œil sombre, réaliste et entièrement dessiné par le code
(aucune image, aucune vidéo) : il cligne comme un humain, dilate sa pupille,
fait des micro-saccades et suit le curseur du regard. Le rendu est **rouge
sombre sur fond noir**, sans texte ni décor : seul l'œil occupe le centre de
l'écran.

![Aperçu](preview.png)

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Démarrage](#démarrage)
- [Modes d'affichage](#modes-daffichage)
- [Raccourcis clavier](#raccourcis-clavier)
- [Options de la ligne de commande](#options-de-la-ligne-de-commande)
- [Comment ça marche](#comment-ça-marche)
- [Performances](#performances)
- [Dépannage](#dépannage)
- [Désinstallation](#désinstallation)
- [Structure du projet](#structure-du-projet)
- [Licence et crédits](#licence-et-crédits)

---

## Fonctionnalités

- **Œil procédural** : sclère, iris fibré, pupille, reflets cornéens, ombres
  de paupières et halo — tout est généré au démarrage par NumPy.
- **Regard qui suit la souris** : l'iris suit le curseur en temps réel, même
  quand la fenêtre n'a pas le focus (position du curseur lue au niveau système).
- **Clignements humains** : fermeture rapide (75–105 ms), maintien court,
  ouverture plus lente (145–230 ms), doubles clignements occasionnels,
  micro-saccades permanentes et pupille qui réagit à la vitesse du geste.
- **Rendu épuré** : fond noir pur, aucun texte, aucun HUD — uniquement l'œil
  rouge sombre, centré à l'écran.
- **Mode fond d'écran** : s'intègre à la couche du bureau, sans voler le focus,
  et se rabat automatiquement sur un calque au-dessus du bureau ou en plein
  écran si le système ne le permet pas (voir [Dépannage](#dépannage)).
- **Optimisé** : rendu mis en cache par niveaux, ~3,4 ms par image à 1600×900.

---

## Prérequis

- **Windows 10 ou 11** (le mode fond d'écran est spécifique à Windows ; les
  autres modes fonctionnent aussi ailleurs).
- **Python 3.10 ou plus récent** (testé avec Python 3.15).
- Une carte graphique quelconque : le rendu est logiciel (SDL2).
- Pas besoin d'Internet après l'installation.

---

## Installation

### Méthode rapide (Windows)

1. Installez Python depuis <https://www.python.org/downloads/windows/>
   en cochant **« Add python.exe to PATH »**.
2. Double-cliquez sur **`INSTALL.bat`** : il installe les dépendances.
3. Double-cliquez sur **`START.bat`** : l'œil apparaît sur le bureau.

### Méthode manuelle

```bat
cd Cybereye
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> **Pourquoi `pygame-ce` ?** Le paquet `pygame` classique n'a pas toujours de
> wheel pour les versions récentes de Python et tente alors une compilation qui
> échoue. `pygame-ce` fournit les mêmes modules (`import pygame`) avec des
> wheels à jour. N'installez pas les deux en même temps.

---

## Démarrage

| Commande | Effet |
| --- | --- |
| `START.bat` | Lance CyberEye en mode fond d'écran, sans fenêtre de console. |
| `START_SILENT.vbs` | Identique, totalement silencieux (idéal au démarrage de session). |
| `python CyberEye.py` | Lance en mode automatique (fond d'écran). |
| `python CyberEye.py --mode window --size 1200x800` | Fenêtre de test. |

Pour **quitter** : `Ctrl + Alt + Q` (raccourci global, fonctionne même sans
focus). En mode fenêtre ou plein écran, `ÉCHAP` fonctionne aussi.

### Lancer au démarrage de Windows

1. Appuyez sur `Win + R`, tapez `shell:startup`, validez.
2. Placez-y un raccourci vers `START_SILENT.vbs` (clic droit → *Créer un
   raccourci*, puis déplacez-le dans le dossier ouvert).

---

## Modes d'affichage

CyberEye vérifie au démarrage que son rendu est **réellement visible** (il
affiche un marqueur coloré, capture l'écran et le cherche). Il choisit alors
le meilleur mode disponible :

1. **`wallpaper`** — la fenêtre est reparentée dans la couche `WorkerW` du
   bureau (la technique des moteurs de wallpaper animés) : le rendu s'affiche
   derrière les icônes, comme un vrai papier peint.
2. **`desktop`** — si Windows ne compose pas cette couche (cela arrive sur
   certaines configurations Windows 11 / pilotes), la fenêtre est insérée
   **juste au-dessus du bureau** : plein écran, sous toutes les fenêtres
   normales, sans voler le focus et laissant passer les clics. C'est le
   comportement de secours par défaut.
3. **`fullscreen`** — dernier recours : plein écran au premier plan (à
   utiliser si vous voulez l'œil en veille permanente).

Modes explicites : `--mode wallpaper`, `--mode desktop`, `--mode fullscreen`,
`--mode window`. Le mode `auto` (défaut) enchaîne les tentatives.

> **À savoir**
> - L'œil est dessiné sur l'**écran principal** ; les autres écrans restent
>   intacts.
> - En mode `wallpaper` / `desktop`, la barre des tâches reste accessible et
>   les fenêtres normales passent par-dessus l'œil.
> - En mode `desktop`, les icônes du bureau sont recouvertes par le rendu
>   (les clics traversent : vous pouvez toujours lancer des programmes depuis
>   le menu Démarrer ou l'Explorateur).
> - L'animation continue même si l'œil n'a pas le focus : il suit la souris
>   partout.

---

## Raccourcis clavier

| Raccourci | Action |
| --- | --- |
| `Ctrl + Alt + Q` | Quitte CyberEye (global, tous les modes). |
| `ÉCHAP` | Quitte (modes `window` et `fullscreen` uniquement). |

---

## Options de la ligne de commande

```text
python CyberEye.py [options]

  --mode {auto,wallpaper,desktop,fullscreen,window}
                          auto (défaut), wallpaper, desktop, fullscreen, window
  --size LxH              taille de la fenêtre en mode window (ex: 1600x900)
  --fps N                 images par seconde (60 par défaut, minimum 15)
  --seed N                graine du rendu procédural (change l'iris)
  --snapshot FICHIER.png  rend une image fixe puis quitte (aperçu / test)
  --version               affiche la version
```

Exemples :

```bat
python CyberEye.py --mode window --size 1280x720 --fps 60
python CyberEye.py --snapshot mon_apercu.png --size 1920x1080
python CyberEye.py --seed 42 --mode wallpaper
```

---

## Comment ça marche

- **Forme de l'œil** : masque superellipse (`N_EYE = 1.62`), sclère dégradée,
  iris fibré généré par bruit, pupille et collerette, reflets cornéens.
- **Paupières** : deux arcs paramétriques (168 points) fondus dans le décor ;
  l'état est calculé par une seule fonction (`_lid_state`) pour garantir que
  la paupière haute et la paupière basse se rejoignent exactement quand l'œil
  est fermé. L'ombre de paupière est précalculée par paliers et mise en cache.
- **Regard** : cible normalisée vers le curseur, lissage exponentiel, plus des
  micro-saccades aléatoires pour l'effet « vivant ».
- **Clignements** : machine à états (fermeture / maintien / ouverture) avec
  durées tirées aléatoirement ; ~16 % de doubles clignements.
- **Décor** : aucun — fond noir pur, pas de texte ni d'interface ; seul le halo
  rouge de l'iris éclaire légèrement le noir.
- **Optimisations** : surfaces converties au format de l'écran après création
  (blits 4 à 10× plus rapides), ombres et textures mises en cache, rendu de
  l'œil sur une surface dédiée.

---

## Performances

Mesures sur une machine de test (rendu logiciel, 1920×1080) :

| Élément | Temps |
| --- | --- |
| Image complète (`_draw`) | ~3,4 ms à 1600×900, ~4,5 ms à 1920×1080 |
| Œil seul | ~1,6 ms |
| Halo de l'iris | ~0,4 ms |
| Cadence réelle en mode bureau | ~60 fps stables |

Si votre machine peine, réduisez `--fps 30` ou utilisez `--mode window --size
1280x720`.

---

## Dépannage

### L'œil n'apparaît pas

1. Vérifiez la console (si lancé avec `python`) : CyberEye indique le mode
   retenu et prévient quand il se rabat sur un autre mode.
2. Sur Windows 11, la couche `WorkerW` n'est pas toujours composée. CyberEye
   le détecte et passe automatiquement en mode `desktop` puis `fullscreen`.
   Vous pouvez forcer : `python CyberEye.py --mode desktop`.
3. Vérifiez que le papier peint n'est pas géré par un logiciel tiers
   (Wallpaper Engine, etc.) qui écrase le bureau : fermez-le.
4. Si l'œil reste invisible, essayez `python CyberEye.py --mode fullscreen`.

### Rien ne se passe au double-clic sur `START.bat`

Python n'est probablement pas dans le `PATH`. Réinstallez-le en cochant
« Add python.exe to PATH », ou modifiez `START.bat` pour utiliser le chemin
complet de `pythonw.exe`.

### `pip install pygame` échoue à la compilation

Normal sur les Python récents : utilisez `pygame-ce` (déjà dans
`requirements.txt`) et **désinstallez `pygame`** s'il est présent :

```bat
python -m pip uninstall -y pygame
python -m pip install -r requirements.txt
```

### Les icônes du bureau sont cachées

C'est le comportement du mode `desktop` (l'œil est au-dessus du bureau mais
sous les fenêtres). Pour retrouver les icônes, quittez avec `Ctrl + Alt + Q`
ou lancez `--mode wallpaper`.

### L'œil ne suit pas la souris

Le suivi utilise la position **globale** du curseur : il fonctionne sans
focus. Si la souris ne bouge pas du tout, vérifiez qu'aucun logiciel
d'accessibilité ne bloque la lecture du curseur.

### Comment arrêter CyberEye sans clavier ?

Terminez le processus `pythonw.exe` / `python.exe` dans le Gestionnaire des
tâches, ou relancez `START.bat` après avoir quitté avec `Ctrl + Alt + Q`.

---

## Désinstallation

1. `Ctrl + Alt + Q` pour arrêter CyberEye.
2. Supprimez le dossier `Cybereye`.
3. (Facultatif) Supprimez le raccourci placé dans `shell:startup`.
4. (Facultatif) `python -m pip uninstall pygame-ce numpy`.

Aucune modification du système n'est effectuée : pas de clé de registre, pas
de service, pas de fichier en dehors du dossier.

---

## Structure du projet

```text
Cybereye/
├─ CyberEye.py         # script principal (rendu, modes, CLI)
├─ requirements.txt    # pygame-ce + numpy
├─ README.md           # ce fichier
├─ INSTALL.bat         # installation des dépendances
├─ START.bat           # lancement en mode fond d'écran
├─ START_SILENT.vbs    # lancement silencieux (sans console)
├─ preview.png         # aperçu 1600×900
└─ preview_1080.png    # aperçu 1920×1080
```

---

## Licence et crédits

Projet personnel distribué tel quel, à usage libre. Le rendu est original et
ne dépend d'aucune ressource externe (aucune police, aucune image).
