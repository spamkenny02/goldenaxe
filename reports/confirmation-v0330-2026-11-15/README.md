# V330 — correction de YES/NO

La V329 affichait OES au lieu de YES chez le sauvegardeur. Le compilateur
avait préchargé le premier O de la chaîne française dans D1, indépendamment
du pointeur de texte traduit. La V330 remplace aussi ce caractère par Y lorsque
la langue anglaise est sélectionnée. La branche française conserve OUI/NON.
La routine est partagée par les sauvegardes, les soins et les enseignements.

ROM toujours de 2 Mo ; aucun changement de format SRAM. La différence avec
V329 concerne 51 octets : checksum, saut vers le correctif et trampoline.
Les octets attendus sont vérifiés dans le constructeur et le générateur.

## Vérifications

- Défaut reproduit sur V329 : première tuile BE (O), attendue C8 (Y).
- V330 : mots YES/NO et OUI/NON relus dans la tilemap, sélection Non puis Oui,
  et acceptation de Oui vérifiées en PAL/NTSC dans le vrai service de sauvegarde.
- Ce service est appelé par une ROM de test distincte via le bouton inventaire ;
  ses polices et ses textes sont chargés par le jeu, sans injection graphique.
  Ce test ne prouve pas un trajet naturel vers chaque prestataire.
- Confirmation des mini-jeux, sélecteur, textes de menus et 8 cas Continuer
  FR/EN PAL/NTSC réussis ; SRAM source préservée par les tests du sélecteur.
- Recompilation complète depuis les sources : même SHA-256 que la ROM publiée.

Les campagnes complètes V329 n'ont pas été rejouées pour ces 51 octets.
La campagne anglaise complète et l'essai matériel restent ouverts.
Aucune vidéo ni capture n'est ajoutée au dépôt.

Compilation : `BUILD_BILINGUAL.ps1`. Test de régression :

```powershell
python tools/validate_bilingual_service_confirmation.py --rom gaw-megadrive.bin --out validation/confirmation-v330 --sdk-bin C:/dev/sgdk/bin
```

Le même test échoue sur V329 au premier caractère de YES. Les rapports JSON
joints portent l'empreinte exacte de la V330.
