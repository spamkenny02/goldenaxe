# V329 — français / anglais officiel

Choix de langue après le splash et la voix : directions, puis A ou Start.
Français par défaut. Reset réaffiche le choix. La langue n'est pas enregistrée
en SRAM ; les sauvegardes existantes restent lisibles dans les deux langues.
ROM : 2 097 152 octets, checksum `9605`.
SHA-256 : `5a9383622b810d2b25de371fee5ddeb3d56424c6c7e0123d0397fb742307e899`.

## Sources et changements

Anglais extrait de `input/english.sms`, SHA-256
`164223b3c2e0e081f7908a6a6828b23f0e75934f215e98b1094958bb96ec51a4`.
Les dialogues, menus, récompenses, inventaire, introduction, sauvegardes et
générique utilisent les ressources anglaises originales. Les libellés ajoutés
par le portage (sélecteur, Konami, GAME NO., unité H pour Horns) sont adaptés
séparément. Le manifeste `megadrive/languages/en/manifest.json` répertorie les
fichiers et leurs empreintes.

La V328 reste la base matérielle acceptée. La V329 conserve les adresses du
moteur et sélectionne les références de ressources par une petite table RAM,
allouée après le dernier chargement de police de démarrage. Le sélecteur est
effacé par la même réinitialisation vidéo SGDK utilisée dans la V328.
Le format SRAM reste inchangé. Les correctifs et leurs octets attendus sont
dans `megadrive/languages/hooks.json` ; les sources 68000 du sélecteur et du
menu Konami sont dans `megadrive/overlays`.

La confirmation anglaise YES/NO nécessite cinq glyphes, contre quatre pour
OUI/NON. Le cinquième est chargé explicitement. Deux bornes de copie qui
coïncidaient avec l'adresse du texte suivant dans le lien français sont
redirigées vers la fin du bloc de police, sans copier le texte suivant.

## Contrôles retenus

| Contrôle | Résultat et portée |
| --- | --- |
| Compilation depuis les sources | Même SHA-256 ; aucun binaire de jeu précompilé utilisé ; 2 Mo |
| Sélecteur et textes des menus | 10 scénarios de sélection + 4 contrôles de textes officiels, PAL/NTSC ; 59 pointeurs sélectionnés vérifiés ; SRAM conservée |
| Continuer | 8 cas FR/EN, PAL/NTSC, avec/sans options Konami ; statistiques et déplacement vérifiés |
| Konami | 24 cas FR/EN, PAL/NTSC ; options séparées, mauvaise séquence et direction maintenue |
| Sauvegardes invalides et bordures | FR/EN, PAL/NTSC ; SRAM 00/FF/FE/mixte ; bordures haut/bas noires |
| Confirmation YES/NO | 4 cas FR/EN PAL/NTSC ; routine réelle appelée depuis une ROM de test distincte ; mots et cinquième glyphe relus |
| Campagnes françaises | Fin atteinte avec 9 cristaux en PAL et NTSC, sans mort ni commande audio inconnue |
| Préfixe anglais NTSC | 125 489 frames, 4 cristaux, aucune mort ni commande audio inconnue |
| Lecteur portable | 8 000 frames de route française avec sélection automatique FR |

Les campagnes emploient la protection d'approche déjà enregistrée. Aucun
chevauchement avec un boss vivant n'a été détecté. Cela ne signifie pas que
chaque PNJ et chaque branche ont été revus pour la V329.

**La campagne anglaise complète n'est pas certifiée** : les durées de dialogues
différentes désynchronisent les anciens contrôles français. Les contrôles
ciblés et les quatre cristaux anglais ne prouvent pas sa fin. La V329 attend
également un essai sur la console et le flashkit ; l'acceptation matérielle
de la V328 ne constitue pas celle de la V329. Les JSON joints précisent chaque
portée. Aucune vidéo ni capture n'est ajoutée au dépôt pour cette livraison.

## Reproduire

Compilation complète : voir `BUILD_BILINGUAL.ps1` et `BUILD_AND_DEBUG.md` à la
racine. Avec la ROM dans `validation/mon-build/candidate.bin` et son ELF
`language.out` dans le même dossier :

```powershell
python tools/validate_bilingual_ui.py --rom validation/mon-build/candidate.bin --build validation/mon-build --out validation/mon-ui --sdk-bin C:/dev/sgdk/bin
python tools/validate_bilingual_confirmation.py --rom validation/mon-build/candidate.bin --out validation/ma-confirmation --sdk-bin C:/dev/sgdk/bin
python tools/validate_bilingual_english_prefix.py --rom validation/mon-build/candidate.bin --out validation/mon-prefixe-en
python tools/validate_konami_continue.py --rom validation/mon-build/candidate.bin --label mon-test-en --offset-ntsc 489 --offset-pal 491 --language en
python tools/validate_clean_presentation_planes.py --rom validation/mon-build/candidate.bin --out validation/mes-bordures-en --offset-ntsc 489 --offset-pal 491 --language en
```

Pillow est nécessaire au lecteur, NumPy au contrôle des bordures. Utiliser des
dossiers de sortie nouveaux. Les décalages 489/491 supposent une confirmation
du sélecteur aux frames 500–505 ; ils ne s'appliquent pas à un choix manuel
effectué à un autre moment. Le lecteur portable applique ce protocole en FR.
