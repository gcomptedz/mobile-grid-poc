
- **Coordinateur** : GUI Tkinter + serveur HTTP. Charge une archive, calcule l'espace de recherche, distribue des lots aux workers, vérifie les mots de passe trouvés via `7z` / `unrar`.
- **Worker** : APK Android (Kotlin). Se connecte au coordinateur, récupère des lots, teste les candidats, remonte les résultats. Supporte les mises à jour automatiques via GitHub Releases.

## Formats supportés

| Format | Détection | Brute-force worker | CRC serveur |
|---|---|---|---|
| ZIP | `PK\x03\x04` | zip4j (AES-256, ZipCrypto) | `7z t` |
| RAR4 | `Rar!\x1a\x07\x00` | junrar (fichier complet) | `unrar t` |
| RAR5 | `Rar!\x1a\x07\x01\x00` | pswcheck PBKDF2 (header seul) + fallback junrar | `unrar t` |
| 7Z | `7z\xbc\xaf'\x1c` | non supporté (détecté mais rejeté) | — |

## Installation

### 1. Coordinateur (PC serveur)

Prérequis : Python 3.10+, `7z` ou `unrar` dans le PATH (ou installés aux emplacements standards).

```bash
git clone https://github.com/gcomptedz/mobile-grid-poc.git
cd mobile-grid-poc
python coordinator.py
