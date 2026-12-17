create table users (id serial primary key, email text unique not null, password_hash text not null);
create table tasks (id serial primary key, owner_id int references users(id), title text not null, done boolean default false, due_at timestamptz);
