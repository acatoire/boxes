Miniature artwork guide
=======================

This guide is for artists who draw characters and pets for the
*MiniatureWorkshop* generator. It explains the **technical lines** an svg file
must carry so the generator can resize the drawing to a game scale and build
the tab that plugs the miniature into its base.

A file without technical lines still works: it keeps its own size and whatever
tab is drawn in it. Nothing is resized and the slot in the base has a fixed
length.

What the generator does with your drawing
-----------------------------------------

1. It reads the **scale line** to learn how many millimeters one meter measures
   in your drawing, and resizes the drawing to the game scale the user picked.
2. It reads the **ground line** to learn where the miniature stands, and closes
   the outline there with a tab one material thickness deep.
3. It cuts a slot of the same width in the base.
4. It removes the technical lines from the result. They are never cut or
   engraved; the *Show technical lines* option draws them for checking.

The tab has a standard width per game scale, so that at one scale every
miniature fits every base: 35 % of the scale, rounded to half a millimeter.
It hangs from the middle of the ground line.

=====  =========  ============================  ======
Scale  Character  Large creature (base 50 mm+)  Pet
=====  =========  ============================  ======
15 mm  5 mm       10 mm                         2.5 mm
25 mm  9 mm       18 mm                         4.5 mm
28 mm  10 mm      20 mm                         5 mm
32 mm  11 mm      22 mm                         5.5 mm
54 mm  19 mm      38 mm                         9.5 mm
75 mm  26 mm      52 mm                         13 mm
=====  =========  ============================  ======

The tab only gets narrower when the base cannot carry it (more than 60 % of
the diameter for a character alone, 50 % with pets, 35 % for a pet). If the
ground line is longer than the base can carry (90 % of the diameter for a
character, 45 % for a pet), the base is drawn in the error color, violet
``#8000ff``, instead of its own: pick a larger base.

With *Base auto size*, the generator picks the base itself: the standard size
closest to the height of the miniature (a 28 mm human, about 36 mm tall, gets
a 32 mm base), never one too small for its feet or for the slots of its pets.

Technical lines
---------------

A technical line is a straight stroke with one **exact** color. The five
oranges look alike on purpose; only the value tells them apart.

================  ===========  =====================================================
Line              Color        Meaning
================  ===========  =====================================================
Ground            ``#ff8000``  Where the miniature stands; the tab hangs from it
Scale, 10 cm      ``#ff8a00``  This line is 10 cm long in the world of the drawing
Scale, 50 cm      ``#ff9400``  This line is 50 cm long in the world of the drawing
Scale, 1 m        ``#ff9e00``  This line is 1 m long in the world of the drawing
Scale, 2 m        ``#ffa800``  This line is 2 m long in the world of the drawing
================  ===========  =====================================================

Rules:

* **One ground line and one scale line per file.** Use the scale line that
  suits the subject: 10 cm for a rat, 2 m for an ogre. They all give the same
  result; a line close to the subject's size is simply easier to draw
  accurately.
* **The ground line is horizontal**, at the height where the feet touch the
  ground. Everything drawn under it is cut off, and the generator closes the
  outline there with the tab. So either leave the outline open along the line,
  or draw the line across an existing tab: the old tab goes. The tab hangs
  from the middle of what stands on the line, between the leftmost and the
  rightmost point of the drawing that reaches it.
* **The scale line is vertical.** Put it next to the subject; where it sits and
  how far it sticks out of the drawing does not matter.
* **Stroke, not fill.** Set the color as the stroke of the line and type the
  hex value; do not pick it by eye.
* A drawing may be any size on the page. Only the ratio between the subject and
  its scale line counts.
* Pets follow exactly the same rules as characters.
* A base carries no technical line. Its slots are placed automatically.

Everything else in the file keeps the usual laser colors: red ``#ff0000`` for
the outer cut, magenta ``#ff00ff`` for inner cuts, blue ``#0000ff`` for
etching.

Some tools change colors when they save a file. If a tool turns ``#ff8000``
into a neighbouring value, the line is no longer read as a technical line.
Check every file before you deliver it (see `Checking a file`_).

Examples
--------

One example per scale line. Each is a valid source file you can open and copy
from.

.. figure:: miniature/example-giant-rat-10cm.svg
   :width: 30%

   Giant rat, 0.5 m tall, with a **10 cm** line (``#ff8a00``).
   The line is a fifth of the subject's height.

.. figure:: miniature/example-dwarf-50cm.svg
   :width: 30%

   Dwarf, 1.3 m tall, with a **50 cm** line (``#ff9400``).

.. figure:: miniature/example-human-1m.svg
   :width: 30%

   Human, 1.75 m tall, with a **1 m** line (``#ff9e00``).
   The line reaches a little above the belt.

.. figure:: miniature/example-ogre-2m.svg
   :width: 30%

   Ogre, 2.6 m tall, with a **2 m** line (``#ffa800``).

At the 28 mm scale these come out 8.6 mm, 22 mm, 30 mm and 45 mm tall: each
keeps its true size next to the others, whatever size it was drawn at.

Game scales
-----------

A miniature scale such as "28 mm" is the height of a standing human, measured
from the sole of the foot **to the eyes**, not to the top of the head. That is
the most common convention, but publishers do not all measure alike and none
of the games below publishes an official figure, so treat a scale as a family
of sizes rather than an exact ratio.

* **Warhammer 40,000 and Age of Sigmar**: "28 mm heroic" for older miniatures
  (about 1:56), closer to 32 mm for recent ones.
* **Dungeons & Dragons**: the grid rule "1 inch = 5 feet" gives 1:60;
  miniatures sold for the game are labelled 28 mm.
* **HeroQuest**: about 28 mm for the 1989 edition; the 2021 edition is
  described as compatible with it.

The generator stores a scale as millimeters per meter, computed for a human
1.75 m tall with eyes at 1.63 m: ``millimeters per meter = scale / 1.63``.
These values are our own calculation from that convention.

======  =================  ==================  ======================================
Scale   Millimeters per m  Human 1.75 m tall   Games
======  =================  ==================  ======================================
15 mm   9.2                16 mm               Historical wargames
25 mm   15.3               27 mm               Older miniatures
28 mm   17.2               30 mm               D&D, HeroQuest, classic Warhammer
32 mm   19.6               34 mm               Recent Warhammer
54 mm   33.1               58 mm               Display figures
75 mm   46.0               80 mm               Display figures
======  =================  ==================  ======================================

You never draw the eye height. It only converts the name of a scale into
millimeters per meter, once, in the generator. You draw a real length (10 cm,
50 cm, 1 m or 2 m) in the world of your drawing, so a dwarf stays shorter than
a human and a dragon stays larger.

References:

* `Warhammer Scale Guide (Warhammer Guild) <https://warhammerguild.com/guides/warhammer-scale-guide/>`_
* `What scale are Warhammer 40k miniatures (Spikey Bits) <https://spikeybits.com/what-scale-are-warhammer-40k-miniatures-on-the-tabletop/>`_
* `Scales terminology (Bolter and Chainsword) <https://bolterandchainsword.com/topic/385516-scales-terminology/>`_
* `Figure scale (Wikipedia) <https://www.wikipedia.com/wiki/Figure_scale>`_
* `What size are DND miniatures (SelfCAD) <https://www.selfcad.com/blog/what-size-are-dnd-miniatures>`_
* `Miniature scales explained (Aus Miniatures) <https://www.ausminiatures.com.au/miniature-scales-explained-28mm-vs-32mm-vs-75mm-and-what-to-buy/>`_
* `HeroQuest 2021 review (FauxHammer) <https://www.fauxhammer.com/reviews/heroquest-2021-review-for-miniature-painters>`_

Base sizes per game are listed in
``boxes/generators/miniature/artists/lofi-layers/base/README.md``.

Adding the lines with the web page
----------------------------------

The *Miniature lines* page of the web interface (menu, or ``/miniaturelines``)
adds both lines without a drawing tool. The file stays in your browser.

1. Open the svg file, or pick artwork of the Miniature Workshop in the list.
   A check mark shows the files that already have their lines, a filter
   lists only those with or without lines, and *Next without lines* opens the
   next one that has none.
2. Drag the solid orange line to where the miniature meets its base: the tab
   hangs from it. The small ticks at its ends show where it stops and can be
   dragged sideways; the height is what counts.
3. Drag the dotted line under the feet and the dashed line to the top of the
   head. They start on the drawing itself, inside the margin of the cut
   outline. The real height is measured between these two lines, so a subject
   that flies or stands on something keeps its true size.
4. Type the real height of the subject in meters, or choose it in the
   catalogue of typical heights: the drop-down under the field and the guide
   on the side list the same subjects (fantasy species, monsters, science
   fiction). The page draws the scale line that suits it (or the one you
   choose) with the right length, writes that length next to it, and tells how
   tall the miniature will be at the 28 mm scale.
5. Download the svg and put it in the folder of its artist,
   ``boxes/generators/miniature/artists/<artist>/`` (``character`` or ``pet``). Chrome and Edge ask where to save it: pick the
   original file to replace it. Other browsers download it under the same
   name, and add ``(1)`` when a file of that name is already there.

A file made this way can be opened again in the page to adjust its lines.

Adding the lines in Inkscape
----------------------------

1. Open the drawing.
2. With the pen tool, draw a straight horizontal line where the feet meet the
   ground (hold :kbd:`Ctrl` to keep it level), above the tab if the drawing
   has one. In *Fill and Stroke*, set no fill and
   a flat stroke color, and type ``ff8000ff`` in the RGBA field.
3. Decide what real size the subject has and choose a scale line. Draw a
   vertical line of the matching length next to the subject: for a human
   1.75 m tall drawn 50 mm high, the 1 m line is 50 / 1.75 = 28.6 mm long.
   Type its color (``ff9e00ff`` for 1 m).
4. Save as plain svg in the right folder of
   ``boxes/generators/miniature/artists/<artist>/`` (``character`` or ``pet``).

Checking a file
---------------

Run the scanner over the folder::

    python -m boxes.generators.miniature.svgscan boxes/generators/miniature/artists/<artist>

It writes ``scan.md`` in that folder, then offers to correct laser colors that
are slightly off (answer ``q`` to skip). The report has two tables:

* **Colors**: every color of every file. A technical line reads
  ``OK technical line``. An orange that is close to a technical color without
  being exact is flagged ``WARNING close to ... but not exact``.
* **Technical lines**: per file, ``OK`` or what is wrong: no ground line, no
  scale line, more than one of either, a ground line that is not horizontal or
  a scale line that is not vertical (more than 1 degree off).

Then open the generator, pick the file and turn on *Show technical lines* to
see the lines over the result.

Names of the artwork
--------------------

Each artwork folder has a ``names.json`` dictionary giving the English name
of every file, shown in the drop-downs and in the caption instead of the file
name::

    {"dwarf-cleric": "Dwarf Cleric", "forset-druid": "Forest Druid"}

After adding a file, run ``python scripts/resource_names.py``: it adds the new
file with a name guessed from the file name. Correct that name by hand if
needed. The English names are then translated like every other text of the
application (``po/*.po``, see the translation workflow).

Artists
-------

The drawings are grouped by artist, one folder each::

    boxes/generators/miniature/artists/<artist>/
        artist.json
        character/   pet/   base/   deco/

The web page first asks for the artist, showing a random patchwork of their
characters and pets, then lists only that artist's drawings. In links and
saved files a drawing is named ``<artist>/<file name>``, such as
``lofi-layers/dwarf-cleric``; a file name alone still works and picks the
first artist that has it.

``artist.json`` holds the profile shown by the *Artist profile* button::

    {
      "name": "LoFi Layers",
      "bio": "One or two sentences about the artist, in English.",
      "license": "What the drawings may be used for.",
      "links": {"Patreon": "https://www.patreon.com/LoFi_Layers"},
      "test": false
    }

``bio`` and ``license`` are translated like the names. Only ``https://``
links are shown. An artist with ``"test": true`` (the wireframe drawings of
``artists/test``) is listed last and its drawings are never picked at random.

To add an artist: create the folder and its ``artist.json``, put the drawings
in the subfolders, run ``python scripts/resource_names.py``, then update the
translations. Check first that the artist agrees to their drawings being
shipped with Boxes.py and generated online, and write the terms in
``license``.

Current artists:

* **LoFi Layers** (``lofi-layers``) – the *Tiny Tavern Heroes* series:
  `MakerWorld <https://makerworld.com/en/@LoFi_Layers>`_,
  `Patreon <https://www.patreon.com/LoFi_Layers>`_,
  `Buy Me a Coffee <https://www.buymeacoffee.com/keithshann1>`_.
* **Test** (``test``) – wireframe drawings carrying every technical line.
