# V332 — français / anglais / espagnol

La livraison courante ajoute une traduction espagnole faite à partir des textes
anglais officiels. Le sélecteur propose trois drapeaux. `BUILD_BILINGUAL.ps1`
garde son nom historique et produit `dist/gaw-megadrive-v0332.bin`, de 2 Mo.
SHA-256 : `1969714be9341688c0dd446b8e973f6415f4bb8a1e7ffa3195326ef21ddb701b`.

La commande de compilation est inchangée :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File BUILD_BILINGUAL.ps1 -Sgdk C:/dev/sgdk -Python C:/chemin/python.exe
```

La chaîne régénère les ressources espagnoles à partir de
`megadrive/languages/es/translations.json` et `cinematics.json`, puis recompile
le moteur, les ressources des trois langues et leurs correctifs. Les accents
sont encodés dans des emplacements de glyphes réservés à l'espagnol ; les polices
française et anglaise sont conservées. La table ROM contient trois pointeurs
par entrée, mais une seule table de pointeurs sélectionnés est allouée en RAM.
Langue : octet CPU `0xFFE4C8` : 0 FR, 1 EN, 2 ES. Format SRAM inchangé.

Pour modifier la traduction, éditer les JSON UTF-8 puis lancer :

```powershell
python tools/generate_spanish_assets.py
python tools/build_bilingual_candidate.py --out validation/essai-espagnol --sdk-bin C:/dev/sgdk/bin
```

Cette commande produit une ROM privée ; la commande de livraison vérifie
l'empreinte figée V332 et refuse une modification non versionnée.
Les scripts de régression et les limites des preuves figurent dans le
[rapport V332](reports/spanish-v0332-2026-11-15/README.md).
Le lecteur portable sélectionne le français pour ses routes enregistrées.
Les anciennes procédures ci-dessous concernent les versions historiques.

---

# V331 — sélection par drapeaux

`BUILD_BILINGUAL.ps1` produit `dist/gaw-megadrive-v0331.bin`, toujours 2 Mo.
SHA-256 : `070fa1a7841b45ac20110ccad49a72c6615abe01b17d813c6364ba5ec63ffb70`.
Les drapeaux et les cadres sont dessinés par le 68000 dans
`megadrive/overlays/language_menu.c`, sans ressource externe ni allocation
supplémentaire. Les procédures de compilation et de débogage ci-dessous
restent applicables ; la livraison courante est V331.

---

# V330 — correction de YES/NO

`BUILD_BILINGUAL.ps1` produit désormais `dist/gaw-megadrive-v0330.bin`.
SHA-256 : `bb338e9d9cd4d775e2222530734720df2faa6c50848986e0ee3045d960196284`.
La procédure V329 ci-dessous reste applicable ; la livraison actuelle est V330.
Le correctif porte sur le premier caractère préchargé de la confirmation commune.
Pour le reproduire et tester le texte, la sélection et l'acceptation :

```powershell
python tools/validate_bilingual_service_confirmation.py --rom gaw-megadrive.bin --out validation/test-confirmation-v330 --sdk-bin C:/dev/sgdk/bin
```

Ce test utilise une ROM de test distincte qui appelle le vrai service de sauvegarde.
Il ne remplace pas un parcours naturel jusqu'au PNJ. Voir le
[rapport V330](reports/confirmation-v0330-2026-11-15/README.md).

---

# V329 — français / anglais, compilation et débogage

La V329 ajoute les textes anglais officiels à la V328. Taille : 2 097 152 octets.
SHA-256 : `5a9383622b810d2b25de371fee5ddeb3d56424c6c7e0123d0397fb742307e899`.
Après le splash : directions pour choisir la langue, A ou Start pour confirmer.
Le choix dure jusqu'au Reset et ne modifie pas le format SRAM.

## Recompiler la V329

Avec le même SGDK au commit indiqué ci-dessous, Windows x64 et Python :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File BUILD_BILINGUAL.ps1 -Sgdk C:/dev/sgdk -Python C:/chemin/python.exe
```

Java est facultatif pour cette commande : l'alignement historique de la ROM
est reproduit en Python et contrôlé par les SHA-256 de chaque version intermédiaire.
La chaîne recompile le moteur et tous les overlays depuis les sources, puis
les ressources anglaises déjà extraites dans `megadrive/languages/en` et le
sélecteur dans `megadrive/overlays/language_menu.c`. Aucun binaire de jeu
précompilé n'est utilisé par cette chaîne complète.
Sorties : `dist/gaw-megadrive-v0329.bin`, rapport, symboles et ELF du moteur,
du sélecteur et du Konami. Le script refuse une empreinte différente de la V329.
Les deux ROMs SMS sources sont dans `input` ; leurs empreintes figurent dans
le manifeste anglais. Les adaptations de l'interface native sont documentées
séparément des textes officiels.

Pour reconstruire rapidement seulement la couche bilingue sur la V328 archivée :

```powershell
python tools/build_bilingual_candidate.py --out validation/mon-build-bilingue --sdk-bin C:/dev/sgdk/bin
```

Pour rejouer les campagnes françaises de la V329, le lecteur portable choisit
le français et confirme le sélecteur automatiquement :

```powershell
python -m pip install -r testkit/requirements.txt
python testkit/replay_libretro.py --rom gaw-megadrive.bin --route md_ntsc --out validation/v329-run-ntsc
python testkit/replay_libretro.py --rom gaw-megadrive.bin --route md_pal --out validation/v329-run-pal
```

Les routes sont françaises. Elles ne constituent pas une route complète anglaise.
Pour les contrôles ciblés anglais et les commandes de validation, voir le
[rapport V329](reports/bilingual-v0329-2026-11-15/README.md).
Les adresses du moteur sont conservées ; les symboles de la couche bilingue
s'ajoutent dans `dist/language.out`. Langue : octet CPU `0xFFE4C8` (0 FR, 1 EN).
Ne pas appliquer aveuglément les anciennes entrées BizHawk : il faut franchir
le sélecteur et tenir compte du décalage de démarrage supplémentaire.

---

# V328 — compilation et débogage après clôture

Le projet est clôturé à la demande de l'utilisateur le 13 novembre 2026.
La livraison conservée est la V328, 2 097 152 octets, SHA-256 :
`368c003f92e0860336c919005ec19f0ae620d6876b4bca8f436f83e682b59dcc`.
Le démarrage, les noms de sauvegarde et les bordures ont été acceptés sur
Mega Drive 1 / flashkit 2 Mo + SRAM 32 Ko. Les limites de fidélité historiques
restent documentées ; la clôture ne les transforme pas en certification à 100 %.

## Recompiler depuis les sources

Environnement vérifié : Windows x64, PowerShell, Python 3.15, Java JDK 25.0.1
et SGDK au commit `ee6870a6010b1e341ca36078f581a68a26c9a543`
(GCC 68000 13.2.0). La compilation finale n'utilise aucun paquet Python tiers.
La ROM SMS et les ressources converties sont déjà versionnées.
Le dépôt SGDK contient ses outils Windows ; installer Java séparément.

```powershell
git clone https://github.com/spamkenny02/goldenaxe.git
git clone https://github.com/Stephane-D/SGDK.git C:/dev/sgdk
git -C C:/dev/sgdk checkout ee6870a6010b1e341ca36078f581a68a26c9a543
cd goldenaxe
powershell -NoProfile -ExecutionPolicy Bypass -File BUILD_FINAL.ps1 -Sgdk C:/dev/sgdk -Java C:/chemin/jdk-25.0.1/bin/java.exe
```

Adapter le chemin Java. `-Python C:/chemin/python.exe` est également accepté.
La sortie est `dist/gaw-megadrive-v0328.bin`, avec un rapport et les symboles.
Le script refuse toute différence avec l'empreinte V328 et ne remplace pas
les ROMs publiées ni leur numérotation.

La chaîne compile le moteur V319, puis les corrections générique/titre/dialogue,
Konami, et enfin le splash et la validation des noms SRAM. Les adresses des
corrections sont fixes : `megadrive/rebuild-base/save.inc` préserve le module
de base à compiler ; la logique actualisée de `megadrive/src/save.inc` est
appliquée à cette base via `megadrive/overlays/save_name_guard.*`.
Les assembleurs et scripts vérifient les octets et empreintes intermédiaires.
Une compilation générale par l'ancien `build.ps1` ne produit pas la V328 :
utiliser **BUILD_FINAL.ps1** pour reconstruire la livraison acceptée.

Les sources du moteur sont dans `megadrive/src`, les correctifs dans
`megadrive/overlays`, et les ressources de présentation dans
`megadrive/presentation`. Les graphismes/sons convertis sont conservés pour
ne pas imposer une reconversion dépendant d'outils multimédias.

## Rejouer les runs PAL/NTSC ou SMS

Installer Pillow avec le même Python x64 que celui utilisé pour les scripts :

```powershell
python -m pip install -r testkit/requirements.txt
python testkit/replay_libretro.py --rom gaw-megadrive.bin --route md_ntsc --out validation/mon-run-ntsc
python testkit/replay_libretro.py --rom gaw-megadrive.bin --route md_pal --out validation/mon-run-pal
python testkit/replay_libretro.py --rom input/original.sms --route sms_full_ntsc --out validation/mon-run-sms
```

Chaque sortie doit être un nouveau dossier. Ajouter `--frames 8000` pour
un parcours court : ce nombre concerne la route, hors splash. Les décalages
de démarrage de la V328 sont appliqués automatiquement : NTSC 277, PAL 231.
Le lecteur vérifie l'empreinte de la ROM et des CSV, produit une image finale,
la RAM, les entrées rejouées et `result.json`. Les runs complets MD atteignent
la fin avec neuf cristaux. Les protections d'approche enregistrées sont
annoncées et auditées ; elles sont retirées avant les boss. Le paramètre
`--without-assistance` les supprime, mais la route fixe peut alors échouer.

Le cœur Windows x64 est fourni dans `testkit/runtime`, avec sa licence,
son empreinte et sa provenance. `--core chemin.dll` permet d'en choisir un
autre, dont le comportement devra être revalidé. Les routes SMS étendues,
scripts BizHawk de surveillance/enregistrement/rejeu et leurs limites sont
décrits dans [testkit/README_FR.md](testkit/README_FR.md). L'adaptation BizHawk
accepte la V328 et ses décalages ; elle n'est pas certifiée par un parcours
complet dans BizHawk.

## Débogage ciblé

`megadrive/debug/symbol.txt` contient les symboles natifs utilisés par la V328.
Les adresses RAM et symboles du moteur restent ceux de la base ; les ELF des
correctifs sont régénérés dans `validation/final-build-*/konami` et `final`.
`dist/base-rom.out` est l'ELF de la base, pas une image liée contenant les
correctifs : associer ses symboles à la ROM finale avec cette distinction.

Pour les contrôles visuels de démarrage, installer aussi NumPy :

```powershell
python -m pip install numpy
python tools/validate_presentation_boot.py --rom gaw-megadrive.bin --out validation/controle-boot
python tools/validate_clean_presentation_planes.py --rom gaw-megadrive.bin --out validation/controle-bordures --offset-ntsc 277 --offset-pal 231
python tools/validate_konami_continue.py --rom gaw-megadrive.bin --label mon-continue --offset-ntsc 277 --offset-pal 231
```

La sauvegarde de test valide et son état attendu sont conservés dans
`testkit/fixtures/continue`. Les captures/SRAM produites par les tests sont
des fichiers de travail ; elles ne remplacent pas une sauvegarde utilisateur.

Les anciennes vidéos, captures volumineuses et caches locaux ne sont pas
nécessaires à ces commandes et sont supprimés lors de la clôture. Certaines
expériences historiques référencent ces anciennes captures : utiliser les
commandes de ce document pour les contrôles autonomes de la V328.
