-- From version 3 to 4: names and passwords, sessions and keys, an administrator, notes, done and bin, pages a person put right.
alter table person add column is_admin boolean not null default false, add column active boolean not null default true,
  add column password text, add column must_change boolean not null default false;
alter table person no force row level security;                                 -- for one line: the owner of the tables has to see every customer's people
update person set is_admin = true where role = 'engineer';                     -- whoever could decide about money may now also look after the people
alter table person force row level security;

-- one line per sign-in ('screen', ends by itself) and per key for another program ('key', until somebody takes it back). Only hashes are kept
create table session (
  customer_id text not null references customer, id text not null, login text not null, kind text not null check (kind in ('screen','key')), name text not null,
  token_sha bytea not null unique check (octet_length(token_sha) = 32), at timestamptz not null default now(), seen_at timestamptz, ends_at timestamptz, gone_at timestamptz,
  primary key (customer_id, id), foreign key (customer_id, login) references person (customer_id, login), check (kind = 'key' or ends_at is not null));

alter table project add column done_at timestamptz, add column gone_at timestamptz, add column gone_by text,
  add column summary text, add column words text not null default '';        -- what the list shows and what its search looks in, written with every result
alter table page drop constraint page_status_check;
alter table page add constraint page_status_check check (status in ('waiting','read','failed','aside','out'));      -- out: a person said that this page does not belong here

create table remark (
  customer_id text not null, id text not null, project_id text not null, line_id text, page_id text, text text not null check (length(trim(text)) between 1 and 4000), who text not null,
  at timestamptz not null default clock_timestamp(), primary key (customer_id, id), foreign key (customer_id, project_id) references project (customer_id, id));
create index on remark (customer_id, project_id, at);

do $$ declare t text; begin
  foreach t in array array['session','remark'] loop
    execute format('alter table milaan.%I enable row level security', t); execute format('alter table milaan.%I force row level security', t);
    execute format('create policy own_rows on milaan.%I using (customer_id = nullif(current_setting(''milaan.customer'', true), '''')) with check (customer_id = nullif(current_setting(''milaan.customer'', true), ''''))', t);
  end loop;
end $$;
create policy owner_all on session to milaan_owner using (true) with check (true);

drop function whoami(text); drop function whoami_token(bytea);
create function whoami(p_login text) returns table (customer_id text, login text, name text, role text, is_admin boolean, must_change boolean, session text, kind text)
  language sql stable security definer set search_path = milaan, pg_catalog as
  $$ select p.customer_id, p.login, p.name, p.role, p.is_admin, p.must_change, null::text, null::text from person p where p.login = p_login and p.active $$;
create function whoami_token(p_sha bytea) returns table (customer_id text, login text, name text, role text, is_admin boolean, must_change boolean, session text, kind text)
  language plpgsql volatile security definer set search_path = milaan, pg_catalog as $$
begin
  update session s set seen_at = now() where s.token_sha = p_sha and s.gone_at is null and (s.seen_at is null or s.seen_at < now() - interval '1 minute');
  return query select p.customer_id, p.login, p.name, p.role, p.is_admin, p.must_change, s.id, s.kind from session s join person p on p.customer_id = s.customer_id and p.login = s.login
    where s.token_sha = p_sha and s.gone_at is null and (s.ends_at is null or s.ends_at > now()) and p.active
    union all select p.customer_id, p.login, p.name, p.role, p.is_admin, p.must_change, null::text, null::text from person p where p.token_sha = p_sha and p.active;
end $$;
-- the hash to compare a typed password with. A made-up name gets no row; the server then takes just as long
create function password_of(p_login text) returns table (customer_id text, login text, password text) language sql stable security definer set search_path = milaan, pg_catalog as
  $$ select p.customer_id, p.login, p.password from person p where p.login = p_login and p.active and p.password is not null $$;
create function nobody_yet() returns boolean language sql stable security definer set search_path = milaan, pg_catalog as $$ select not exists (select 1 from person) $$;
-- the very first person of a new installation. Works once: as soon as there is anybody, it refuses
create policy owner_writes on person for insert to milaan_owner with check (true);
create policy owner_writes on customer for insert to milaan_owner with check (true);
create policy owner_writes on customer_setting for insert to milaan_owner with check (true);
create function first_person(p_customer text, p_office text, p_login text, p_name text, p_password text) returns void language plpgsql security definer set search_path = milaan, pg_catalog as $$
begin
  perform pg_advisory_xact_lock(720102);
  if exists (select 1 from person) then raise exception 'somebody is already here' using errcode = '23505'; end if;
  insert into customer (customer_id, name) values (p_customer, p_office);
  insert into customer_setting (customer_id, mode, auto_cap, auto_accept, why, who) values (p_customer, 'shadow', 0, true, 'first settings', p_login);
  insert into person (customer_id, login, name, role, is_admin, password) values (p_customer, p_login, p_name, 'engineer', true, p_password);
end $$;

-- For good: pages, readings, figures, answers and decisions of one bill go. Its sealed history stays, and so does the empty bill, so the history still has a name.
create or replace function refuse() returns trigger language plpgsql as $$ begin
  if tg_op = 'DELETE' and current_user = 'milaan_owner' and current_setting('milaan.purge', true) = 'yes' then return old; end if;
  raise exception '% is add-only', tg_table_name using errcode = '42501'; end $$;
create function purge_project(p_project text) returns void language plpgsql security definer set search_path = milaan, pg_catalog as $$
declare c text := nullif(current_setting('milaan.customer', true), ''); t text;
begin
  if c is null then raise exception 'no customer set' using errcode = '42501'; end if;
  if not exists (select 1 from project p where p.customer_id = c and p.id = p_project and p.gone_at is not null) then raise exception 'not in the bin' using errcode = '42501'; end if;
  perform set_config('milaan.purge', 'yes', true);
  delete from spot_answer a using spot_check s where s.customer_id = c and s.project_id = p_project and a.customer_id = c and a.check_id = s.id;
  foreach t in array array['spot_check','remark','notice','answer','decision','state','ref'] loop execute format('delete from milaan.%I where customer_id = $1 and project_id = $2', t) using c, p_project; end loop;
  delete from step_run r where r.customer_id = c and r.project_id = p_project and not (r.step = 'read' and exists (select 1 from page g where g.customer_id = c and g.project_id <> p_project and g.read_key = r.key));
  foreach t in array array['page','file','job'] loop execute format('delete from milaan.%I where customer_id = $1 and project_id = $2', t) using c, p_project; end loop;
  update project p set summary = null, words = '', state_no = 0, input_seq = 0, solved_seq = 0, answered_seq = 0, name = '(deleted)' where p.customer_id = c and p.id = p_project;
  perform set_config('milaan.purge', '', true);
end $$;

revoke all on function whoami(text), whoami_token(bytea), password_of(text), nobody_yet(), first_person(text, text, text, text, text), purge_project(text) from public;
grant execute on function whoami(text), whoami_token(bytea), password_of(text), nobody_yet(), first_person(text, text, text, text, text), purge_project(text) to milaan_app;
grant select (is_admin, active, must_change, at) on person to milaan_app;
grant insert (customer_id, login, name, role, is_admin, active, password, must_change) on person to milaan_app;
grant update (name, role, is_admin, active, password, must_change, token_sha) on person to milaan_app;
grant update (name) on customer to milaan_app;
grant select (customer_id, id, login, kind, name, at, seen_at, ends_at, gone_at) on session to milaan_app;
grant insert on session to milaan_app;
grant update (gone_at) on session to milaan_app;
grant select, insert on remark to milaan_app;
grant update (done_at, gone_at, gone_by, summary, words) on project to milaan_app;
grant update (image_sha, image_blob, original_blob, body) on page to milaan_app;
