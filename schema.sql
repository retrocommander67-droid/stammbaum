-- Stammbaum: Schema für Supabase (SQL Editor einfügen und ausführen)
create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null default '',
  rolle text not null default 'mitglied' check (rolle in ('admin','mitglied'))
);
create table public.personen (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  geboren text default '', gestorben text default '', ort text default '',
  eltern uuid[] not null default '{}',
  partner uuid[] not null default '{}',
  erstellt_von uuid default auth.uid(),
  erstellt_am timestamptz not null default now()
);
create table public.beitraege (
  id uuid primary key default gen_random_uuid(),
  person_id uuid not null references public.personen(id) on delete cascade,
  autor_id uuid not null default auth.uid() references auth.users(id),
  autor_name text not null default '',
  text text not null check (length(text) > 0),
  erstellt_am timestamptz not null default now()
);

-- Profil automatisch bei neuem Benutzer anlegen (Name = Teil vor dem @, später änderbar)
create function public.neues_profil() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles(id, name) values (new.id, coalesce(new.raw_user_meta_data->>'name', split_part(new.email,'@',1)));
  return new;
end $$;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.neues_profil();

create function public.ist_admin() returns boolean language sql stable security definer set search_path = public as
$$ select exists(select 1 from public.profiles where id = auth.uid() and rolle = 'admin') $$;

alter table public.profiles enable row level security;
alter table public.personen enable row level security;
alter table public.beitraege enable row level security;

-- nur eingeloggte Benutzer; alle Mitglieder lesen und pflegen gemeinsam
create policy "profile lesen" on public.profiles for select to authenticated using (true);
create policy "eigenes profil aendern" on public.profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid() and rolle = (select rolle from public.profiles where id = auth.uid()));
create policy "personen lesen" on public.personen for select to authenticated using (true);
create policy "personen anlegen" on public.personen for insert to authenticated with check (true);
create policy "personen aendern" on public.personen for update to authenticated using (true) with check (true);
create policy "personen loeschen nur admin" on public.personen for delete to authenticated using (public.ist_admin());
create policy "beitraege lesen" on public.beitraege for select to authenticated using (true);
create policy "beitraege eigene anlegen" on public.beitraege for insert to authenticated with check (autor_id = auth.uid());
create policy "beitraege eigene aendern" on public.beitraege for update to authenticated using (autor_id = auth.uid()) with check (autor_id = auth.uid());
create policy "beitraege loeschen eigene oder admin" on public.beitraege for delete to authenticated using (autor_id = auth.uid() or public.ist_admin());

-- Danach: Dich selbst zum Admin machen (E-Mail anpassen):
-- update public.profiles set rolle='admin' where id = (select id from auth.users where email='DEINE@MAIL');

-- ===== Erweiterung (Migration "personen_erweitert_und_fotos", 2026-12-27) =====
-- alter table public.personen add column vorname text not null default '', add column zweitnamen text not null default '',
--   add column nachname text not null default '', add column geburtsname text not null default '', add column beruf text not null default '',
--   add column geburtsort text not null default '', add column wohnort text not null default '', add column sterbeort text not null default '',
--   add column foto_pfad text;
-- Privater Storage-Bucket "fotos" (nur angemeldete Benutzer dürfen lesen/schreiben, Bilder nur per signierter URL):
-- insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types) values ('fotos','fotos',false,5242880,array['image/jpeg','image/png','image/webp']);
-- plus 4 Policies auf storage.objects für Rolle authenticated mit bucket_id='fotos'.

-- ===== WICHTIG: Tabellenrechte (Migration "grants_fuer_angemeldete") =====
-- Ohne diese Rechte meldet Supabase "permission denied", obwohl die RLS-Policies stimmen. Genau daran lag es, dass nichts gespeichert wurde.
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.personen, public.beitraege to authenticated;
grant select, update on public.profiles to authenticated;
revoke all on public.personen, public.beitraege, public.profiles from anon;

-- ===== Beziehungsarten (Migration "beziehungsarten") =====
-- alter table public.personen add column partner_art jsonb not null default '{}'::jsonb, add column eltern_art jsonb not null default '{}'::jsonb;
-- partner_art: {partnerId: verheiratet|partner|geschieden|frueher}   eltern_art: {elternId: leiblich|adoptiv|stief|pflege} (fehlend = leiblich)
