# Looking after Milaan

## Every day

```bash
./milaan.sh status      # what runs, how much waits, when the last backup was
./milaan.sh check       # looks at everything it needs and says what to do
./milaan.sh logs        # what the programs say. With a name only one: api worker patram helpers web postgres
```

An administrator sees the same in the browser under **Settings, This machine**. For your own monitoring there is `/api/health`: `can_read` is true while papers can be read, `waiting_seconds` is the age of the oldest page that waits.

## Backups

```bash
./milaan.sh backup              # one file in backups/, with the database, every paper and the seals of the history
./milaan.sh nightly             # one every night at 2:15, the last 14 are kept
```

The file holds everything your office gave to Milaan, so keep it like the papers themselves, and keep a copy on another machine. The models are not in it; they can be fetched again. Nor are the passwords in `.env`: a new installation makes its own.

```bash
./milaan.sh restore backups/milaan-2026-12-25-021500.tar
```

works on the same machine and on a new one after `./milaan.sh setup`. It checks the file, makes a copy of what is there now, puts the backup in, and then compares every paper with its hash and the history with its seals. If something fails on the way, what was there before stays.

## Is everything still there?

```bash
./milaan.sh verify
```

- **Papers:** each paper and each picture of a page is named after the hash of its content. One changed byte is found.
- **History:** each entry holds the hash of the one before it, and the last one is also written to a file outside the database. A line that was changed, taken out or cut off at the end is found.
- **Models:** each file is compared with [`deploy/weights.lock`](../deploy/weights.lock).

The seals lie on the same machine as the database. They prove something against the person who runs that machine only if you copy them to a place that person can't write to. They are in every backup.

## Update

```bash
./milaan.sh update
```

makes a backup, fetches the new version, starts it and verifies it. The [changelog](../CHANGELOG.md) says what is new. If the new version does not start, the last line tells you how to go back.

Bills that are being read during an update are not lost: pages that are done stay, the others are read again. A bill that was checked before keeps its result until something on it changes, such as a paper, an answer or an item. Then it is checked with the new rules, and the history says so.

## People

**Settings, People.** Two kinds of work, and one right on top of them:

| | reads papers, answers questions | approves and holds | adds people, changes the office |
|---|---|---|---|
| Reads the papers | yes | | |
| Decides about money | yes | yes | |
| Administrator (on top of one of the two) | | | yes |

A new person gets a first password from you and has to choose their own when they first sign in. If somebody forgot theirs, an administrator gives them a new first password. If the only administrator forgot theirs: `./milaan.sh password NAME`.

When somebody types a figure that the ink does not seem to allow, it counts only after a second person, or an engineer, has read the same place.

## Let others in

After the setup only the machine itself can open Milaan.

**With a name of its own and a certificate** (the machine can be reached from the internet, and the name points to it). In `.env`:

```
WEB_SITE=milaan.example.org
WEB_TLS=
WEB_BIND=0.0.0.0
WEB_PORT=443
WEB_INSIDE=443
MILAAN_PUBLIC_URL=https://milaan.example.org
```

then `./milaan.sh start`. The certificate is fetched from Let's Encrypt and renewed by itself.

**With a name only your office knows.** The same lines, but `WEB_TLS=local_certs`. Milaan then makes its own certificate. A browser warns until the root certificate is installed on the computers of the office; `docker compose cp web:/data/caddy/pki/authorities/local/root.crt .` copies it out.

**Inside the office network, behind a proxy you already have.** Leave the lines above out, let your proxy speak https to the outside and send everything to port 8080 of this machine.

**Not** recommended: opening port 8080 to a network without https. Passwords and bills would go over the wire unprotected, and `./milaan.sh check` says so.

## What leaves the machine

Nothing, after the models have been fetched. The programs sit in networks without a way out; only the web server has a port. Milaan asks no other service and reports nothing home.

## Approving without a person

It starts switched off. Under **Settings, Office and payments** an administrator can allow Milaan to approve lines that pass every check, up to a limit for a whole bill. Compare its answers with those of your engineers for a few weeks first. From one page in ten, one accepted figure is still given to two people under **Double-check it**. When too many of those turn out wrong, approving switches itself off again.

## Several offices on one machine

Each office only sees its own bills; the database itself keeps them apart, not only the program. A further one is made on the command line, with its first administrator:

```bash
./milaan.sh office "Ward 14" "Asha Rao" asha
```

It prints a first password. Asha chooses an own one at the first sign-in and adds the others under **People**. Names to sign in with are unique on the whole machine.

If a [watched folder](CONFIGURATION.md) is in use, say in `.env` whose bills arrive there (`INBOX_OFFICE=ward-14`). Until then nothing is taken from it: papers never land in an office somebody guessed.

## On AWS, in your own account

[`deploy/aws`](../deploy/aws) describes the same with a database service, encrypted storage and a graphics machine that switches itself off when there is nothing to read. **It is a draft: it passes `terraform validate`, but nothing has been built from it yet.** What we did run on AWS is `./milaan.sh setup` on single machines.
