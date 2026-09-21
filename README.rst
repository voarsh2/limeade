Limeade
=======

.. image:: https://github.com/CFSworks/limeade/blob/master/.github/readme/logo.png?raw=true
   :align: center

.. pypi section follows

::

    pip install limeade


Live module editing and development enhancement supporting hot reloading for
Python 3.11+.

|Tests| |PyPI| |PyPI Downloads|

Usage
-----

Equip your app with the ability to call ``limeade.refresh()`` on
command (e.g. via hotkey) and invoke after making edits to your source files!

.. image:: https://github.com/CFSworks/limeade/blob/master/.github/readme/demo.gif?raw=true

Development
-----------

Run the test suite with ``python -m pytest``.

Features
--------

- **Speeds up development**: Don't restart your app, refresh your Python code!
- **Automatic**: Just call to ``limeade.refresh()``; Limeade does the rest!
- **Thorough**: Updates your classes/functions even if instantiated/referenced!
- **Object reuse**: Mutable objects are modified in-place; doesn't break **is**!
- **Good source of vitamin A**

Caveats
-------

Limeade is still experimental. I would be deeply appreciative if you could use
it and find ways in which it breaks!

The API is not yet stable. I will keep ``limeade.refresh()`` working, but
that is the extent of the public API for the time being.

Known limitations:

- **Closures**: Arbitrary closure functions are not mutated in place.
  Module-level closures are replaced in their module, while existing external
  references keep the old function. Existing class methods whose only closure
  cell is ``__class__`` (the usual zero-argument ``super()`` case) can update;
  newly added closure methods are skipped during in-place mutation; use
  ``mutate=False`` or restart to install them.
- **Metaclasses**: Classes using custom metaclasses are recreated instead of
  mutated in place; existing instances keep the old class.
- **Threads**: Refresh only from a quiescent point. Other threads may observe
  inconsistent state while modules and classes are being updated.
- **Changes to __init__ functions**: While the ``__init__`` change is handled
  normally just like any other function, a common pitfall to watch for is that
  the ``__init__`` function only runs when an instance is first created - as
  so, if any code added in the refresh depends on extra code added to
  ``__init__``, it may fail for classes which are already instantiated. An
  automatic update facility may be added in the future.
- **Rollback**: Refresh is not transactional. If import or mutation fails,
  restart the process rather than relying on a partial refresh.
- **Changes in __slots__**: Classes with slot declarations are recreated;
  existing instances retain the old layout.

Some things which it may handle in the future:

- **Renaming functions/classes**: Currently, old and new definitions are matched
  via the qualified name. Heuristics can be used to match definitions when they
  are under different names, but this is not yet done.
- **Broader closure migration**: Only the ``__class__`` closure used by the
  usual zero-argument ``super()`` case is updated in place. Other closure cells
  need an explicit compatibility check and state-migration policy.
- **Automatic rollback**: In case of refresh/mutate failure, it would be great
  to rollback everything to the state it was in before, so that the running app
  isn't left in a half-updated state.

For now, treat these as deliberate fail-safe boundaries rather than missing
guards: refresh at a quiescent point, use ``mutate=False`` or restart for
structural changes, and do not rely on rollback after a failed refresh.

Comparison
----------

The idea of merely reloading modules in Python is not a new one. What sets
Limeade apart is that it attempts to update extant classes (and their
instances) and functions. Here are some other approaches and how Limeade
differs:

- **importlib.reload()**: This simply re-executes the module in the same module
  namespace. The definitions of classes and functions are overwritten, but the
  classes and functions themselves are not updated. Because the module
  namespace is reused, a reload can be detected by first checking if certain
  names already exist. Note that Limeade uses the ``importlib.reload()`` call
  itself, so the same namespace reuse occurs at the module level.

- **IPython's autoreload extension**: This is a much more similar approach to
  Limeade from a theoretical standpoint. There are practical differences,
  however: The autoreload extension contains imports that pull in IPython,
  while Limeade is intended to function standalone. IPython is intended for
  interactive use, while Limeade may be useful in hotpatching daemons and other
  long-running standalone Python programs. Limeade also aspires to integrate
  well with custom loaders and user logic.

License
-------

All code licensed under 3-clause BSD.

Logo licensed under CC-BY-SA 4.0 with attribution to Elizabeth Reedy.

.. |Tests| image:: https://github.com/CFSworks/limeade/actions/workflows/tests.yml/badge.svg
   :alt: Tests
.. |PyPI| image:: https://img.shields.io/pypi/v/limeade
   :alt: PyPI
.. |PyPI Downloads| image:: https://img.shields.io/pypi/dm/limeade
   :alt: PyPI - Downloads
