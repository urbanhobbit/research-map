# Changelog

The version number is in `build.py` (`VERSION`) and on the first line of the `research-map.js` it writes.
A bug fix raises the last number (1.0.1), a new feature or option the middle one (1.1.0), and a change
that needs edits to your `papers.yaml` or `themes.yaml` the first one (2.0.0).

## 1.3.1 (2026-12-25)

- `layout: partition`: the papers not linked to the one you point at fade instead of vanishing, and the linked ones keep their colors.
- `layout: partition`: the map takes less room: 820 by 410 pixels for the 21 example papers, down from 1080 by 588 on a wide screen, and a quarter shorter on a phone. It still grows with the number of papers.

## 1.3.0 (2026-12-25)

- `links: links.yaml` in `themes.yaml`: the links come from a file you write, each with its reason, instead of from shared words. A paper's card then lists its linked papers and what connects them. The README has a request that lets an AI assistant draft the file from your full papers and research statement. (Letting an AI read the research statement to find links is Jonathan Libgober's idea.) A map without the setting draws as before.

## 1.2.0 (2026-12-25)

Two options built on Jonathan Libgober's map of his papers, used with his permission. Both are off unless you turn them on; a map without it draws as before.

- `layout: partition` in `themes.yaml`: the papers fill one oval, a cell each, with the paper's name in its cell. Optional settings: `strand:` on themes, and `short_venue:`, `start:` and `status: revise` on papers.
- `open: themes` in `themes.yaml`, with `layout: partition`: the map starts from the themes, and a click opens one theme's papers. It suits a long list of papers. `sketch:` in `papers.yaml` puts a small drawing of the paper's idea above its name there.

## 1.1.0 (2026-12-20)

Two options from Tiago Ventura's version of the map. Both are off unless you turn them on; a map without them draws as before.

- `layout: network` in `themes.yaml`: each theme is a hub with its name inside, and each paper hangs from its hub on a line, with a few words under its dot (`label:` in `papers.yaml`). A paper listed under `also:` of a second theme sits between the two hubs; click it, or a hub, to see a dotted line to the other theme.
- `where:` in `themes.yaml`, with `where:` on papers in `papers.yaml`: buttons above the map light up the papers set in one place.

## 1.0.0 (2026-12-17)

The first numbered version: everything the template did up to now.

- A map of your papers: a bubble per theme, a dot per paper (filled: published; hollow: working paper), and links between related papers.
- Point at a dot for its title and links; click it for a card with the abstract; click a bubble or theme name to show one theme.
- Map and Timeline views; phones and narrow columns get the map turned on its side.
- Options: overlapping circles (`layout: overlap`), map and timeline side by side (`timeline: beside`), and working-paper years (`posted:`).
- The card can be dragged aside, with the mouse or a finger.
- Drag a dot, or a bubble's empty space, to move it around; it glides back when you let go.
- Touch screens: tap a dot for its card; hold a finger on the map and slide it to point at dots; hold a finger on a dot or bubble to move it.
