# V331 — sélection de langue par drapeaux

Les deux choix textuels sont remplacés par un drapeau français à gauche
et un drapeau britannique à droite. Le cadre doré indique le choix actif ;
le cadre inactif reste discret. Les directions changent le choix, A ou Start
confirme. Français par défaut ; Reset permet de choisir à nouveau.

Les motifs 4bpp et les cadres sont générés par le code 68000, sans image externe,
allocation supplémentaire ni modification SRAM. La ROM reste à 2 097 152 octets.

Contrôles : inspection du rendu avec chaque drapeau sélectionné ; dix cas
réels de sélection et quatre cas de textes officiels, en PAL/NTSC ; vérification
des 59 pointeurs de langue et de la conservation SRAM. La confirmation
YES/NO corrigée en V330 passe aussi dans les deux langues et régions avec
le service réel appelé depuis une ROM de test distincte.

Les tests de sélection couvrent les directions maintenues, le retour au
français et Start maintenu avant le menu. Les décalages de route restent
489 en NTSC et 491 en PAL avec confirmation aux frames 500–505.
Aucune nouvelle campagne complète ni validation console n'est revendiquée.
La campagne anglaise complète reste à valider.

Compilation : `BUILD_BILINGUAL.ps1`. Tests : `validate_bilingual_ui.py` et
`validate_bilingual_service_confirmation.py`, selon BUILD_AND_DEBUG.md.
Aucune vidéo ni capture n'est ajoutée au dépôt.
