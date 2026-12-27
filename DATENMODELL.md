# Datenmodell Stammbaum (Stand: erste Version)

**Person**: id, name, geboren, gestorben, ort, eltern[] (ids, max. 2), partner[] (ids, symmetrisch gespeichert), beitraege[]
**Beitrag** (Beschreibung): id, autor (Benutzername), datum, text. Mehrere Angehörige ergänzen eigene Beiträge; nichts wird überschrieben.
**Benutzer** (später durch Login): id, name, rolle (admin/mitglied). Der Admin legt Benutzer an.
Kinder werden aus eltern[] abgeleitet, nicht gespeichert.

Annahmen: Daten liegen vorerst nur im Browser (localStorage). Login-Stelle: Objekt `AUTH` in index.html (`aktuellerBenutzer()`), dort später echte Anmeldung und Server-Speicher einhängen.
