About Boxes.py
==============

+----------------------------------------------+----------------------------------------------+----------------------------------------------+----------------------------------------------+----------------------------------------------+
| |NotesHolder|                                | |OttoBody|                                   | |PaintStorage|                               | |ShutterBox|                                 | |TwoPiece|                                   |
+----------------------------------------------+----------------------------------------------+----------------------------------------------+----------------------------------------------+----------------------------------------------+

* Boxes.py is an online box generator

  * https://boxes.hackerspace-bamberg.de/

* Boxes.py is an Inkscape plug-in
* Boxes.py is library to write your own
* Boxes.py is free software licensed under GPL v3+
* Boxes.py is written in Python and runs with Python 3

Boxes.py comes with a growing set of ready-to-use, fully parametrized
generators. See https://florianfesti.github.io/boxes/html/generators.html for the full list.

+----------------------------------------------+----------------------------------------------+----------------------------------------------+
| |AngledBox|                                  | |FlexBox2|                                   | |HingeBox|                                   |
+----------------------------------------------+----------------------------------------------+----------------------------------------------+

Features
--------

Boxes.py generates SVG images that can be viewed directly in a web browser but also
postscript and - with pstoedit as external helper - other vector formats
including dxf, plt (aka hpgl) and gcode.

Of course the library and the generators allow selecting the "thickness"
of the material used and automatically adjusts lengths and width of
joining fingers and other elements.

The "burn" parameter compensates for the material removed by the laser. This
allows fine tuning the gaps between joins up to the point where plywood
can be press fitted even without any glue.

Finger Joints are the work horse of the library. They allow 90° edges
and T connections. Their size is scaled up with the material
"thickness" to maintain the same appearance. The library also allows
putting holes and slots for screws (bed bolts) into finger joints,
although this is currently not supported for the included generators.

Dovetail joints can be used to join pieces in the same plane.

Flex cuts allows bending and stretching the material in one direction. This
is used for rounded edges and living hinges.

+----------------------------------------------+----------------------------------------------+----------------------------------------------+
| |TypeTray|                                   | |BinTray|                                    | |DisplayShelf|                               |
+----------------------------------------------+----------------------------------------------+----------------------------------------------+
| |AgricolaInsert|                             | |HeartBox|                                   | |Atreus21|                                   |
+----------------------------------------------+----------------------------------------------+----------------------------------------------+

Touch / Tablet Interface
------------------------

The web interface is optimised for large touch screens (10–13" tablets,
workshop displays) and works as well with a mouse.  It is served at the root
of the server::

    python -m boxes.scripts.boxesserver --port 8000

On Windows, ``boxes.exe`` runs it without installing Python: download
``boxes-windows.zip`` from the releases (or run the *Windows executable* workflow),
extract it and start ``boxes\boxes.exe`` (see
``documentation/src/install/windows.rst``).

**Features**

- Category sidebar and generator card grid with thumbnail, name and short description
- Sticky action bar: *Generate / Download / Save URL / QR Code*
- Side-by-side form + live SVG preview panel
- 48 px minimum tap targets on all controls
- Colors, machine, themes and shop configuration pages
- Supports ``?language=`` and all existing colour-override parameters

**Shop mode**

A shop is a preset for a kiosk or a reseller: ``/shop/<id>`` (or ``?shop=<id>``)
selects ``static/shops/<id>.json`` (listed in ``static/shops/index.json``), which
applies its theme, machine and color settings, shows only its generators and
hides the configuration entries of the menus (Colors, Machine, Selection, Hide
Configuration, shop selector). ``?shop=`` with an empty value leaves the shop.
Ten quick clicks on the *Language:* label show the hidden entries again.

This is an ergonomic simplification, **not access control**: the choice is
stored in the visitor's browser (``localStorage``), and ``/colors``,
``/machine``, ``/categories`` and ``/hideconfig`` stay reachable by their
address. These pages only change settings kept in that browser, never on the
server. To really block them on a public instance, deny these paths in the
reverse proxy in front of ``boxesserver``.

**Source layout**

===========================================  ============================
``boxes/scripts/boxesserver.py``             WSGI dispatcher (routing)
``boxes/scripts/pages/*.py``                 One HTML mixin per page
``static/<page>.css`` / ``static/*.js``      Per-page styles and behaviour
``static/theme/``, ``static/shops/``         Themes and shop presets (JSON)
===========================================  ============================

Documentation
-------------

Boxes.py comes with Sphinx based documentation for usage, installation
and development.

The rendered version can be viewed at <https://florianfesti.github.io/boxes/html/index.html>.

.. Images of the tables above, stored next to each generator.

.. |NotesHolder| image:: boxes/generators/boxes/notesholder/notesholder.jpg
.. |OttoBody| image:: boxes/generators/electronic/ottobody/ottobody.jpg
.. |PaintStorage| image:: boxes/generators/shelves/paintbox/paintbox.jpg
.. |ShutterBox| image:: boxes/generators/flex/shutterbox/shutterbox.jpg
.. |TwoPiece| image:: boxes/generators/boxes/two_piece/two_piece.jpg
.. |AngledBox| image:: boxes/generators/boxes/angledbox/angledbox.jpg
.. |FlexBox2| image:: boxes/generators/flex/flexbox2/flexbox2.jpg
.. |HingeBox| image:: boxes/generators/boxes/hingebox/hingebox.jpg
.. |TypeTray| image:: boxes/generators/tray/typetray/typetray.jpg
.. |BinTray| image:: boxes/generators/shelves/bintray/bintray.jpg
.. |DisplayShelf| image:: boxes/generators/shelves/displayshelf/displayshelf.jpg
.. |AgricolaInsert| image:: boxes/generators/game/agricolainsert/agricolainsert.jpg
.. |HeartBox| image:: boxes/generators/flex/heart/heart.jpg
.. |Atreus21| image:: boxes/generators/electronic/atreus21/atreus21.jpg
