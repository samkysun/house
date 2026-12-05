-- ============================================================
-- 房屋出租管理：Supabase → SQL Editor → 整段粘贴执行一次
-- 项目：https://cikdvnuagdmvlyziatfs.supabase.co
-- ============================================================
create table if not exists hr_rooms (
  id text primary key,
  name text,
  area numeric,
  rent numeric,
  status text,
  addr text
);

create table if not exists hr_tenants (
  id text primary key,
  name text,
  phone text,
  idno text,
  note text
);

create table if not exists hr_leases (
  id text primary key,
  room_id text,
  tenant_id text,
  start date,
  "end" date,
  rent numeric,
  deposit numeric,
  active boolean
);

create table if not exists hr_payments (
  id text primary key,
  lease_id text,
  room_id text,
  month text,
  kind text,
  amount numeric,
  status text,
  paid_at text
);

create table if not exists hr_expenses (
  id text primary key,
  month text,
  item text,
  amount numeric,
  note text
);

-- 单用户使用：开放 anon 读写（仅自己用的项目）
alter table hr_rooms    disable row level security;
alter table hr_tenants  disable row level security;
alter table hr_leases   disable row level security;
alter table hr_payments disable row level security;
alter table hr_expenses disable row level security;

-- 用户表（注册/登录/改密码）
create table if not exists hr_users (
  id text primary key,
  username text unique,
  pwd text,
  role text,
  active boolean,
  created_at text
);
alter table hr_users disable row level security;

-- ===== 授权给 anon / authenticated（否则会报 permission denied）=====
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on
  public.hr_users, public.hr_rooms, public.hr_tenants,
  public.hr_leases, public.hr_payments, public.hr_expenses
  to anon, authenticated;
