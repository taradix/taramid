# The stock image's pg_dump 18 can't dump Postgres 19, and Alpine 3.24 has no
# postgresql19-client, so its image gets the client of the server's image, on
# the same Alpine, with libldap, the one library libpq needs that it lacks.
FROM postgres:19-alpine AS postgres

FROM ghcr.io/borgmatic-collective/borgmatic:2.2.3@sha256:706e759901ffe740e374ebc5d5cc9fcb6629e63b56cc845ad88097c45e00ee1e
RUN apk add --no-cache libldap
COPY --from=postgres /usr/local/bin/pg_dump /usr/local/bin/pg_restore /usr/local/bin/psql /usr/local/bin/
COPY --from=postgres /usr/local/lib/libpq.so.5* /usr/local/lib/
