TaraMid
=======

.. image:: https://github.com/taradix/taramid/actions/workflows/test.yml/badge.svg
   :target: https://github.com/taradix/taramid/actions/workflows/test.yml
   :alt: Test

Identity and access management.

Setup
-----

Copy ``.env.example`` to ``.env`` and fill in the values:

.. code-block:: text

    cp .env.example .env

Issue the first certificate, as described in `taracert
<https://github.com/taradix/taracert#first-certificate>`_.

Deploy:

.. code-block:: text

    make deploy

Backups
-------

`Borgmatic <https://torsion.org/borgmatic/>`_ backs up the Keycloak and
taramid databases.

It backs up before every upgrade, before Keycloak and the API migrate their
databases, and every night at ``BORGMATIC_HOUR`` (01:00 by default) in ``TZ``,
to the ``borgmatic-repository`` volume and, in production, to two other hosts.
It keeps archives for 7 days, 4 weeks and 6 months. They're encrypted with
``BORG_PASSPHRASE``, so keep a copy of it, and of ``.env``, somewhere safe.

To restore both databases, run this, then restart keycloak and the api:

.. code-block:: text

    docker compose exec borgmatic borgmatic restore --archive latest


Contributing
------------

See `how to contribute <https://github.com/taradix/.github/blob/main/docs/CONTRIBUTING.md>`_.
