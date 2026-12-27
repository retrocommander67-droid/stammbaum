# Einrichtung Supabase + GitHub Pages

1. Auf supabase.com ein neues Projekt anlegen (Region EU, Gratis-Tarif).
2. **Authentication → Sign In / Providers → Email**: "Allow new users to sign up" ausschalten (keine Selbstregistrierung).
3. **SQL Editor**: Inhalt von `schema.sql` einfügen und ausführen.
4. **Authentication → Users → Add user**: Familienmitglieder mit E-Mail und Passwort anlegen (Haken "Auto Confirm"). Den Namen ggf. in `profiles` anpassen.
5. Dich selbst zum Admin machen (letzte Zeile in `schema.sql`).
6. **Project Settings → API**: `Project URL` und den `anon`/publishable Key in `config.js` eintragen. Der Key ist öffentlich vorgesehen, geschützt wird über die Zugriffsregeln. Den `service_role`-Key niemals eintragen.
7. Dateien in ein GitHub-Repo legen, unter Settings → Pages die Branch-Auslieferung aktivieren. Danach in Supabase unter Authentication → URL Configuration die Pages-Adresse als Site URL eintragen.

Ohne Einträge in `config.js` läuft die Seite im lokalen Demo-Modus (Daten nur im Browser).
Hinweis: Gratisprojekte pausieren nach längerer Inaktivität und lassen sich im Dashboard wieder starten.
