-- Base CESI EDT uniquement. Préparer les variables serveur avant la bascule.
begin;
alter table public.plannings
  add column if not exists slots_per_day smallint not null default 4 check (slots_per_day in (4,6)),
  add column if not exists promo_count smallint not null default 2 check (promo_count between 1 and 3),
  add column if not exists events_p3 jsonb not null default '[]'::jsonb,
  add column if not exists archived boolean not null default false,
  add column if not exists analytical_code text,
  add column if not exists manager_name text;

create unique index if not exists edt_slug_unique on public.plannings(slug);
create table if not exists public.planning_favorites (
  username text not null,
  slug text not null references public.plannings(slug) on delete cascade on update cascade,
  primary key (username,slug)
);
create index if not exists edt_favorite_slug on public.planning_favorites(slug);
alter table public.planning_favorites enable row level security;
-- L'application authentifie ses comptes via FastAPI et utilise une clé serveur privée.
revoke all on public.planning_favorites, public.plannings, public.users from public, anon, authenticated;
grant select,insert,update,delete on public.planning_favorites, public.plannings to service_role;
grant select,insert on public.users to service_role;
notify pgrst, 'reload schema';
commit;
