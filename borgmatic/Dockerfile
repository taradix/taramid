# The stock image's pg_dump 18 can't dump Postgres 19, and Alpine 3.24 has no
# postgresql19-client, so its image gets the client of the server's image, on
# the same Alpine, with libldap, the one library libpq needs that it lacks.
FROM postgres:19-alpine AS postgres

FROM ghcr.io/borgmatic-collective/borgmatic:2.2.2@sha256:66da4e0545e884feb48aea663326be6b64eeebe76714449a633796d06904e95b
RUN apk add --no-cache libldap
COPY --from=postgres /usr/local/bin/pg_dump /usr/local/bin/pg_restore /usr/local/bin/psql /usr/local/bin/
COPY --from=postgres /usr/local/lib/libpq.so.5* /usr/local/lib/
