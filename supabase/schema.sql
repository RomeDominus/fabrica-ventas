-- ============================================================================
-- Fábrica de ventas · Supabase (Postgres) · esquema mínimo pero completo
-- Pegar en el SQL Editor del proyecto y ejecutar una vez.
-- ============================================================================

create extension if not exists "pgcrypto";

-- ---------------------------------------------------------------- contactos
create table if not exists contactos (
  id            uuid primary key default gen_random_uuid(),
  canal         text not null check (canal in ('telegram','whatsapp','web','email')),
  canal_id      text not null,                      -- chat id / teléfono / email
  nombre        text,
  empresa       text,
  email         text,
  telefono      text,
  estado        text not null default 'nuevo'
                check (estado in ('nuevo','calificado','cotizado','demo_agendada',
                                  'propuesta_enviada','ganado','perdido')),
  score         int  not null default 0 check (score between 0 and 100),
  servicio      text,
  presupuesto   numeric(12,2),
  plazo_dias    int,
  duracion_s    numeric(10,2),
  notas         text[]  not null default '{}',
  creado        timestamptz not null default now(),
  actualizado   timestamptz not null default now(),
  unique (canal, canal_id)
);

create index if not exists idx_contactos_estado on contactos (estado, score desc);
create index if not exists idx_contactos_actualizado on contactos (actualizado desc);

-- ---------------------------------------------------------------- mensajes
create table if not exists mensajes (
  id            bigserial primary key,
  contacto_id   uuid not null references contactos(id) on delete cascade,
  direccion     text not null check (direccion in ('entrante','saliente')),
  texto         text not null,
  intenciones   text[] not null default '{}',
  accion        text,
  proveedor_llm text,
  creado        timestamptz not null default now()
);
create index if not exists idx_mensajes_contacto on mensajes (contacto_id, creado desc);

-- ---------------------------------------------------------------- cotizaciones
create table if not exists cotizaciones (
  id            bigserial primary key,
  contacto_id   uuid not null references contactos(id) on delete cascade,
  servicio      text not null,
  cantidad      int not null default 1,
  duracion_s    numeric(10,2) not null default 0,
  extras        text[] not null default '{}',
  subtotal      numeric(12,2) not null,
  total         numeric(12,2) not null,
  rango_min     numeric(12,2) not null,
  rango_max     numeric(12,2) not null,
  dias_entrega  int not null,
  supuestos     text[] not null default '{}',
  avisos        text[] not null default '{}',
  creado        timestamptz not null default now()
);

-- ---------------------------------------------------------------- trabajos (fábrica)
create table if not exists trabajos (
  id            uuid primary key default gen_random_uuid(),
  contacto_id   uuid references contactos(id) on delete set null,
  tipo          text not null,                       -- render | lipsync | ensamblado | imagen
  plataforma    text not null,                       -- gh_actions | kaggle_gpu | kaggle_cpu | cf_ai
  estado        text not null default 'en_cola'
                check (estado in ('en_cola','corriendo','listo','error','cancelado')),
  payload       jsonb not null default '{}',
  resultado_url text,
  coste_cupo    int not null default 0,              -- unidades de cupo consumidas
  creado        timestamptz not null default now(),
  actualizado   timestamptz not null default now()
);
create index if not exists idx_trabajos_estado on trabajos (estado, creado);

-- ---------------------------------------------------------------- consumo de cupos
create table if not exists cupo_diario (
  dia           date not null,
  plataforma    text not null,
  usado         bigint not null default 0,
  unidad        text not null,
  primary key (dia, plataforma)
);

-- función: sumar consumo del día de forma atómica
create or replace function sumar_cupo(p_plataforma text, p_cantidad bigint, p_unidad text)
returns bigint language plpgsql as $$
declare total bigint;
begin
  insert into cupo_diario (dia, plataforma, usado, unidad)
  values (current_date, p_plataforma, p_cantidad, p_unidad)
  on conflict (dia, plataforma)
  do update set usado = cupo_diario.usado + excluded.usado
  returning usado into total;
  return total;
end $$;

-- ---------------------------------------------------------------- trigger updated_at
create or replace function tocar_actualizado() returns trigger language plpgsql as $$
begin new.actualizado = now(); return new; end $$;

drop trigger if exists trg_contactos_touch on contactos;
create trigger trg_contactos_touch before update on contactos
for each row execute function tocar_actualizado();

drop trigger if exists trg_trabajos_touch on trabajos;
create trigger trg_trabajos_touch before update on trabajos
for each row execute function tocar_actualizado();

-- ---------------------------------------------------------------- métricas
create or replace view embudo as
select estado, count(*) as leads, round(avg(score), 1) as score_medio,
       coalesce(sum(presupuesto), 0) as presupuesto_declarado
from contactos group by estado order by leads desc;

-- ---------------------------------------------------------------- RLS
-- El bot escribe con la service_role (bypassa RLS). El panel lee con la anon key
-- y solo ve lo que le corresponde: aquí, nada por defecto.
alter table contactos   enable row level security;
alter table mensajes    enable row level security;
alter table cotizaciones enable row level security;
alter table trabajos    enable row level security;
alter table cupo_diario enable row level security;
-- Sin políticas = solo service_role puede leer y escribir. Añadir políticas
-- cuando exista panel con login (auth.uid() por vendedor).
