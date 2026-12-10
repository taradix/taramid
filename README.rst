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
