"""Schlankes Uebersetzungssystem ohne Qt-Linguist-Toolchain: Deutsch ist die
Quellsprache und dient als Schluessel. tr() schlaegt den Text in der aktuell
gewaehlten Sprache nach und faellt auf den deutschen Originaltext zurueck,
falls kein Eintrag existiert. Platzhalter werden per str.format() ersetzt,
NACH dem Nachschlagen -- die Platzhalternamen muessen daher in allen drei
Sprachvarianten identisch sein."""

LANGUAGES = [("de", "Deutsch"), ("en", "English"), ("fr", "Français")]

_current_lang = "de"


def set_language(lang: str):
    global _current_lang
    _current_lang = lang if lang in {code for code, _ in LANGUAGES} else "de"


def get_language() -> str:
    return _current_lang


def tr(text: str, **kwargs) -> str:
    translated = TRANSLATIONS.get(_current_lang, {}).get(text, text)
    if kwargs:
        return translated.format(**kwargs)
    return translated


TRANSLATIONS = {
    "en": {
        "Bereit.": "Ready.",
        "{groups} Gruppen · {images} Bilder ({marked_images} markiert) · "
        "{size} gesamt ({marked_size} markiert) · Datenbank {db_size}":
            "{groups} groups · {images} pictures ({marked_images} marked) · "
            "{size} total ({marked_size} marked) · database {db_size}",
        "Einstellungen": "Settings",
        "CPU-Kerne…": "CPU cores…",
        "Sprache": "Language",
        "Darstellung": "Appearance",
        "Dunkel": "Dark",
        "Hell": "Light",
        "Die Sprache wird vollständig erst nach einem Neustart der App übernommen.":
            "The language will take full effect only after restarting the app.",
        "CPU-Kerne": "CPU cores",
        "Verfügbare Kerne: {n}": "Available cores: {n}",
        "Kerne freilassen (nicht nutzen):": "Cores to leave free (not used):",
        "Genutzte Kerne beim Scannen: {n}": "Cores used while scanning: {n}",
        "Ordner hinzufügen…": "Add folder…",
        "Ordner entfernen": "Remove folder",
        "Zurücksetzen…": "Reset…",
        "Löscht Hashes, Gruppen und Ablehnungen für einen sauberen Neustart. "
        "Quellordner und Einstellungen bleiben erhalten, keine Dateien werden angefasst.":
            "Deletes hashes, groups and rejections for a clean restart. "
            "Source folders and settings are kept, no files on disk are touched.",
        "Ähnlichkeit:": "Similarity:",
        "Suche starten": "Start search",
        "Pause": "Pause",
        "Stop": "Stop",
        "Gefundene Treffergruppen": "Found match groups",
        "Markiert": "Marked",
        "Markiert — Klick auf eine Zeile in dieser Spalte markiert/entmarkiert die ganze Gruppe.":
            "Marked — clicking a row in this column marks/unmarks the whole group.",
        "M": "M",
        "Gruppe": "Group",
        "Bilder": "Pics",
        "Größe": "Size",
        "Ordner": "Folder",
        "Markierte löschen": "Delete marked",
        "Markierte umbenennen": "Rename marked",
        "Markierte verschieben": "Move marked",
        "Kein Duplikat (ablehnen)": "Not a duplicate (reject)",
        "Später entscheiden": "Decide later",
        "Ordner auswählen": "Select folder",
        "Bitte zuerst die laufende Suche stoppen.": "Please stop the running search first.",
        "Wirklich alle Scan-Ergebnisse zurücksetzen?\n\n"
        "Gehashte Bilder, gefundene Gruppen und abgelehnte Paare werden gelöscht, "
        "damit der nächste Scan komplett von vorn beginnt. Die gemerkten Quellordner "
        "und Einstellungen bleiben erhalten. Es werden dabei KEINE Dateien auf der "
        "Festplatte gelöscht.":
            "Really reset all scan results?\n\n"
            "Hashed images, found groups and rejected pairs will be deleted so the "
            "next scan starts completely fresh. The remembered source folders and "
            "settings are kept. NO files on disk will be deleted.",
        "Datenbank zurückgesetzt.": "Database reset.",
        "Bitte zuerst mindestens einen Ordner hinzufügen.": "Please add at least one folder first.",
        "Fortsetzen": "Resume",
        "Datenbank wird vorbereitet…": "Preparing database…",
        "Stoppe… (Fortschritt bleibt gespeichert)": "Stopping… (progress is kept)",
        "Fortgesetzt…": "Resumed…",
        "Pausiert. (Fortschritt bleibt gespeichert)": "Paused. (progress is kept)",
        "Suche gestoppt.": "Search stopped.",
        "Suche abgeschlossen.": "Search finished.",
        "Fehler beim Scannen:\n{message}": "Error while scanning:\n{message}",
        "Wird untersucht: {name}": "Examining: {name}",
        "Keine Bilder markiert.": "No pictures marked.",
        "{n} Datei(en) in den Papierkorb verschieben?": "Move {n} file(s) to the Recycle Bin?",
        "{n} Datei(en) konnten nicht in den Papierkorb verschoben werden "
        "(in der App trotzdem als gelöscht markiert):\n{errors}":
            "{n} file(s) could not be moved to the Recycle Bin "
            "(still marked as deleted in the app):\n{errors}",
        "Einige Dateien konnten nicht umbenannt werden:\n{errors}": "Some files could not be renamed:\n{errors}",
        "Zielordner wählen": "Choose target folder",
        "Einige Dateien konnten nicht verschoben werden:\n{errors}": "Some files could not be moved:\n{errors}",
        "Beende laufenden Scan sauber…": "Shutting down running scan cleanly…",
        "Bestätigt ähnlich": "Confirmed similar",
        "Wahrscheinlich ähnlich": "Probably similar",
        "Möglicherweise ähnlich": "Possibly similar",
        "Vielleicht ähnlich": "Maybe similar",
        "Überrasch mich": "Surprise me",
        "Datenbank wird vorbereitet – Ordner werden durchsucht…": "Preparing database – scanning folders…",
        "Ordner werden durchsucht…": "Scanning folders…",
        "{n} Dateien gefunden…": "{n} files found…",
        "{n} Dateien erfasst.": "{n} files registered.",
        "Bilder werden analysiert und verglichen…": "Analyzing and comparing images…",
        "{name} · {done_bytes} von {total_bytes} untersucht · seit {elapsed} · "
        "noch ca. {eta} · Datenbank {db_size}":
            "{name} · {done_bytes} of {total_bytes} examined · running for {elapsed} · "
            "about {eta} left · database {db_size}",
        "unbekannt": "unknown",
        "{n} Sek.": "{n} sec.",
        "{n} Min.": "{n} min.",
        "{n} Std.": "{n} hr.",
        "FotoDuplimat wird gestartet…": "Starting FotoDuplimat…",
        "Vorschau\nnicht verfügbar": "Preview\nnot available",
        "Distanz zur Referenz: {d}": "Distance to reference: {d}",
        "Markieren": "Mark",
        "Nur dieses behalten": "Keep only this one",
        "Doppelklick zum Zoomen · Mausrad-Klick zum Markieren": "Double-click to zoom · Wheel-click to mark",
        "Bild {current} von {total}": "Image {current} of {total}",
        "Mausrad: Zoom · Bild wechseln: Rechtsklick + Mausrad, < / > oder Cursortasten ←/→ · Mausrad-Klick: Markieren":
            "Wheel: zoom · Switch image: right-click + wheel, < / > or cursor keys ←/→ · Wheel-click: mark",
        "Vorheriges Bild":
            "Previous picture",
        "Nächstes Bild":
            "Next picture",
        "Nach Updates suchen":
            "Check for updates",
        "Einmal am Tag auf GitHub nachsehen, ob es eine neue Version gibt":
            "Check GitHub once a day for a new version",
        "Update {v} verfügbar":
            "Update {v} available",
        "Version {v} steht auf GitHub bereit – klicken für Download":
            "Version {v} is available on GitHub – click to download",
        "Download-Seite öffnen":
            "Open download page",
        "Diese Version ausblenden":
            "Hide this version",
        "Nicht mehr nach Updates suchen":
            "Stop checking for updates",
        "FotoDuplimat ist kostenlos. Wer die Entwicklung unterstützen möchte, kann über den Knopf unten eine kleine Spende per PayPal schicken – vielen Dank!":
            "FotoDuplimat is free. If you would like to support its development, you can send a small donation via PayPal with the button below – thank you!",
        "Spenden via PayPal":
            "Donate via PayPal",
        "Schließen":
            "Close",
        "Dasselbe geht per Linksklick auf die Knöpfe \"<\" und \">\" neben \"Bild x von y\" oder mit den Cursortasten links/rechts. Am Ende der Gruppe geht es wieder von vorn los.":
            "The same works by left-clicking the \"<\" and \">\" buttons next to \"Image x of y\" or with the left/right cursor keys. At the end of the group it wraps around to the start.",
        "Hilfe → \"Nach Updates suchen\": FotoDuplimat fragt höchstens einmal am Tag bei GitHub nach, ob es eine neue Version gibt (dabei wird nur die Versionsnummer abgefragt, nichts von Ihren Fotos oder Daten übertragen). Gibt es eine, erscheint rechts in der Statusleiste ein grüner Knopf mit Download-Link; die Funktion lässt sich dort abschalten.":
            "Help → \"Check for updates\": FotoDuplimat asks GitHub at most once a day whether a new version exists (only the version number is requested; nothing about your photos or data is transmitted). If there is one, a green button with the download link appears on the right of the status bar; the feature can be switched off there.",
        "Hilfe": "Help",
        "Anleitung": "Guide",
        "Über FotoDuplimat…": "About FotoDuplimat…",
        "Über FotoDuplimat": "About FotoDuplimat",
        "Version {v}": "Version {v}",
        "Findet doppelte und ähnliche Fotos per Perceptual Hashing — das zweite Werkzeug "
        "einer kleinen Foto-Werkzeug-Serie, nach FotoRepomat, inspiriert von VisiPics.":
            "Finds duplicate and similar photos using perceptual hashing — the second tool "
            "in a small series of photo tools, after FotoRepomat, inspired by VisiPics.",
        "FotoDuplimat entstand in enger Zusammenarbeit mit Claude (Anthropic) — "
        "von der ersten Zeile Code bis zur letzten Fehlerbehebung (und den paar "
        "Bugs, die sich zwischendurch selbst wieder eingebaut haben).":
            "FotoDuplimat was built in close collaboration with Claude (Anthropic) — "
            "from the first line of code to the last bugfix (and the handful of bugs "
            "it introduced and then fixed again along the way).",
        "Ordner & Suche": "Folders & search",
        "Über \"Ordner hinzufügen…\" Quellordner auswählen. Sie werden dauerhaft gemerkt, auch nach einem Neustart.":
            "Use \"Add folder…\" to choose source folders. They are remembered permanently, even after a restart.",
        "Der Ähnlichkeits-Regler bestimmt, wie streng verglichen wird — von \"Bestätigt ähnlich\" bis "
        "\"Überrasch mich\". Bei zu wenigen Treffern eine lockerere Stufe probieren.":
            "The similarity slider sets how strict the comparison is — from \"Confirmed similar\" to "
            "\"Surprise me\". If too few matches turn up, try a looser level.",
        "\"Suche starten\" beginnt den Scan, \"Pause\" unterbricht ihn (Fortschritt bleibt erhalten), "
        "\"Stop\" beendet ihn sauber.":
            "\"Start search\" begins the scan, \"Pause\" suspends it (progress is kept), "
            "\"Stop\" ends it cleanly.",
        "\"Zurücksetzen…\" löscht alle bisherigen Scan-Ergebnisse für einen kompletten Neuanfang — "
        "Quellordner und Einstellungen bleiben erhalten, es werden keine Dateien gelöscht.":
            "\"Reset…\" deletes all previous scan results for a completely fresh start — "
            "source folders and settings are kept, no files are deleted.",
        "Während der Suche": "While scanning",
        "Das gerade untersuchte Bild wird live mit Vorschau angezeigt, auch wenn noch keine Dublette "
        "gefunden wurde.":
            "The image currently being examined is shown live with a preview, even before any "
            "duplicate has been found.",
        "Gefundene Treffergruppen erscheinen sofort in der Liste, nicht erst am Ende.":
            "Found match groups appear in the list right away, not only at the end.",
        "Trefferliste": "Match list",
        "Klick auf eine Spaltenüberschrift (Markiert, Gruppe, Anz. Bilder, Größe, Ordner) sortiert danach "
        "— nochmaliger Klick auf dieselbe Spalte kehrt die Richtung um.":
            "Click a column header (Marked, Group, No. of pics, Size, Folder) to sort by it — clicking "
            "the same header again reverses the direction.",
        "Klick in die \"M\"-Spalte einer Zeile markiert bzw. entmarkiert ALLE Bilder dieser Gruppe auf einmal, ohne sie erst öffnen zu müssen — ein sauberer Alles-an/Alles-aus-Wechsel.":
            "Clicking the \"M\" column of a row marks or unmarks ALL pictures in that group at once, without opening it first — a clean all-on/all-off toggle.",
        "Rechtsklick + Mausrad navigiert durch die Liste, normales Scrollen bleibt erhalten.":
            "Right-click + wheel navigates through the list; normal scrolling still works.",
        "Bereits bearbeitete Gruppen werden farblich hervorgehoben.":
            "Groups already worked on are highlighted with a background color.",
        "Ein Neusortieren passiert nur, wenn Sie selbst auf eine Spaltenüberschrift klicken — Löschen, "
        "Ablehnen usw. verändert die Reihenfolge nicht.":
            "Re-sorting only happens when you click a column header yourself — deleting, rejecting, "
            "etc. does not change the order.",
        "Detailbereich": "Detail area",
        "\"Markieren\"-Checkbox oder Mausrad-Klick auf das Vorschaubild markiert ein Bild zur weiteren Aktion.":
            "The \"Mark\" checkbox, or a wheel-click on the thumbnail, marks a picture for further action.",
        "\"Nur dieses behalten\" markiert automatisch alle anderen Bilder der Gruppe und springt zur "
        "nächsten Gruppe.":
            "\"Keep only this one\" automatically marks all other pictures in the group and jumps to "
            "the next group.",
        "Markierungen gelten gruppenübergreifend — mehrere Gruppen durchgehen, markieren, und erst am "
        "Ende gesammelt handeln.":
            "Marks apply across groups — go through several groups, mark as you go, and act on "
            "everything together at the end.",
        "Doppelklick auf ein Vorschaubild öffnet das Zoom-Fenster.":
            "Double-clicking a thumbnail opens the zoom window.",
        "Zoom-Fenster": "Zoom window",
        "Mausrad zoomt, Ziehen mit der linken Maustaste verschiebt den Ausschnitt.":
            "The wheel zooms; dragging with the left mouse button pans the view.",
        "Rechtsklick + Mausrad wechselt zum nächsten/vorherigen Bild der Gruppe — Zoom und Bildausschnitt "
        "bleiben dabei erhalten (bei kleineren Duplikaten entsprechend stärker vergrößert, für den "
        "direkten Vergleich).":
            "Right-click + wheel switches to the next/previous picture in the group — zoom and framing "
            "are kept (scaled up further for smaller duplicates, for a direct comparison).",
        "Mausrad-Klick markiert das aktuelle Bild, genau wie im Hauptfenster.":
            "A wheel-click marks the current picture, just like in the main window.",
        "Globale Aktionen": "Global actions",
        "\"Markierte löschen\" verschiebt die markierten Dateien in den Windows-Papierkorb (mit Rückfrage) — bei Bedarf von dort wiederherstellbar.":
            "\"Delete marked\" moves the marked files to the Windows Recycle Bin (with a confirmation prompt) — recoverable from there if needed.",
        "\"Markierte umbenennen\" öffnet den Umbenennen-Dialog: fester Name (bei einer Datei) oder ein "
        "Muster aus Präfix, altem Dateinamen, fortlaufender Nummerierung und Suffix. Einstellungen und "
        "die nächste Nummer werden gemerkt.":
            "\"Rename marked\" opens the rename dialog: a fixed name (for a single file) or a pattern "
            "made of prefix, old filename, running numbering, and suffix. Settings and the next number "
            "are remembered.",
        "\"Markierte verschieben\" verschiebt die markierten Dateien in einen gewählten Zielordner.":
            "\"Move marked\" moves the marked files into a chosen target folder.",
        "\"Kein Duplikat (ablehnen)\" merkt sich die Gruppe als falschen Treffer und blendet sie aus.":
            "\"Not a duplicate (reject)\" remembers the group as a false match and hides it.",
        "\"Später entscheiden\" springt ohne Aktion zur nächsten Gruppe.":
            "\"Decide later\" jumps to the next group without taking any action.",
        "Einstellungen": "Settings",
        "CPU-Kerne: wie viele Rechenkerne beim Scannen frei bleiben sollen.":
            "CPU cores: how many processor cores to leave free while scanning.",
        "Sprache: Deutsch, English oder Français (wird nach einem Neustart vollständig übernommen).":
            "Language: German, English or French (takes full effect after a restart).",
        "Darstellung: Dunkel oder Hell, wechselt sofort.":
            "Appearance: Dark or Light, switches instantly.",
        "\"Gespeicherte Namen verwalten…\" bearbeitet nur die interne Vorschlagsliste für \"+ Person\"/\"+ Ort\" — nicht die Bilddateien selbst. Praktisch, um einen bereits korrigierten, veralteten Namen aus den künftigen Vorschlägen zu entfernen, damit er nicht versehentlich wieder ausgewählt wird.":
            "\"Manage saved names…\" only edits the internal suggestion list for \"+ Person\"/\"+ Place\" — not the image files themselves. Handy for removing an already-corrected, outdated name from future suggestions so it doesn't get accidentally picked again.",
        "Unterstützte Formate": "Supported formats",
        "JPG, PNG, GIF, BMP, TIFF, PCX, PSD sowie die neueren Formate WebP, JXL, HEIC/HEIF.":
            "JPG, PNG, GIF, BMP, TIFF, PCX, PSD, as well as the newer formats WebP, JXL, HEIC/HEIF.",
        "Wird gerade untersucht …": "Currently examining …",
        "Noch keine Dublette gefunden.": "No duplicate found yet.",
        "{n} Datei(en) markiert": "{n} file(s) marked",
        "Fester Name": "Fixed name",
        "Muster": "Pattern",
        "Präfix:": "Prefix:",
        "[alter Dateiname] einfügen": "Insert [old filename]",
        "Nummerierung (###)": "Numbering (###)",
        "Stellen:": "Digits:",
        "Start bei:": "Start at:",
        "Suffix:": "Suffix:",
        "Vorschau: {names}": "Preview: {names}",
        "Mehrere Dateien würden denselben Namen erhalten:\n{names}":
            "Several files would end up with the same name:\n{names}",
        "Diese Zieldateien existieren bereits:\n{names}": "These target files already exist:\n{names}",
        "Vorherige Sitzung gefunden": "Previous session found",
        "Es liegt bereits ein gespeicherter Scan-Stand vor:": "A saved scan already exists:",
        "(kein Quellordner gemerkt)": "(no source folder remembered)",
        "{n} Dateien erfasst": "{n} files recorded",
        "{n} Dublettengruppen gefunden": "{n} duplicate groups found",
        "Gesamtgröße: {size}": "Total size: {size}",
        "Letzte Aktivität: {when}": "Last activity: {when}",
        "Hinweis: {n} Datei(en) wurden noch nicht fertig gehasht oder verglichen — "
        "der letzte Lauf wurde vermutlich unterbrochen (z.B. durch Stop, Absturz oder "
        "Programmende während der Suche).":
            "Note: {n} file(s) were not yet fully hashed or compared — the last run "
            "was likely interrupted (e.g. by Stop, a crash, or quitting during the search).",
        "Mit dem gespeicherten Stand weiterarbeiten, oder eine komplett neue, "
        "frische Suche beginnen? Bei \"Neu beginnen\" werden nur die Scan-Ergebnisse "
        "gelöscht (Quellordner und Einstellungen bleiben erhalten) — es werden dabei "
        "KEINE Dateien auf der Festplatte gelöscht.":
            "Continue with the saved results, or start a completely fresh search? "
            "\"Start fresh\" only deletes the scan results (source folders and settings "
            "are kept) — NO files are deleted from disk.",
        "Weiterarbeiten": "Continue",
        "Neu beginnen": "Start fresh",
        "Weitere Aktionen…": "More actions…",
        "Alle Bilder dieses Ordners de-/markieren": "Mark/unmark all pictures in this folder",
        "Bild umbenennen…": "Rename picture…",
        "Metadaten anpassen…": "Edit metadata…",
        "Quellordner öffnen": "Open source folder",
        "Metadaten anpassen": "Edit metadata",
        "Aufnahmedatum:": "Date taken:",
        "Personen:": "People:",
        "Orte:": "Places:",
        "+ Person": "+ Person",
        "+ Ort": "+ Place",
        "Name der Person:": "Person's name:",
        "Name des Ortes:": "Place name:",
        "Entfernen": "Remove",
        "Metadaten konnten nicht geschrieben werden:\n{error}":
            "Could not write metadata:\n{error}",
        "ExifTool meldete einen Fehler.": "ExifTool reported an error.",
        "ExifTool wurde nicht gefunden.": "ExifTool was not found.",
        "ExifTool antwortete nicht (Zeitüberschreitung).": "ExifTool did not respond (timeout).",
        "Metadaten der Markierten ändern…": "Edit metadata of marked…",
        "Metadaten der Markierten ändern": "Edit metadata of marked",
        "Wird auf {n} markierte Datei(en) angewendet.": "Will be applied to {n} marked file(s).",
        "Aufnahmedatum setzen:": "Set date taken:",
        "Unveränderte Einträge werden nicht angetastet. Nur \"+X\", "
        "\"Umbenennen\" und \"Entfernen\" wirken sich auf die Dateien aus, "
        "die den jeweiligen Namen haben bzw. erhalten sollen. Ein Zusatz "
        "\"(nur in X von Y Bildern vorhanden)\" zeigt, wenn ein Name nicht "
        "bei allen markierten Dateien vorkommt. Über \"+X\" erneut denselben "
        "Namen eingeben, um ihn auf allen markierten Dateien nachzutragen.":
            "Unchanged entries are left alone. Only \"+X\", \"Rename\", and \"Remove\" "
            "affect the files that have (or should get) that name. A note "
            "\"(only present in X of Y pictures)\" shows when a name isn't "
            "present on every marked file. Enter the same name again via \"+X\" "
            "to backfill it onto every marked file.",
        "{name} (wird ergänzt)": "{name} (will be added)",
        "Umbenennen…": "Rename…",
        "Umbenennen": "Rename",
        "{name} (nur in {count} von {total} Bildern vorhanden)":
            "{name} (only present in {count} of {total} pictures)",
        "Metadaten suchen und markieren…": "Search & mark metadata…",
        "Durchsucht die Metadaten ALLER erfassten Dateien nach einem Personen- "
        "oder Ortsnamen und markiert jede Fundstelle -- praktisch, um einen "
        "vorläufigen Namen zu finden und anschließend gesammelt zu korrigieren.":
            "Searches the metadata of ALL recorded files for a person or place "
            "name and marks every match -- handy for finding a placeholder "
            "name and then correcting it all at once.",
        "Nach Metadaten suchen und markieren": "Search & mark metadata",
        "Personen": "People",
        "Orte": "Places",
        "Feld:": "Field:",
        "Gesuchter Name:": "Name to search for:",
        "Durchsucht die Metadaten ALLER erfassten Dateien (unabhängig von "
        "Gruppen/Ordnern) nach einer exakten Übereinstimmung und markiert "
        "jede Fundstelle. Praktisch, um einen vorläufigen Namen zu finden "
        "und anschließend über \"Metadaten der Markierten ändern…\" in "
        "einem Rutsch zu korrigieren.":
            "Searches the metadata of ALL recorded files (regardless of group/folder) "
            "for an exact match and marks every hit. Handy for finding a "
            "placeholder name and then correcting it in one go via "
            "\"Edit metadata of marked…\".",
        "Suchen und markieren": "Search and mark",
        "Keine Dateien erfasst.": "No files recorded.",
        "Metadaten werden durchsucht…": "Searching metadata…",
        "Suche läuft": "Search in progress",
        "Abbrechen": "Cancel",
        "Keine Dateien mit „{query}“ gefunden.": "No files found with “{query}”.",
        "{n} Datei(en) mit „{query}“ gefunden und markiert.":
            "{n} file(s) found and marked with “{query}”.",
        "Gespeicherte Namen verwalten…": "Manage saved names…",
        "Gespeicherte Namen verwalten": "Manage saved names",
        "Verwaltet nur die intern gemerkte Vorschlagsliste für \"+ Person\"/"
        "\"+ Ort\" — ändert NICHTS an den Bilddateien selbst. Praktisch, um "
        "einen bereits korrigierten, veralteten Namen aus den künftigen "
        "Vorschlägen zu entfernen.":
            "Manages only the internally remembered suggestion list for \"+ Person\"/"
            "\"+ Place\" — changes NOTHING on the image files themselves. Handy for "
            "removing an already-corrected, outdated name from future suggestions.",
        "Metadaten werden aktualisiert… {done}/{total}": "Updating metadata… {done}/{total}",
        "Bei einigen Dateien konnten die Metadaten nicht geschrieben werden:\n{errors}":
            "Metadata could not be written for some files:\n{errors}",
        "Metadaten für {n} Datei(en) aktualisiert.": "Metadata updated for {n} file(s).",
        "Markierungen aufheben": "Clear marks",
        "{n} Markierung(en) aufgehoben.": "{n} mark(s) cleared.",
        "\"Weitere Aktionen…\" bietet je Bild: alle Bilder desselben Ordners de-/markieren, nur dieses eine Bild umbenennen, seine Metadaten anpassen, oder den Quellordner im Windows-Explorer öffnen (die Datei wird dort direkt markiert ausgewählt).":
            "\"More actions…\" offers per picture: mark/unmark all pictures in the same folder, rename just this one picture, edit its metadata, or open the source folder in Windows Explorer (the file is selected there directly).",
        "Aufnahmedatum sowie Personen- und Ortsangaben lassen sich direkt bearbeiten — ohne Gesichtsrahmen oder Koordinaten, einfach als Namen fürs ganze Foto.":
            "The date taken, people, and places can be edited directly — no face boxes or coordinates, just names for the whole picture.",
        "Bereits eingetragene Personen/Orte werden immer alphabetisch sortiert angezeigt.":
            "Already entered people/places are always shown sorted alphabetically.",
        "\"+ Person\" / \"+ Ort\" schlagen bereits früher eingegebene Namen zur Auswahl vor, sobald man zu tippen beginnt.":
            "\"+ Person\" / \"+ Place\" suggest previously entered names as soon as you start typing.",
        "\"Umbenennen…\" ändert einen vorhandenen Eintrag direkt, statt ihn entfernen und neu eintragen zu müssen.":
            "\"Rename…\" changes an existing entry directly, instead of having to remove and re-add it.",
        "Beim gemeinsamen Bearbeiten mehrerer markierter Dateien werden unveränderte, bereits vorhandene Einträge NICHT auf andere Dateien übertragen — nur \"+X\", \"Umbenennen…\" und \"Entfernen\" wirken sich tatsächlich aus (bei den Dateien, die den jeweiligen Namen haben bzw. erhalten sollen).":
            "When editing several marked files together, unchanged existing entries are NOT carried over to other files — only \"+X\", \"Rename…\", and \"Remove\" actually take effect (on the files that have, or should get, that name).",
        "Kommt ein Name nicht bei allen markierten Dateien vor, zeigt der Zusatz \"(nur in X von Y Bildern vorhanden)\" das direkt an der Liste an. Über \"+X\" denselben Namen erneut eingeben, um ihn gezielt auf allen markierten Dateien nachzutragen — bei Dateien, die ihn schon haben, passiert dabei nichts.":
            "If a name isn't present on every marked file, the note \"(only present in X of Y pictures)\" shows this right in the list. Enter the same name again via \"+X\" to specifically backfill it onto every marked file — nothing happens for files that already have it.",
        "Änderungen werden direkt in die Bilddatei geschrieben (über das mitgelieferte ExifTool) — es entsteht keine separate Metadaten-Datei.":
            "Changes are written directly into the image file (via the bundled ExifTool) — no separate metadata file is created.",
        "Personen und Orte werden zusätzlich als \"Person|Name\" / \"Ort|Name\" in das klassische IPTC-Schlagwörter-Feld gespiegelt, da manche Programme (z.B. ACDSee) das moderne Personen-Feld nicht anzeigen. Andere, selbst gesetzte Schlagwörter bleiben davon unberührt.":
            "People and places are also mirrored as \"Person|Name\" / \"Ort|Name\" into the classic IPTC Keywords field, since some programs (e.g. ACDSee) don't display the modern people field. Other, self-added keywords are left untouched.",
        "Beim Schreiben darf sich das Dateidatum (letzte Änderung) jetzt ändern — damit Programme wie ACDSee die Aktualisierung überhaupt bemerken. Fehlt einem Bild noch ein Aufnahmedatum, wird beim allerersten Schreibvorgang automatisch das bisherige Dateidatum als Aufnahmedatum dauerhaft übernommen, bevor es sich ändert — die Information geht also nicht verloren, sondern zieht ins Aufnahmedatum um.":
            "The file's modification date is now allowed to change when writing — so programs like ACDSee actually notice the update. If a picture has no date taken yet, the very first write automatically carries the previous modification date over into the date-taken field before it changes — so the information isn't lost, it just moves into the date-taken field.",
        "\"Metadaten der Markierten ändern…\" zeigt die bei den markierten Dateien bereits vorhandenen Personen/Orte an und trägt Aufnahmedatum, Personen und/oder Orte bei allen markierten Dateien auf einmal ein. Unveränderte Einträge werden nicht angetastet — nur \"+X\", \"Umbenennen…\" und \"Entfernen\" wirken sich auf die jeweils betroffenen Dateien aus. Praktisch in Kombination mit \"Alle Bilder dieses Ordners de-/markieren\": erst den Ordner markieren, dann gemeinsam den Ort/die Personen eintragen oder korrigieren.":
            "\"Edit metadata of marked…\" shows the people/places already present on the marked files and enters the date taken, people, and/or places for all marked files at once. Unchanged entries are left alone — only \"+X\", \"Rename…\", and \"Remove\" affect the files actually concerned. Handy together with \"Mark/unmark all pictures in this folder\": mark the folder first, then enter or correct the place/people for all of them together.",
        "\"Metadaten suchen und markieren…\" (unten bei den globalen Aktionen) durchsucht die Metadaten ALLER erfassten Dateien — unabhängig von Gruppen/Ordnern — nach einem Personen- oder Ortsnamen und markiert jede Fundstelle. Praktisch, um einen vorläufig überall gleich eingegebenen Namen zu finden und anschließend über \"Metadaten der Markierten ändern…\" in einem Rutsch zu korrigieren. Bei großen Sammlungen kann die Suche einige Zeit dauern, lässt sich aber jederzeit abbrechen.":
            "\"Search & mark metadata…\" (down with the global actions) searches the metadata of ALL recorded files — regardless of group/folder — for a person or place name and marks every match. Handy for finding a name entered the same way everywhere as a placeholder and then correcting it in one go via \"Edit metadata of marked…\". For large collections the search can take a while, but it can be cancelled anytime.",
        "\"Markierungen aufheben\" demarkiert alle markierten Bilder auf einmal, gruppenübergreifend — ohne sie zu löschen, umzubenennen oder zu verschieben.":
            "\"Clear marks\" unmarks all marked pictures at once, across groups — without deleting, renaming, or moving them.",
        "— keine Angabe —": "— none —",
        "Achtung: {n} Gruppe(n) sind jetzt komplett markiert (rot in der Liste) "
        "— beim Löschen bliebe dort kein Bild übrig.":
            "Warning: {n} group(s) are now fully marked (red in the list) "
            "— deleting would leave no picture there.",
        "Achtung: Gruppe ist jetzt komplett markiert (rot in der Liste) "
        "— beim Löschen bliebe dort kein Bild übrig.":
            "Warning: this group is now fully marked (red in the list) "
            "— deleting would leave no picture there.",
        "Achtung: Bei {n} Gruppe(n) sind ALLE Bilder markiert — dort würde "
        "kein Bild übrig bleiben.\n\nTrotzdem {count} Datei(en) in den "
        "Papierkorb verschieben?":
            "Warning: {n} group(s) have ALL pictures marked — no picture would remain there."
            "\n\nMove {count} file(s) to the Recycle Bin anyway?",
    },
    "fr": {
        "Bereit.": "Prêt.",
        "{groups} Gruppen · {images} Bilder ({marked_images} markiert) · "
        "{size} gesamt ({marked_size} markiert) · Datenbank {db_size}":
            "{groups} groupes · {images} images ({marked_images} sélectionnées) · "
            "{size} au total ({marked_size} sélectionnées) · base de données {db_size}",
        "Einstellungen": "Paramètres",
        "CPU-Kerne…": "Cœurs CPU…",
        "Sprache": "Langue",
        "Darstellung": "Apparence",
        "Dunkel": "Sombre",
        "Hell": "Clair",
        "Die Sprache wird vollständig erst nach einem Neustart der App übernommen.":
            "La langue ne sera pleinement appliquée qu'après un redémarrage de l'application.",
        "CPU-Kerne": "Cœurs CPU",
        "Verfügbare Kerne: {n}": "Cœurs disponibles : {n}",
        "Kerne freilassen (nicht nutzen):": "Cœurs à laisser libres (non utilisés) :",
        "Genutzte Kerne beim Scannen: {n}": "Cœurs utilisés pendant l'analyse : {n}",
        "Ordner hinzufügen…": "Ajouter un dossier…",
        "Ordner entfernen": "Retirer le dossier",
        "Zurücksetzen…": "Réinitialiser…",
        "Löscht Hashes, Gruppen und Ablehnungen für einen sauberen Neustart. "
        "Quellordner und Einstellungen bleiben erhalten, keine Dateien werden angefasst.":
            "Supprime les empreintes, groupes et rejets pour repartir de zéro. "
            "Les dossiers sources et les paramètres sont conservés, aucun fichier n'est touché.",
        "Ähnlichkeit:": "Similarité :",
        "Suche starten": "Démarrer la recherche",
        "Pause": "Pause",
        "Stop": "Arrêter",
        "Gefundene Treffergruppen": "Groupes de doublons trouvés",
        "Markiert": "Sélectionné",
        "Markiert — Klick auf eine Zeile in dieser Spalte markiert/entmarkiert die ganze Gruppe.":
            "Sélectionné — cliquer sur une ligne dans cette colonne sélectionne/désélectionne tout le groupe.",
        "M": "S",
        "Gruppe": "Groupe",
        "Bilder": "Images",
        "Größe": "Taille",
        "Ordner": "Dossier",
        "Markierte löschen": "Supprimer la sélection",
        "Markierte umbenennen": "Renommer la sélection",
        "Markierte verschieben": "Déplacer la sélection",
        "Kein Duplikat (ablehnen)": "Pas un doublon (rejeter)",
        "Später entscheiden": "Décider plus tard",
        "Ordner auswählen": "Choisir un dossier",
        "Bitte zuerst die laufende Suche stoppen.": "Veuillez d'abord arrêter la recherche en cours.",
        "Wirklich alle Scan-Ergebnisse zurücksetzen?\n\n"
        "Gehashte Bilder, gefundene Gruppen und abgelehnte Paare werden gelöscht, "
        "damit der nächste Scan komplett von vorn beginnt. Die gemerkten Quellordner "
        "und Einstellungen bleiben erhalten. Es werden dabei KEINE Dateien auf der "
        "Festplatte gelöscht.":
            "Vraiment réinitialiser tous les résultats d'analyse ?\n\n"
            "Les empreintes calculées, les groupes trouvés et les paires rejetées seront "
            "supprimés afin que la prochaine analyse reparte entièrement à zéro. Les dossiers "
            "sources mémorisés et les paramètres sont conservés. AUCUN fichier ne sera "
            "supprimé du disque.",
        "Datenbank zurückgesetzt.": "Base de données réinitialisée.",
        "Bitte zuerst mindestens einen Ordner hinzufügen.": "Veuillez d'abord ajouter au moins un dossier.",
        "Fortsetzen": "Reprendre",
        "Datenbank wird vorbereitet…": "Préparation de la base de données…",
        "Stoppe… (Fortschritt bleibt gespeichert)": "Arrêt… (la progression est conservée)",
        "Fortgesetzt…": "Reprise…",
        "Pausiert. (Fortschritt bleibt gespeichert)": "En pause. (la progression est conservée)",
        "Suche gestoppt.": "Recherche arrêtée.",
        "Suche abgeschlossen.": "Recherche terminée.",
        "Fehler beim Scannen:\n{message}": "Erreur pendant l'analyse :\n{message}",
        "Wird untersucht: {name}": "Examen en cours : {name}",
        "Keine Bilder markiert.": "Aucune image sélectionnée.",
        "{n} Datei(en) in den Papierkorb verschieben?": "Déplacer {n} fichier(s) vers la corbeille ?",
        "{n} Datei(en) konnten nicht in den Papierkorb verschoben werden "
        "(in der App trotzdem als gelöscht markiert):\n{errors}":
            "{n} fichier(s) n'ont pas pu être déplacés vers la corbeille "
            "(marqués comme supprimés dans l'application malgré tout) :\n{errors}",
        "Einige Dateien konnten nicht umbenannt werden:\n{errors}":
            "Certains fichiers n'ont pas pu être renommés :\n{errors}",
        "Zielordner wählen": "Choisir le dossier de destination",
        "Einige Dateien konnten nicht verschoben werden:\n{errors}":
            "Certains fichiers n'ont pas pu être déplacés :\n{errors}",
        "Beende laufenden Scan sauber…": "Arrêt propre de l'analyse en cours…",
        "Bestätigt ähnlich": "Similarité confirmée",
        "Wahrscheinlich ähnlich": "Probablement similaire",
        "Möglicherweise ähnlich": "Peut-être similaire",
        "Vielleicht ähnlich": "Similarité incertaine",
        "Überrasch mich": "Surprends-moi",
        "Datenbank wird vorbereitet – Ordner werden durchsucht…":
            "Préparation de la base de données – analyse des dossiers…",
        "Ordner werden durchsucht…": "Analyse des dossiers…",
        "{n} Dateien gefunden…": "{n} fichiers trouvés…",
        "{n} Dateien erfasst.": "{n} fichiers enregistrés.",
        "Bilder werden analysiert und verglichen…": "Analyse et comparaison des images…",
        "{name} · {done_bytes} von {total_bytes} untersucht · seit {elapsed} · "
        "noch ca. {eta} · Datenbank {db_size}":
            "{name} · {done_bytes} sur {total_bytes} examinés · en cours depuis {elapsed} · "
            "environ {eta} restant · base de données {db_size}",
        "unbekannt": "inconnu",
        "{n} Sek.": "{n} s",
        "{n} Min.": "{n} min",
        "{n} Std.": "{n} h",
        "FotoDuplimat wird gestartet…": "Démarrage de FotoDuplimat…",
        "Vorschau\nnicht verfügbar": "Aperçu\nindisponible",
        "Distanz zur Referenz: {d}": "Distance à la référence : {d}",
        "Markieren": "Sélectionner",
        "Nur dieses behalten": "Ne garder que celle-ci",
        "Doppelklick zum Zoomen · Mausrad-Klick zum Markieren": "Double-clic pour zoomer · Clic molette pour sélectionner",
        "Bild {current} von {total}": "Image {current} sur {total}",
        "Mausrad: Zoom · Bild wechseln: Rechtsklick + Mausrad, < / > oder Cursortasten ←/→ · Mausrad-Klick: Markieren":
            "Molette : zoom · Changer d'image : clic droit + molette, < / > ou touches ←/→ · Clic molette : sélectionner",
        "Vorheriges Bild":
            "Image précédente",
        "Nächstes Bild":
            "Image suivante",
        "Nach Updates suchen":
            "Rechercher des mises à jour",
        "Einmal am Tag auf GitHub nachsehen, ob es eine neue Version gibt":
            "Vérifier une fois par jour sur GitHub s'il existe une nouvelle version",
        "Update {v} verfügbar":
            "Mise à jour {v} disponible",
        "Version {v} steht auf GitHub bereit – klicken für Download":
            "La version {v} est disponible sur GitHub – cliquer pour télécharger",
        "Download-Seite öffnen":
            "Ouvrir la page de téléchargement",
        "Diese Version ausblenden":
            "Masquer cette version",
        "Nicht mehr nach Updates suchen":
            "Ne plus rechercher les mises à jour",
        "FotoDuplimat ist kostenlos. Wer die Entwicklung unterstützen möchte, kann über den Knopf unten eine kleine Spende per PayPal schicken – vielen Dank!":
            "FotoDuplimat est gratuit. Pour soutenir son développement, vous pouvez envoyer un petit don via PayPal avec le bouton ci-dessous – merci !",
        "Spenden via PayPal":
            "Faire un don via PayPal",
        "Schließen":
            "Fermer",
        "Dasselbe geht per Linksklick auf die Knöpfe \"<\" und \">\" neben \"Bild x von y\" oder mit den Cursortasten links/rechts. Am Ende der Gruppe geht es wieder von vorn los.":
            "La même chose fonctionne par clic gauche sur les boutons « < » et « > » à côté de « Image x sur y » ou avec les flèches gauche/droite. À la fin du groupe, on repart du début.",
        "Hilfe → \"Nach Updates suchen\": FotoDuplimat fragt höchstens einmal am Tag bei GitHub nach, ob es eine neue Version gibt (dabei wird nur die Versionsnummer abgefragt, nichts von Ihren Fotos oder Daten übertragen). Gibt es eine, erscheint rechts in der Statusleiste ein grüner Knopf mit Download-Link; die Funktion lässt sich dort abschalten.":
            "Aide → « Rechercher des mises à jour » : FotoDuplimat demande au plus une fois par jour à GitHub s'il existe une nouvelle version (seul le numéro de version est demandé, rien de vos photos ni de vos données n'est transmis). S'il y en a une, un bouton vert avec le lien de téléchargement apparaît à droite dans la barre d'état ; la fonction peut y être désactivée.",
        "Hilfe": "Aide",
        "Anleitung": "Guide",
        "Über FotoDuplimat…": "À propos de FotoDuplimat…",
        "Über FotoDuplimat": "À propos de FotoDuplimat",
        "Version {v}": "Version {v}",
        "Findet doppelte und ähnliche Fotos per Perceptual Hashing — das zweite Werkzeug "
        "einer kleinen Foto-Werkzeug-Serie, nach FotoRepomat, inspiriert von VisiPics.":
            "Trouve les photos en double et similaires par hachage perceptuel — le deuxième "
            "outil d'une petite série d'outils photo, après FotoRepomat, inspiré de VisiPics.",
        "FotoDuplimat entstand in enger Zusammenarbeit mit Claude (Anthropic) — "
        "von der ersten Zeile Code bis zur letzten Fehlerbehebung (und den paar "
        "Bugs, die sich zwischendurch selbst wieder eingebaut haben).":
            "FotoDuplimat a été créé en étroite collaboration avec Claude (Anthropic) — "
            "de la première ligne de code à la dernière correction de bug (et les quelques "
            "bugs introduits puis corrigés en cours de route).",
        "Ordner & Suche": "Dossiers et recherche",
        "Über \"Ordner hinzufügen…\" Quellordner auswählen. Sie werden dauerhaft gemerkt, auch nach einem Neustart.":
            "Choisissez les dossiers sources via « Ajouter un dossier… ». Ils sont mémorisés durablement, "
            "même après un redémarrage.",
        "Der Ähnlichkeits-Regler bestimmt, wie streng verglichen wird — von \"Bestätigt ähnlich\" bis "
        "\"Überrasch mich\". Bei zu wenigen Treffern eine lockerere Stufe probieren.":
            "Le curseur de similarité determine la rigueur de la comparaison — de « Similarité confirmée » "
            "à « Surprends-moi ». Si trop peu de résultats apparaissent, essayez un niveau plus souple.",
        "\"Suche starten\" beginnt den Scan, \"Pause\" unterbricht ihn (Fortschritt bleibt erhalten), "
        "\"Stop\" beendet ihn sauber.":
            "« Démarrer la recherche » lance l'analyse, « Pause » la suspend (la progression est "
            "conservée), « Arrêter » la termine proprement.",
        "\"Zurücksetzen…\" löscht alle bisherigen Scan-Ergebnisse für einen kompletten Neuanfang — "
        "Quellordner und Einstellungen bleiben erhalten, es werden keine Dateien gelöscht.":
            "« Réinitialiser… » supprime tous les résultats d'analyse précédents pour repartir entièrement "
            "à zéro — les dossiers sources et les paramètres sont conservés, aucun fichier n'est supprimé.",
        "Während der Suche": "Pendant la recherche",
        "Das gerade untersuchte Bild wird live mit Vorschau angezeigt, auch wenn noch keine Dublette "
        "gefunden wurde.":
            "L'image en cours d'examen est affichée en direct avec un aperçu, même si aucun doublon "
            "n'a encore été trouvé.",
        "Gefundene Treffergruppen erscheinen sofort in der Liste, nicht erst am Ende.":
            "Les groupes de doublons trouvés apparaissent immédiatement dans la liste, pas seulement à la fin.",
        "Trefferliste": "Liste des résultats",
        "Klick auf eine Spaltenüberschrift (Markiert, Gruppe, Anz. Bilder, Größe, Ordner) sortiert danach "
        "— nochmaliger Klick auf dieselbe Spalte kehrt die Richtung um.":
            "Cliquez sur un en-tête de colonne (Sélectionné, Groupe, Nb d'images, Taille, Dossier) pour "
            "trier selon ce critère — recliquer sur le même en-tête inverse le sens.",
        "Klick in die \"M\"-Spalte einer Zeile markiert bzw. entmarkiert ALLE Bilder dieser Gruppe auf einmal, ohne sie erst öffnen zu müssen — ein sauberer Alles-an/Alles-aus-Wechsel.":
            "Cliquer dans la colonne « M » d'une ligne sélectionne ou désélectionne TOUTES les images de ce groupe en une fois, sans avoir à l'ouvrir d'abord — une bascule tout-ou-rien.",
        "Rechtsklick + Mausrad navigiert durch die Liste, normales Scrollen bleibt erhalten.":
            "Clic droit + molette permet de naviguer dans la liste, le défilement normal reste disponible.",
        "Bereits bearbeitete Gruppen werden farblich hervorgehoben.":
            "Les groupes déjà traités sont mis en évidence par une couleur.",
        "Ein Neusortieren passiert nur, wenn Sie selbst auf eine Spaltenüberschrift klicken — Löschen, "
        "Ablehnen usw. verändert die Reihenfolge nicht.":
            "Un nouveau tri ne se produit que si vous cliquez vous-même sur un en-tête de colonne — "
            "supprimer, rejeter, etc. ne change pas l'ordre.",
        "Detailbereich": "Zone de détail",
        "\"Markieren\"-Checkbox oder Mausrad-Klick auf das Vorschaubild markiert ein Bild zur weiteren Aktion.":
            "La case « Sélectionner », ou un clic molette sur la vignette, sélectionne une image pour une "
            "action ultérieure.",
        "\"Nur dieses behalten\" markiert automatisch alle anderen Bilder der Gruppe und springt zur "
        "nächsten Gruppe.":
            "« Ne garder que celle-ci » sélectionne automatiquement toutes les autres images du groupe "
            "et passe au groupe suivant.",
        "Markierungen gelten gruppenübergreifend — mehrere Gruppen durchgehen, markieren, und erst am "
        "Ende gesammelt handeln.":
            "Les sélections s'appliquent à travers les groupes — parcourez plusieurs groupes, sélectionnez "
            "au fur et à mesure, puis agissez sur tout à la fin.",
        "Doppelklick auf ein Vorschaubild öffnet das Zoom-Fenster.":
            "Un double-clic sur une vignette ouvre la fenêtre de zoom.",
        "Zoom-Fenster": "Fenêtre de zoom",
        "Mausrad zoomt, Ziehen mit der linken Maustaste verschiebt den Ausschnitt.":
            "La molette zoome, glisser avec le bouton gauche déplace la vue.",
        "Rechtsklick + Mausrad wechselt zum nächsten/vorherigen Bild der Gruppe — Zoom und Bildausschnitt "
        "bleiben dabei erhalten (bei kleineren Duplikaten entsprechend stärker vergrößert, für den "
        "direkten Vergleich).":
            "Clic droit + molette passe à l'image suivante/précédente du groupe — le zoom et le cadrage "
            "sont conservés (agrandis davantage pour les doublons plus petits, pour une comparaison directe).",
        "Mausrad-Klick markiert das aktuelle Bild, genau wie im Hauptfenster.":
            "Un clic molette sélectionne l'image actuelle, tout comme dans la fenêtre principale.",
        "Globale Aktionen": "Actions globales",
        "\"Markierte löschen\" verschiebt die markierten Dateien in den Windows-Papierkorb (mit Rückfrage) — bei Bedarf von dort wiederherstellbar.":
            "« Supprimer la sélection » déplace les fichiers sélectionnés vers la corbeille Windows "
            "(avec confirmation) — récupérables depuis celle-ci si besoin.",
        "\"Markierte umbenennen\" öffnet den Umbenennen-Dialog: fester Name (bei einer Datei) oder ein "
        "Muster aus Präfix, altem Dateinamen, fortlaufender Nummerierung und Suffix. Einstellungen und "
        "die nächste Nummer werden gemerkt.":
            "« Renommer la sélection » ouvre la boîte de dialogue de renommage : nom fixe (pour un seul "
            "fichier) ou un modèle composé d'un préfixe, de l'ancien nom, d'une numérotation continue et "
            "d'un suffixe. Les paramètres et le prochain numéro sont mémorisés.",
        "\"Markierte verschieben\" verschiebt die markierten Dateien in einen gewählten Zielordner.":
            "« Déplacer la sélection » déplace les fichiers sélectionnés vers un dossier de destination choisi.",
        "\"Kein Duplikat (ablehnen)\" merkt sich die Gruppe als falschen Treffer und blendet sie aus.":
            "« Pas un doublon (rejeter) » mémorise le groupe comme un faux résultat et le masque.",
        "\"Später entscheiden\" springt ohne Aktion zur nächsten Gruppe.":
            "« Décider plus tard » passe au groupe suivant sans action.",
        "Einstellungen": "Paramètres",
        "CPU-Kerne: wie viele Rechenkerne beim Scannen frei bleiben sollen.":
            "Cœurs CPU : combien de cœurs de processeur laisser libres pendant l'analyse.",
        "Sprache: Deutsch, English oder Français (wird nach einem Neustart vollständig übernommen).":
            "Langue : allemand, anglais ou français (pleinement appliquée après un redémarrage).",
        "Darstellung: Dunkel oder Hell, wechselt sofort.":
            "Apparence : sombre ou claire, changement immédiat.",
        "\"Gespeicherte Namen verwalten…\" bearbeitet nur die interne Vorschlagsliste für \"+ Person\"/\"+ Ort\" — nicht die Bilddateien selbst. Praktisch, um einen bereits korrigierten, veralteten Namen aus den künftigen Vorschlägen zu entfernen, damit er nicht versehentlich wieder ausgewählt wird.":
            "« Gérer les noms enregistrés… » ne modifie que la liste de suggestions interne pour « + Personne »/« + Lieu » — pas les fichiers image eux-mêmes. Pratique pour retirer un nom déjà corrigé et obsolète des futures suggestions, afin qu'il ne soit pas sélectionné à nouveau par erreur.",
        "Unterstützte Formate": "Formats pris en charge",
        "JPG, PNG, GIF, BMP, TIFF, PCX, PSD sowie die neueren Formate WebP, JXL, HEIC/HEIF.":
            "JPG, PNG, GIF, BMP, TIFF, PCX, PSD, ainsi que les formats plus récents WebP, JXL, HEIC/HEIF.",
        "Wird gerade untersucht …": "Examen en cours …",
        "Noch keine Dublette gefunden.": "Aucun doublon trouvé pour l'instant.",
        "{n} Datei(en) markiert": "{n} fichier(s) sélectionné(s)",
        "Fester Name": "Nom fixe",
        "Muster": "Modèle",
        "Präfix:": "Préfixe :",
        "[alter Dateiname] einfügen": "Insérer [ancien nom]",
        "Nummerierung (###)": "Numérotation (###)",
        "Stellen:": "Chiffres :",
        "Start bei:": "Commencer à :",
        "Suffix:": "Suffixe :",
        "Vorschau: {names}": "Aperçu : {names}",
        "Mehrere Dateien würden denselben Namen erhalten:\n{names}":
            "Plusieurs fichiers porteraient le même nom :\n{names}",
        "Diese Zieldateien existieren bereits:\n{names}": "Ces fichiers de destination existent déjà :\n{names}",
        "Vorherige Sitzung gefunden": "Session précédente trouvée",
        "Es liegt bereits ein gespeicherter Scan-Stand vor:": "Un état de scan enregistré existe déjà :",
        "(kein Quellordner gemerkt)": "(aucun dossier source mémorisé)",
        "{n} Dateien erfasst": "{n} fichiers enregistrés",
        "{n} Dublettengruppen gefunden": "{n} groupes de doublons trouvés",
        "Gesamtgröße: {size}": "Taille totale : {size}",
        "Letzte Aktivität: {when}": "Dernière activité : {when}",
        "Hinweis: {n} Datei(en) wurden noch nicht fertig gehasht oder verglichen — "
        "der letzte Lauf wurde vermutlich unterbrochen (z.B. durch Stop, Absturz oder "
        "Programmende während der Suche).":
            "Remarque : {n} fichier(s) n'ont pas encore été entièrement hachés ou comparés — "
            "le dernier passage a probablement été interrompu (p. ex. par Stop, un plantage "
            "ou la fermeture du programme pendant la recherche).",
        "Mit dem gespeicherten Stand weiterarbeiten, oder eine komplett neue, "
        "frische Suche beginnen? Bei \"Neu beginnen\" werden nur die Scan-Ergebnisse "
        "gelöscht (Quellordner und Einstellungen bleiben erhalten) — es werden dabei "
        "KEINE Dateien auf der Festplatte gelöscht.":
            "Continuer avec les résultats enregistrés, ou démarrer une recherche "
            "entièrement nouvelle ? « Nouveau départ » ne supprime que les résultats du "
            "scan (dossiers source et paramètres conservés) — AUCUN fichier n'est "
            "supprimé du disque.",
        "Weiterarbeiten": "Continuer",
        "Neu beginnen": "Nouveau départ",
        "Weitere Aktionen…": "Autres actions…",
        "Alle Bilder dieses Ordners de-/markieren": "Sélectionner/désélectionner toutes les images de ce dossier",
        "Bild umbenennen…": "Renommer l'image…",
        "Metadaten anpassen…": "Modifier les métadonnées…",
        "Quellordner öffnen": "Ouvrir le dossier source",
        "Metadaten anpassen": "Modifier les métadonnées",
        "Aufnahmedatum:": "Date de prise de vue :",
        "Personen:": "Personnes :",
        "Orte:": "Lieux :",
        "+ Person": "+ Personne",
        "+ Ort": "+ Lieu",
        "Name der Person:": "Nom de la personne :",
        "Name des Ortes:": "Nom du lieu :",
        "Entfernen": "Supprimer",
        "Metadaten konnten nicht geschrieben werden:\n{error}":
            "Impossible d'écrire les métadonnées :\n{error}",
        "ExifTool meldete einen Fehler.": "ExifTool a signalé une erreur.",
        "ExifTool wurde nicht gefunden.": "ExifTool est introuvable.",
        "ExifTool antwortete nicht (Zeitüberschreitung).": "ExifTool n'a pas répondu (délai dépassé).",
        "Metadaten der Markierten ändern…": "Modifier les métadonnées des sélectionnés…",
        "Metadaten der Markierten ändern": "Modifier les métadonnées des sélectionnés",
        "Wird auf {n} markierte Datei(en) angewendet.": "Sera appliqué à {n} fichier(s) sélectionné(s).",
        "Aufnahmedatum setzen:": "Définir la date de prise de vue :",
        "Unveränderte Einträge werden nicht angetastet. Nur \"+X\", "
        "\"Umbenennen\" und \"Entfernen\" wirken sich auf die Dateien aus, "
        "die den jeweiligen Namen haben bzw. erhalten sollen. Ein Zusatz "
        "\"(nur in X von Y Bildern vorhanden)\" zeigt, wenn ein Name nicht "
        "bei allen markierten Dateien vorkommt. Über \"+X\" erneut denselben "
        "Namen eingeben, um ihn auf allen markierten Dateien nachzutragen.":
            "Les entrées non modifiées ne sont pas touchées. Seuls « +X », « Renommer » "
            "et « Supprimer » affectent les fichiers ayant (ou devant recevoir) ce nom. "
            "Une mention « (présent seulement sur X des Y images) » apparaît quand un nom "
            "n'est pas présent sur tous les fichiers sélectionnés. Saisissez à nouveau le "
            "même nom via « +X » pour le compléter sur tous les fichiers sélectionnés.",
        "{name} (wird ergänzt)": "{name} (sera complété)",
        "Umbenennen…": "Renommer…",
        "Umbenennen": "Renommer",
        "{name} (nur in {count} von {total} Bildern vorhanden)":
            "{name} (présent seulement sur {count} des {total} images)",
        "Metadaten suchen und markieren…": "Rechercher et sélectionner des métadonnées…",
        "Durchsucht die Metadaten ALLER erfassten Dateien nach einem Personen- "
        "oder Ortsnamen und markiert jede Fundstelle -- praktisch, um einen "
        "vorläufigen Namen zu finden und anschließend gesammelt zu korrigieren.":
            "Recherche dans les métadonnées de TOUS les fichiers enregistrés un nom "
            "de personne ou de lieu et sélectionne chaque correspondance -- pratique "
            "pour trouver un nom provisoire et le corriger ensuite en une fois.",
        "Nach Metadaten suchen und markieren": "Rechercher et sélectionner des métadonnées",
        "Personen": "Personnes",
        "Orte": "Lieux",
        "Feld:": "Champ :",
        "Gesuchter Name:": "Nom recherché :",
        "Durchsucht die Metadaten ALLER erfassten Dateien (unabhängig von "
        "Gruppen/Ordnern) nach einer exakten Übereinstimmung und markiert "
        "jede Fundstelle. Praktisch, um einen vorläufigen Namen zu finden "
        "und anschließend über \"Metadaten der Markierten ändern…\" in "
        "einem Rutsch zu korrigieren.":
            "Recherche dans les métadonnées de TOUS les fichiers enregistrés (indépendamment "
            "des groupes/dossiers) une correspondance exacte et sélectionne chaque résultat. "
            "Pratique pour trouver un nom provisoire et le corriger en une fois via "
            "« Modifier les métadonnées des sélectionnés… ».",
        "Suchen und markieren": "Rechercher et sélectionner",
        "Keine Dateien erfasst.": "Aucun fichier enregistré.",
        "Metadaten werden durchsucht…": "Recherche dans les métadonnées…",
        "Suche läuft": "Recherche en cours",
        "Abbrechen": "Annuler",
        "Keine Dateien mit „{query}“ gefunden.": "Aucun fichier trouvé avec « {query} ».",
        "{n} Datei(en) mit „{query}“ gefunden und markiert.":
            "{n} fichier(s) trouvé(s) et sélectionné(s) avec « {query} ».",
        "Gespeicherte Namen verwalten…": "Gérer les noms enregistrés…",
        "Gespeicherte Namen verwalten": "Gérer les noms enregistrés",
        "Verwaltet nur die intern gemerkte Vorschlagsliste für \"+ Person\"/"
        "\"+ Ort\" — ändert NICHTS an den Bilddateien selbst. Praktisch, um "
        "einen bereits korrigierten, veralteten Namen aus den künftigen "
        "Vorschlägen zu entfernen.":
            "Gère uniquement la liste de suggestions mémorisée en interne pour « + Personne »/"
            "« + Lieu » — ne modifie RIEN sur les fichiers image eux-mêmes. Pratique pour "
            "retirer un nom déjà corrigé et obsolète des futures suggestions.",
        "Metadaten werden aktualisiert… {done}/{total}": "Mise à jour des métadonnées… {done}/{total}",
        "Bei einigen Dateien konnten die Metadaten nicht geschrieben werden:\n{errors}":
            "Impossible d'écrire les métadonnées pour certains fichiers :\n{errors}",
        "Metadaten für {n} Datei(en) aktualisiert.": "Métadonnées mises à jour pour {n} fichier(s).",
        "Markierungen aufheben": "Effacer les sélections",
        "{n} Markierung(en) aufgehoben.": "{n} sélection(s) effacée(s).",
        "\"Weitere Aktionen…\" bietet je Bild: alle Bilder desselben Ordners de-/markieren, nur dieses eine Bild umbenennen, seine Metadaten anpassen, oder den Quellordner im Windows-Explorer öffnen (die Datei wird dort direkt markiert ausgewählt).":
            "« Autres actions… » propose par image : sélectionner/désélectionner toutes les images du même dossier, renommer uniquement cette image, modifier ses métadonnées, ou ouvrir le dossier source dans l'Explorateur Windows (le fichier y est directement sélectionné).",
        "Aufnahmedatum sowie Personen- und Ortsangaben lassen sich direkt bearbeiten — ohne Gesichtsrahmen oder Koordinaten, einfach als Namen fürs ganze Foto.":
            "La date de prise de vue ainsi que les personnes et les lieux peuvent être modifiés directement — sans cadre de visage ni coordonnées, simplement comme des noms pour toute la photo.",
        "Bereits eingetragene Personen/Orte werden immer alphabetisch sortiert angezeigt.":
            "Les personnes/lieux déjà saisis sont toujours affichés triés par ordre alphabétique.",
        "\"+ Person\" / \"+ Ort\" schlagen bereits früher eingegebene Namen zur Auswahl vor, sobald man zu tippen beginnt.":
            "« + Personne » / « + Lieu » suggèrent les noms déjà saisis auparavant dès que vous commencez à taper.",
        "\"Umbenennen…\" ändert einen vorhandenen Eintrag direkt, statt ihn entfernen und neu eintragen zu müssen.":
            "« Renommer… » modifie une entrée existante directement, au lieu de devoir la supprimer et la ressaisir.",
        "Beim gemeinsamen Bearbeiten mehrerer markierter Dateien werden unveränderte, bereits vorhandene Einträge NICHT auf andere Dateien übertragen — nur \"+X\", \"Umbenennen…\" und \"Entfernen\" wirken sich tatsächlich aus (bei den Dateien, die den jeweiligen Namen haben bzw. erhalten sollen).":
            "Lors de la modification groupée de plusieurs fichiers sélectionnés, les entrées existantes non modifiées ne sont PAS reportées sur d'autres fichiers — seuls « +X », « Renommer… » et « Supprimer » ont un effet réel (sur les fichiers ayant, ou devant recevoir, ce nom).",
        "Kommt ein Name nicht bei allen markierten Dateien vor, zeigt der Zusatz \"(nur in X von Y Bildern vorhanden)\" das direkt an der Liste an. Über \"+X\" denselben Namen erneut eingeben, um ihn gezielt auf allen markierten Dateien nachzutragen — bei Dateien, die ihn schon haben, passiert dabei nichts.":
            "Si un nom n'est pas présent sur tous les fichiers sélectionnés, la mention « (présent seulement sur X des Y images) » l'indique directement dans la liste. Saisissez à nouveau le même nom via « +X » pour le compléter spécifiquement sur tous les fichiers sélectionnés — rien ne se passe pour les fichiers qui l'ont déjà.",
        "Änderungen werden direkt in die Bilddatei geschrieben (über das mitgelieferte ExifTool) — es entsteht keine separate Metadaten-Datei.":
            "Les modifications sont écrites directement dans le fichier image (via l'ExifTool fourni) — aucun fichier de métadonnées séparé n'est créé.",
        "Personen und Orte werden zusätzlich als \"Person|Name\" / \"Ort|Name\" in das klassische IPTC-Schlagwörter-Feld gespiegelt, da manche Programme (z.B. ACDSee) das moderne Personen-Feld nicht anzeigen. Andere, selbst gesetzte Schlagwörter bleiben davon unberührt.":
            "Les personnes et les lieux sont aussi reflétés sous la forme « Person|Nom » / « Ort|Nom » dans le champ classique des mots-clés IPTC, car certains programmes (par ex. ACDSee) n'affichent pas le champ personnes moderne. Les autres mots-clés que vous avez ajoutés vous-même ne sont pas touchés.",
        "Beim Schreiben darf sich das Dateidatum (letzte Änderung) jetzt ändern — damit Programme wie ACDSee die Aktualisierung überhaupt bemerken. Fehlt einem Bild noch ein Aufnahmedatum, wird beim allerersten Schreibvorgang automatisch das bisherige Dateidatum als Aufnahmedatum dauerhaft übernommen, bevor es sich ändert — die Information geht also nicht verloren, sondern zieht ins Aufnahmedatum um.":
            "La date de modification du fichier peut désormais changer lors de l'écriture — pour que des programmes comme ACDSee remarquent la mise à jour. Si une image n'a pas encore de date de prise de vue, la toute première écriture reprend automatiquement l'ancienne date de modification comme date de prise de vue avant qu'elle ne change — l'information n'est donc pas perdue, elle se déplace simplement vers la date de prise de vue.",
        "\"Metadaten der Markierten ändern…\" zeigt die bei den markierten Dateien bereits vorhandenen Personen/Orte an und trägt Aufnahmedatum, Personen und/oder Orte bei allen markierten Dateien auf einmal ein. Unveränderte Einträge werden nicht angetastet — nur \"+X\", \"Umbenennen…\" und \"Entfernen\" wirken sich auf die jeweils betroffenen Dateien aus. Praktisch in Kombination mit \"Alle Bilder dieses Ordners de-/markieren\": erst den Ordner markieren, dann gemeinsam den Ort/die Personen eintragen oder korrigieren.":
            "« Modifier les métadonnées des sélectionnés… » affiche les personnes/lieux déjà présents sur les fichiers sélectionnés et saisit la date de prise de vue, les personnes et/ou les lieux pour tous les fichiers sélectionnés en une fois. Les entrées non modifiées ne sont pas touchées — seuls « +X », « Renommer… » et « Supprimer » affectent les fichiers réellement concernés. Pratique avec « Sélectionner/désélectionner toutes les images de ce dossier » : sélectionner d'abord le dossier, puis saisir ou corriger ensemble le lieu/les personnes.",
        "\"Metadaten suchen und markieren…\" (unten bei den globalen Aktionen) durchsucht die Metadaten ALLER erfassten Dateien — unabhängig von Gruppen/Ordnern — nach einem Personen- oder Ortsnamen und markiert jede Fundstelle. Praktisch, um einen vorläufig überall gleich eingegebenen Namen zu finden und anschließend über \"Metadaten der Markierten ändern…\" in einem Rutsch zu korrigieren. Bei großen Sammlungen kann die Suche einige Zeit dauern, lässt sich aber jederzeit abbrechen.":
            "« Rechercher et sélectionner des métadonnées… » (en bas avec les actions globales) recherche dans les métadonnées de TOUS les fichiers enregistrés — indépendamment des groupes/dossiers — un nom de personne ou de lieu et sélectionne chaque résultat. Pratique pour trouver un nom saisi partout de la même façon à titre provisoire, puis le corriger en une fois via « Modifier les métadonnées des sélectionnés… ». Pour de grandes collections, la recherche peut prendre du temps, mais elle peut être annulée à tout moment.",
        "\"Markierungen aufheben\" demarkiert alle markierten Bilder auf einmal, gruppenübergreifend — ohne sie zu löschen, umzubenennen oder zu verschieben.":
            "« Effacer les sélections » désélectionne toutes les images sélectionnées en une fois, tous groupes confondus — sans les supprimer, renommer ou déplacer.",
        "— keine Angabe —": "— aucune —",
        "Achtung: {n} Gruppe(n) sind jetzt komplett markiert (rot in der Liste) "
        "— beim Löschen bliebe dort kein Bild übrig.":
            "Attention : {n} groupe(s) sont maintenant entièrement sélectionnés (en rouge dans la liste) "
            "— la suppression n'y laisserait aucune image.",
        "Achtung: Gruppe ist jetzt komplett markiert (rot in der Liste) "
        "— beim Löschen bliebe dort kein Bild übrig.":
            "Attention : ce groupe est maintenant entièrement sélectionné (en rouge dans la liste) "
            "— la suppression n'y laisserait aucune image.",
        "Achtung: Bei {n} Gruppe(n) sind ALLE Bilder markiert — dort würde "
        "kein Bild übrig bleiben.\n\nTrotzdem {count} Datei(en) in den "
        "Papierkorb verschieben?":
            "Attention : {n} groupe(s) ont TOUTES les images sélectionnées — aucune image "
            "n'y resterait.\n\nDéplacer quand même {count} fichier(s) vers la corbeille ?",
    },
}
