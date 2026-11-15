# V332 — espagnol traduit à partir de l'anglais

Le sélecteur propose désormais trois drapeaux : français, britannique et
espagnol. Les directions choisissent, A ou Start confirme. Le français reste
le choix initial ; Reset réaffiche le sélecteur. Taille : 2 097 152 octets.
SHA-256 : `1969714be9341688c0dd446b8e973f6415f4bb8a1e7ffa3195326ef21ddb701b`.
Checksum Mega Drive : `A632`. Format SRAM conservé.

## Traduction

La traduction espagnole est écrite pour ce portage, à partir des textes anglais
officiels déjà extraits. Ce n'est pas une traduction officielle Sega. Les noms
propres et les noms des auteurs du jeu sont conservés.

- `megadrive/languages/es/translations.json` : 189 entrées anglais/espagnol,
  dont dialogues, services, indices, magies, récompenses, libellés et menus.
- `cinematics.json` : introduction et récit de fin. Les 63 lignes de l'intro
  conservent les positions des changements de scène et de leur animation.
- `spanish_data.c` : ressources générées, tables d'offsets recalculées, polices,
  HUD VIDA/MAGIA, équipement, confirmation SI/NO et écran de fin de partie.
- `manifest.json` : symboles, correspondances d'offsets et encodage des accents.

Les dialogues proportionnels prennent en charge á, é, í, ó, ú, ñ, ü et leurs
majuscules, ainsi que ¡ et ¿. Les petites interfaces en majuscules utilisent
leur police rétro sans accents. Certains libellés sont raccourcis pour tenir
dans les cadres fixes : NUEVO / CARGAR, NOMB, CABALL. pour caballero.
Les unités monétaires sont les cuernos, abrégés C dans les prix.

La compilation complète régénère les ressources à partir des JSON avant de
construire la ROM. Les dialogues conservent leurs substitutions de nom et de
nombre, ainsi que les pauses explicites. Les polices françaises et anglaises
sont conservées. La table de sélection en ROM contient trois pointeurs par
ressource ; seule la langue choisie est copiée dans la table RAM.

L'audit a aussi corrigé des adresses calculées par le compilateur : base des
libellés d'inventaire, second accès à la table des PNJ, base d'icônes du marchand,
et borne de copie de la police de fin de partie. Une base de table de magie qui
coïncidait avec une adresse intérieure du texte de fin de partie reste indépendante
de la langue. Ces correctifs évitent de traiter une simple égalité d'adresse
comme une référence de texte.

## Contrôles retenus sur cette ROM

| Contrôle | Résultat et portée |
| --- | --- |
| Recompilation complète | Même empreinte ; 2 Mo ; aucun binaire de jeu précompilé utilisé |
| Sélecteur et premiers menus | 14 scénarios de sélection + 6 contrôles de textes, trois langues en PAL/NTSC ; SRAM conservée |
| 189 entrées espagnoles | Toutes les chaînes passent dans le moteur natif de dialogue et en ressortent sans blocage ni commande audio inconnue ; ROM de test distincte |
| Présentation | Trois scènes d'intro avec texte espagnol, récit initial, jeu et libellés d'inventaire initial en PAL/NTSC, par entrées manette sans injection d'état |
| Confirmations | SI/NO, YES/NO et OUI/NON : six cas de services et six cas de mini-jeux PAL/NTSC, via ROMs de test distinctes |
| Continuer en espagnol | Quatre cas PAL/NTSC, avec et sans options Konami ; chargement normal d'une vraie SRAM de test et déplacement |
| Konami en espagnol | Douze cas PAL/NTSC, options séparées, séquence incorrecte et direction maintenue |
| SRAM invalide et bordures | Cas 00/FF/FE/mixte en espagnol PAL/NTSC ; refus de chargement invalide et marges noires |
| Fin de partie et générique | Mots espagnols de la fenêtre native en PAL/NTSC ; toutes les lignes du lecteur natif de générique jusqu'au terminateur, via ROMs de test distinctes |
| Campagnes françaises | Fin atteinte en PAL et NTSC, neuf cristaux, aucune mort ni commande audio inconnue |
| Parcours anglais et espagnol | 125 489 frames chacun en NTSC, quatre cristaux, aucune mort ni commande audio inconnue |
| Lecteur portable | Préfixe français de 8 000 frames avec sélection automatique |

Les campagnes et leurs préfixes utilisent la protection d'approche enregistrée,
retirée avant les boss vivants ; aucun chevauchement n'a été détecté.
Les essais de présentation et les essais directs de textes sont distingués dans
les rapports. Le rendu direct d'une chaîne ne prouve pas l'accès naturel au PNJ
qui la prononce. Les récompenses en caractères fixes passent aussi dans le test
de dialogue proportionnel ; cela ne remplace pas leur acquisition ni une
vérification de toutes leurs mises en page à l'écran.

**Les campagnes anglaise et espagnole complètes restent à valider.** Le lecteur
de générique a été testé jusqu'au bout, mais ce contrôle ne constitue pas une
vidéo du défilement final espagnol en situation. La V332 attend son essai sur
la console et le flashkit. Aucune vidéo ni capture n'est ajoutée au dépôt.

## Reproduire et modifier

Voir `BUILD_AND_DEBUG.md` à la racine pour le SGDK figé et la compilation.
Pour éditer les textes, modifier les JSON UTF-8, puis générer une ROM privée :

```powershell
python tools/generate_spanish_assets.py
python tools/build_bilingual_candidate.py --out validation/mon-build-es --sdk-bin C:/dev/sgdk/bin
```

Le constructeur de livraison vérifie l'empreinte V332 ; utiliser le constructeur
privé pour développer une nouvelle traduction. Avec sa ROM et son ELF :

```powershell
python tools/validate_bilingual_ui.py --rom validation/mon-build-es/candidate.bin --build validation/mon-build-es --out validation/test-ui-es --sdk-bin C:/dev/sgdk/bin
python tools/validate_spanish_text_render.py --rom validation/mon-build-es/candidate.bin --build validation/mon-build-es --out validation/test-textes-es --sdk-bin C:/dev/sgdk/bin
python tools/validate_spanish_presentation.py --rom validation/mon-build-es/candidate.bin --out validation/test-presentation-es
python tools/validate_spanish_modal_assets.py --rom validation/mon-build-es/candidate.bin --out validation/test-fin-es --sdk-bin C:/dev/sgdk/bin
python tools/validate_bilingual_english_prefix.py --rom validation/mon-build-es/candidate.bin --out validation/test-parcours-es --language es
```

Les tests utilisent Pillow ; le contrôle de bordures utilise aussi NumPy.
Les scripts de confirmation, Continuer et Konami acceptent l'espagnol. Les
routes complètes du lecteur portable restent françaises. Les décalages 489/491
supposent la confirmation du sélecteur aux frames 500–505 ; l'espagnol est
sélectionné par deux pressions Bas aux frames 400 et 450.
