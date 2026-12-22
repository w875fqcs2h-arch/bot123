# Drakensang Farmplaner

Ein offline lauffähiger Farmrouten- und Dungeonplaner für Linux im Browser. Er steuert das Spiel nicht und benötigt keine Netzwerkverbindung.

## Funktionen

- Zonen, Reisestopps und Dungeons mit Dauer, Loot und Notizen erfassen
- Farmrouten in beliebiger Reihenfolge zusammenstellen
- Gesamtzeit und verwendete Zonen automatisch berechnen
- Daten lokal im Browser speichern
- JSON importieren und exportieren
- Beispieldaten zum Ausprobieren laden

Die Beispieldaten sind frei erfunden und keine aktuellen Spieldaten. Trage die gewünschten Drakensang-Online-Zonen und Dungeons selbst ein.

## Starten

Öffne `index.html` direkt in einem modernen Browser. Alternativ kannst du einen lokalen Server nur auf deinem Rechner starten:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Danach `http://127.0.0.1:8000` öffnen.

## Tests

Voraussetzungen: Node.js 18 oder neuer.

```bash
npm test
npm run check
```

Es werden keine Abhängigkeiten installiert.

## Datensicherung

Über **JSON exportieren** kannst du eine Sicherungskopie deiner Planerdaten herunterladen. Über **JSON importieren** stellst du sie wieder her. Die Daten werden ausschließlich im `localStorage` des Browsers gespeichert.
