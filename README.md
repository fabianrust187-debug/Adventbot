# AdventBot 2026

Privater Teilnahme-Assistent. 63 recherchierte Kandidaten, keine automatische Freigabe. Quellen: siehe calendars.json. `pending` = Bedingungen offen; `blocked` = keine automatisierte Teilnahme; `manual` = manuell. Direktlinks fehlen teilweise; Quellenlinks dienen der Recherche, nicht der automatischen Teilnahme.

## Windows VPS

In eigenem Ordner, z.B. `C:\AdventBot`, Repository klonen. Python 3.11+ erforderlich. PowerShell: `powershell -ExecutionPolicy Bypass -File .\install.ps1` ausführen. Anschließend `profile.example.json` lokal als `profile.json` kopieren und ausfüllen. `run.ps1` erstellt den Bericht; `schedule.ps1` richtet tägliche Ausführung um 06:00 ein (VPS-Systemzeit). Keine Serverdienste oder Spielserver werden verändert. Kein offener Netzwerkport. Berichte unter `reports`, HTML im Browser öffnen.

## Freigaben

Automatische Teilnahme nur bei ausdrücklicher Erlaubnis des Veranstalters, nach menschlicher Prüfung, mit aktuellem Regeltext, genauem Formularadapter und lokalem Freigabeeintrag. Keine CAPTCHA-Umgehung, Newsletter, Social-Media-Aktionen, Mehrfachteilnahmen oder automatische Einwilligungen. Kein automatischer Versand in dieser Version. Niemals persönliche Daten committen. `profile.json` und `approvals.json` sind ausgeschlossen. Die Datenbank speichert keine Profildaten.
