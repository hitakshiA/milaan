-- Milaan store. PostgreSQL 16+. Run by `milaan migrate` as a role that may create roles.
-- Rules: every table has customer_id; row-level security is on and forced; the app role owns nothing and can't bypass it.
-- What people and machines said is add-only. Job state lives in the schema `dbos`, which holds ids only, never page text.

create table customer (customer_id text primary key check (customer_id ~ '^[a-z0-9-]{1,40}$'), name text not null, at timestamptz not null default now());

create table person (
  customer_id text not null references customer, login text not null unique, name text not null,
  role text not null check (role in ('clerk','engineer')), token_sha bytea unique check (octet_length(token_sha) = 32),
  at timestamptz not null default now(), primary key (customer_id, login));

-- the newest line counts; older ones show who changed what
create table customer_setting (
  customer_id text not null references customer, n bigint generated always as identity, mode text not null check (mode in ('shadow','live')),
  auto_cap numeric not null check (auto_cap >= 0), auto_accept boolean not null, why text not null, who text not null,
  at timestamptz not null default clock_timestamp(), primary key (customer_id, n));

create table project (
  customer_id text not null references customer, id text not null unique, name text not null, pack text not null check (pack in ('construction','freight')),
  release text not null, trace_id text not null check (trace_id ~ '^[0-9a-f]{32}$'),
  input_seq bigint not null default 0,      -- goes up with every page read and every answer
  solved_seq bigint not null default 0,     -- how far the shown result has got
  answered_seq bigint not null default 0,   -- the last answer
  state_no bigint not null default 0, notice_seq bigint not null default 0,
  at timestamptz not null default now(), primary key (customer_id, id));

create table job (
  customer_id text not null, id text not null, project_id text not null, lane text not null check (lane in ('urgent','bulk')),
  who text not null, at timestamptz not null default now(), primary key (customer_id, id), foreign key (customer_id, project_id) references project (customer_id, id));

create table file (
  customer_id text not null, id text not null, project_id text not null, job_id text not null, sha text not null, name text not null, blob text not null,
  bytes bigint not null, pages int not null, lane text not null, tries int not null default 0,
  status text not null default 'waiting' check (status in ('waiting','ready','failed')), problem text, at timestamptz not null default now(),
  primary key (customer_id, id), unique (customer_id, project_id, sha),
  foreign key (customer_id, project_id) references project (customer_id, id), foreign key (customer_id, job_id) references job (customer_id, id));

create table page (
  customer_id text not null, id text not null, project_id text not null, file_id text not null, number int not null, body text not null,
  image_sha text not null, image_blob text not null, original_blob text not null, lane text not null, tries int not null default 0,
  status text not null default 'waiting' check (status in ('waiting','read','failed','aside')), read_key text, problem text, at timestamptz not null default now(),
  primary key (customer_id, id), foreign key (customer_id, project_id) references project (customer_id, id), foreign key (customer_id, file_id) references file (customer_id, id));
create index on page (customer_id, project_id, number);
create index on page (customer_id, file_id);

-- one line per engine step: what went in, what came out. The key holds the release, so the same work is never paid for twice.
create table step_run (
  customer_id text not null references customer, step text not null, key text not null, project_id text, release text not null,
  input text not null, output text not null, output_sha text not null, seconds double precision not null, tokens bigint not null default 0,
  trace_id text not null, at timestamptz not null default now(), primary key (customer_id, step, key));
create index on step_run (customer_id, project_id, step);

create table state (
  customer_id text not null, project_id text not null, no bigint not null, input_seq bigint not null, release text not null,
  papers_key text not null, check_key text not null, questions_key text not null, at timestamptz not null default now(),
  primary key (customer_id, project_id, no), foreign key (customer_id, project_id) references project (customer_id, id));

-- which project an engine id belongs to
create table ref (
  customer_id text not null, kind text not null, id text not null, project_id text not null,
  primary key (customer_id, kind, id), foreign key (customer_id, project_id) references project (customer_id, id));

create table answer (
  customer_id text not null, project_id text not null, seq bigint not null, question_id text not null, figure_id text not null, text text,
  who text not null, at text not null, before_no bigint not null,
  kind text not null default 'answer' check (kind in ('answer','waits','differs')),   -- waits: it fights the ink, a second person is asked. differs: the rows of a page question are not all the same
  primary key (customer_id, project_id, seq), foreign key (customer_id, project_id) references project (customer_id, id));

create table decision (
  customer_id text not null, n bigint generated always as identity, project_id text not null, line_id text not null,
  decision text not null check (decision in ('paid','held','accepted_with_reason')), reason text, who text not null, line_hash text not null,
  at timestamptz not null default now(), primary key (customer_id, n), foreign key (customer_id, project_id) references project (customer_id, id),
  check (decision <> 'accepted_with_reason' or length(trim(reason)) > 0));
create index on decision (customer_id, project_id, line_id, n);

-- standing spot check: one accepted figure from many pages, typed again by two people who don't see the machine's value
create table spot_check (
  customer_id text not null, id text not null, project_id text not null, page_id text not null, figure_id text not null,
  machine_text text not null, release text not null, at timestamptz not null default now(),
  primary key (customer_id, id), foreign key (customer_id, page_id) references page (customer_id, id));
create table spot_answer (
  customer_id text not null, check_id text not null, who text not null, is_engineer boolean not null, text text, at timestamptz not null default clock_timestamp(),
  primary key (customer_id, check_id, who), foreign key (customer_id, check_id) references spot_check (customer_id, id));

create table notice (
  customer_id text not null, project_id text not null, seq bigint not null, kind text not null, body text not null, at timestamptz not null default now(),
  primary key (customer_id, project_id, seq), foreign key (customer_id, project_id) references project (customer_id, id));

-- the sealed record: one chain per project, and one called 'customer' for settings
create table record (
  customer_id text not null references customer, chain text not null, seq bigint not null, at text not null, who text not null, what text not null,
  about text not null, before text, after text, release text not null, trace text not null, seal text not null, primary key (customer_id, chain, seq));

create function seal_of(prev text, variadic parts text[]) returns text language sql immutable set search_path = pg_catalog as $$
  select encode(sha256(convert_to(prev || E'\n' || string_agg(coalesce(octet_length(convert_to(p, 'UTF8'))::text || ':' || p, '-'), E'\n' order by i), 'UTF8')), 'hex')
  from unnest(parts) with ordinality u(p, i) $$;

create function append_record(p_chain text, p_who text, p_what text, p_about text, p_before text, p_after text, p_release text, p_trace text)
returns table (r_seq bigint, r_seal text) language plpgsql security definer set search_path = milaan, pg_catalog as $$
declare c text := nullif(current_setting('milaan.customer', true), ''); s bigint; p text; t text; h text;
begin
  if c is null then raise exception 'no customer set' using errcode = '42501'; end if;
  perform pg_advisory_xact_lock(hashtextextended('record/' || c || '/' || p_chain, 0));   -- one writer at a time keeps the chain straight
  select r.seq, r.seal into s, p from record r where r.customer_id = c and r.chain = p_chain order by r.seq desc limit 1;
  s := coalesce(s, 0) + 1; p := coalesce(p, 'start'); t := to_char(clock_timestamp() at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"');
  h := seal_of(p, c, p_chain, s::text, t, p_who, p_what, p_about, p_before, p_after, p_release, p_trace);
  insert into record values (c, p_chain, s, t, p_who, p_what, p_about, p_before, p_after, p_release, p_trace, h);
  return query select s, h;
end $$;

-- the only three questions that may be asked before the customer is known
create function whoami(p_login text) returns table (customer_id text, login text, name text, role text) language sql stable security definer set search_path = milaan, pg_catalog as
  $$ select p.customer_id, p.login, p.name, p.role from person p where p.login = p_login $$;
create function whoami_token(p_sha bytea) returns table (customer_id text, login text, name text, role text) language sql stable security definer set search_path = milaan, pg_catalog as
  $$ select p.customer_id, p.login, p.name, p.role from person p where p.token_sha = p_sha $$;
create function customer_ids() returns setof text language sql stable security definer set search_path = milaan, pg_catalog as $$ select c.customer_id from customer c $$;

create function refuse() returns trigger language plpgsql as $$ begin raise exception '% is add-only', tg_table_name using errcode = '42501'; end $$;

do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'milaan' loop
    execute format('alter table milaan.%I enable row level security', t);
    execute format('alter table milaan.%I force row level security', t);
    execute format('create policy own_rows on milaan.%I using (customer_id = nullif(current_setting(''milaan.customer'', true), '''')) with check (customer_id = nullif(current_setting(''milaan.customer'', true), ''''))', t);
  end loop;
  foreach t in array array['record','step_run','state','answer','decision','spot_check','spot_answer','customer_setting'] loop
    execute format('create trigger add_only before update or delete on milaan.%I for each row execute function milaan.refuse()', t);
    execute format('create trigger no_truncate before truncate on milaan.%I for each statement execute function milaan.refuse()', t);
  end loop;
end $$;
-- whoami() and customer_ids() run as the owner and must see every person; nobody can log in as the owner
create policy owner_reads on person for select to milaan_owner using (true);
create policy owner_reads on customer for select to milaan_owner using (true);

revoke all on all tables in schema milaan from public;
revoke all on all functions in schema milaan from public;
grant usage on schema milaan to milaan_app;
grant select on all tables in schema milaan to milaan_app;
revoke select on person from milaan_app;
grant select (customer_id, login, name, role) on person to milaan_app;
grant insert on project, job, file, page, step_run, state, ref, answer, decision, spot_check, spot_answer, notice, customer_setting to milaan_app;
grant update (name, release, input_seq, solved_seq, answered_seq, state_no, notice_seq) on project to milaan_app;
grant update (status, problem, pages, tries, lane, job_id) on file to milaan_app;
grant update (status, problem, read_key, tries, lane) on page to milaan_app;
grant delete on notice to milaan_app;
grant execute on function seal_of, append_record, whoami, whoami_token, customer_ids to milaan_app;
