# Ground rules

These keep the map legal, polite and trusted. Read them before adding a source or a collector.

## Collecting

1. Use official APIs and open data feeds. Never collect from a website's pages when the owner has not offered a feed.
2. Never work around a block, bot check, login or rate limit. If a source says no, stop and ask the owner.
3. Identify the project in every request (the `HSM_CONTACT` email in the User-Agent) and wait at least a second between requests.
4. Record where each row came from (`provider_id`) and when its licence was read (`licence_accessed_date`).

## Publishing on the map

1. Link by default. Each pin links to the scan where it is published. Linking does not copy the work, so the scan's licence conditions do not come into play.
2. Do not copy scan files, thumbnails, screenshots or descriptions. Write our own short description, or none.
3. Embed only with the host's own viewer and only where the host's terms allow it (Sketchfab allows its unaltered viewer).
4. Host a copy only when the licence allows it, or the owner has given written permission. Record the permission reference in `notes` as `permission:<ref>`; `build.py` refuses a hosted copy of a non-open licence without one. Permission records live in the private repository.
5. Show the credit and licence beside every link, exactly as the source asks.
6. Credit every source of the map itself, and keep the OpenStreetMap credit visible.

## Non-commercial

The map is free, independent and non-commercial: no adverts, sponsorship, paid tiers or charges, including cost recovery. Much of the data is CC BY-NC, and this keeps any future hosted copies inside those terms.

## Sensitive sites

Some places are vulnerable to looting, damage or intrusion. Set `location_precision` on the site to `generalised` (rounded to about 10 km) or `hidden` (left off the map). Follow the source: if a publisher has withheld or blurred a location, do the same.

## Corrections and removal

Anyone can ask for a correction or removal through the contact route on the site. Act on removal requests from rights holders promptly, without argument.
