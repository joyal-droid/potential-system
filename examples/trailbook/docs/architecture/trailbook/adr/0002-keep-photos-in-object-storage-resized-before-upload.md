# ADR-0002: Keep photos in object storage, resized before upload

- Status: Accepted
- Date: 2026-12-18

## Context

The estimate shows that photos are the only thing that grows: about 2.19 GB in the first year at 0.3 MB a photo, and far more at full phone resolution. The backend's free plan includes 1 GB of file storage. Object storage from the static host's provider includes 10 GB free and does not charge for downloads.

## Decision

We will shrink each photo in the browser to about 0.3 MB, upload it directly to object storage through a short-lived signed address issued by one small function, and keep one row per photo in the database.

## Options considered

| Option | For | Against |
|---|---|---|
| Object storage with browser resizing and signed uploads | Fits the free allowance for three to four years; the phone uploads directly, so no server handles large files | One extra small function; originals are not kept |
| The backend's bundled file storage | One fewer piece | 1 GB is full in about five months |
| Photos in the database | Simplest to code | Fills the 500 MB database in weeks and slows every backup |
| Keep full-resolution originals | Best quality | About ten times the storage; needs server-side thumbnails |

## Consequences

- The storage key never reaches a phone; the function hands out one upload address at a time to signed-in members.
- A photo row can briefly be missing for an uploaded file; the weekly job removes such orphans.
- Deleted photos are kept for 30 days before the file is removed, so mistakes can be undone.

## Revisit when

Storage passes 8 GB, or members want original-quality photos kept.
