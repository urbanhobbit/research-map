# research-map

A map of your papers for your website. Each paper is a dot. You sort your papers into a few themes,
and each theme is a bubble. Papers on related topics are linked, so a reader can see how your work
hangs together and click through to any paper.

![A research map: a paper's card dragged aside to show its links, a dot and a bubble dragged and gliding back, then the overlapping circles and the side-by-side views](assets/demo.gif)

The example is a **MADE-UP** scholar with 21 **MADE-UP** papers, coauthors and journals. Point at a dot to see its title and the
papers it is linked to. Click it to open a card with the abstract; drag the card aside to see the dots under it. Click a bubble to show one theme. Drag a dot, or a bubble's empty space, to move it around; it glides back when you let go.
On a touch screen, tap a dot for its card, and drag the card aside with a finger. To point without tapping, hold a finger on the map for a moment and slide it over the dots. Hold a finger on a dot, or on a theme circle's empty space, to pick it up and move it around; it glides back when you let go.
**Timeline** lays the same papers out by year. On a phone or in a narrow column, the map turns on its side: the themes stack down the page, and the timeline runs down the page by year.

See it live: [the example](https://teaching.yiqingxu.org/research-map/), with a tab for each look.
Seven options change the look; see [Options](#options).

## Make your own

You need a GitHub account. Nothing to install.

1. Click **Use this template** (top right) to make your own copy of this repository.
2. In your copy, go to **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Edit two files in the browser (click the file, then the pencil):
   - `papers.yaml`: your papers (title, authors, year, venue, link, abstract).
   - `themes.yaml`: your themes, and which papers go in each.

Each time you save a change, GitHub rebuilds the map within a minute or two. It appears at
`https://<your-username>.github.io/<repository-name>/`. If a file has a mistake, the build stops,
and the **Actions** tab says what to fix (for example, "these papers have no theme yet: ...").

## Put it on your own website

Add this line where you want the map:

```html
<script src="https://<your-username>.github.io/<repository-name>/research-map.js"></script>
```

That one file holds the map, its data and its styles. It takes the width of the space it sits in,
uses your site's font, and does not change anything else on the page. It works on any site that lets
you add a script tag: Hugo, Jekyll, Quarto, a self-hosted WordPress, or plain HTML.

If your site only lets you add scripts in one place (for example the page header), put the script
there and add an empty `<div data-research-map></div>` where the map should appear. Without that
div, a script in the header puts the map at the end of the page.

## The two files

**`papers.yaml`** lists your papers. Each needs a `key` (a short id of your choice), `title`,
`authors`, `year`, `venue`, `url` and `abstract`. Optional: `status: working` for a working paper
(a hollow dot), a `handle` (a short label for a long title), a one-sentence `summary` to show on the
card instead of the abstract, and an `image` for the card (a file in this repository, such as
`images/mypaper.png`, or a web address), and `posted:`, `label:` and `where:` (see [Options](#options)). Put your `name` at the top; it is shown in bold in author
lists. The comments at the top of the file explain each field. Put a title in quotes if it contains a
colon: `title: "Who Answers? Nonresponse Bias in Surveys"`.

**`themes.yaml`** names your themes and lists the keys of the papers in each. Every paper goes into
exactly one theme. Two to six themes read best; most scholars work in two or three areas. List
related themes next to each other, since the map places them around a ring in that order.

The themes are yours to choose: they say how you see your own work, which no algorithm knows. If
you want a first draft, give `papers.yaml` to an AI assistant with a request like this, then rename
and move papers until the groups feel right:

> Here are my papers. Suggest two or three themes that describe my research, with short names a
> reader outside my field would understand. Put each paper in exactly one theme. Answer in the
> format of themes.yaml.

## Options

Eight settings change how the map looks. Each is off unless you turn it on. The demo page shows
all but `open: themes` on the same made-up papers, in four tabs.

| Option | Where | What it does | Example |
|---|---|---|---|
| `layout: overlap` | `themes.yaml` | Themes become overlapping circles, so a paper can sit in two themes | [live](https://teaching.yiqingxu.org/research-map/#overlap) · [file](examples/overlap-themes.yaml) |
| `timeline: beside` | `themes.yaml` | The map and the timeline sit side by side on a wide screen | [live](https://teaching.yiqingxu.org/research-map/#overlap) · [file](examples/beside-themes.yaml) |
| `layout: network` | `themes.yaml` | Each theme is a hub, each paper hangs from its hub on a line, a few words under its dot | [live](https://teaching.yiqingxu.org/research-map/#network) · [file](examples/network-themes.yaml) |
| `layout: partition` | `themes.yaml` | The papers fill one oval, a cell each, with the paper's name in its cell | [live](https://teaching.yiqingxu.org/research-map/#partition) · [file](examples/partition-themes.yaml) |
| `open: themes` | `themes.yaml`, with `sketch:` on papers in `papers.yaml` | The partition starts from the themes; a click opens one theme's papers, with a small drawing of each idea | [picture](#one-theme-at-a-time-with-sketches-open-themes) · [file](examples/themes-first-themes.yaml) |
| `where: all` | `themes.yaml`, with `where:` on papers in `papers.yaml` | Buttons above the map light up the papers set in one place | [live](https://teaching.yiqingxu.org/research-map/#network) · [file](examples/network-themes.yaml) |
| `links: links.yaml` | `themes.yaml` | The links come from a file you write, and each card says what connects the papers (see [Links from reading](#links-from-reading-links)) | [live](https://teaching.yiqingxu.org/research-map/) · [file](examples/links.yaml) |
| `posted: 2022` | a paper in `papers.yaml` | The timeline also shows the year a published paper first came out | [live](https://teaching.yiqingxu.org/research-map/) (Timeline) |

### Overlapping circles: `layout: overlap`

![Three overlapping circles; papers in two themes sit where the circles overlap](assets/option-overlap.png)

With `layout: overlap`, two or three themes are drawn as overlapping circles. A paper that belongs to
two themes is listed under `papers:` of its home theme, which sets its color and its row on the
timeline, and under `also:` of the other theme. It then sits where the two circles overlap, and its
card names both themes. The circles are sized so each overlap holds its papers.

```yaml
layout: overlap
themes:
  - name: Survey methods
    papers: [placeholder2025weighting, placeholder2023list]
    also: [placeholder2022validated]          # its home theme is Elections and turnout
  - name: Elections and turnout
    papers: [placeholder2022validated, placeholder2020wait]
```

### Map and timeline side by side: `timeline: beside`

![The map on the left and the timeline on the right; the paper pointed at is lit up in both](assets/option-beside.png)

With `timeline: beside`, a wide screen shows the map and the timeline next to each other instead of
the Map · Timeline switch. Pointing at a paper in either one lights it up in both, and a click on a
theme filters both. Where both do not fit (a narrow column, a phone), the map switches to the
timeline as usual. It works with either layout.

### Hubs and spokes: `layout: network`

![Three hubs, each paper on a line from its hub with a few words under its dot, and Where buttons above](assets/option-network.png)

With `layout: network`, each theme is a solid circle (a hub) with its name inside, and each paper
hangs from its hub on a line. A few words under each dot name the paper, so a reader sees every paper
without pointing: give each paper a `label:` of two or three words in `papers.yaml` (without one, the
start of its `handle` or title is used). A paper that speaks to a second theme is listed under
`also:` of that theme, as with `layout: overlap`, and sits between the two hubs. Click the paper, or
a hub, to see a dotted line to the other theme. Any number of themes works.

```yaml
layout: network
themes:
  - name: Survey methods
    papers: [placeholder2025weighting, placeholder2023list]
    also: [placeholder2022validated]          # its home theme is Elections and turnout
  - name: Elections and turnout
    papers: [placeholder2022validated, placeholder2020wait]
```

### A cell for every paper: `layout: partition`

![Three themes sharing one oval; every paper is a cell with its name in it](assets/option-partition.png)

With `layout: partition`, the papers fill one oval, a cell each, so a reader sees what every paper is
about without pointing. Point at a cell, and only that paper and the ones it is linked to stay; its
details show under the map. It reads best with up to about 25 papers; the map grows taller with more.

- `label:` in `papers.yaml` is the name in the cell (without one, the `handle` or the start of the title).
- `short_venue: APSR 2025` is the line under it (without one, the year or "working paper").
- `status: revise` marks a paper under revise and resubmit; its cell is striped.
- `strand:` on themes puts a larger name over a group of themes. Give one to every theme, or to none.
- `start: [0.4, 0.38]` on a paper is where it starts, across and down, from 0 to 1. If every paper has
  one, the map settles into the arrangement nearest to those points; otherwise it picks its own.

A theme cannot have `also:` in this layout, and `timeline: beside` does not work with it.

### One theme at a time, with sketches: `open: themes`

![One theme open: each paper is a cell with a small drawing above its name](assets/option-themes.png)

With `layout: partition`, `open: themes` starts the map from your themes: each is one area, with its
name, its number of papers and what is under way ("Now:"). A click opens the theme, and its papers
fill the oval, a cell each. "All themes" or the Esc key goes back. Use it when you have many papers,
since one theme's cells stay large enough to read.

`sketch:` on a paper names an SVG file with a small drawing of the paper's idea, shown above its name:

```yaml
  - key: placeholder2023list
    label: List experiments
    sketch: sketches/placeholder2023list.svg
```

A sketch is optional, and works best without words. Draw it in one color, `currentColor`, so it takes
the color of the text around it, and give the file a `viewBox` (the ones here use `0 0 100 72`).
`var(--hole,#fff)` is the color of the cell, for a mark on a filled shape. Only plain shapes work
(paths, lines, rectangles, circles). An AI assistant can draft one from an abstract; check that it shows
what the paper finds. The files in `sketches/` are examples to start from.

### Where buttons: `where:`

Give papers a `where:` in `papers.yaml`: the place or places each one is about, such as
`where: Brazil` or `where: [Brazil, Mexico]`. Then `where: all` in `themes.yaml` adds a row of
buttons above the map, one for each place with its number of papers, plus "More than one" for papers
set in several places. A click on a button lights up those papers and fades the rest, on the map and
on the timeline. To show only some places, list them: `where: [Brazil, Mexico]`. It works with every
layout.

### Working-paper years: `posted:`

![The timeline: a dashed dot at 2022 joined by an arc to the paper published in 2025](assets/option-posted.png)

`posted: 2022` on a published paper gives the year it first came out as a working paper. Pointing at
the paper on the timeline then shows that year too, as a dashed dot joined to the published one, and
its card says "Working paper 2022 → published 2025". Three papers in the example's `papers.yaml`
have it.

## How papers are linked

Unless you list the links yourself ([below](#links-from-reading-links)), two papers are linked when
their titles and abstracts use the same distinctive words. Each paper is linked to its three closest
papers, if they are close enough. (The measure is TF-IDF cosine similarity, which weighs words by how
rare they are across your papers.)

Words can mislead, so `themes.yaml` lets you fix links by hand:

- `cut:` removes a link between two papers that share words but not a topic.
- `add:` links two papers that belong together though their words differ.
- `ignore_words:` lists words so common in your field that they say nothing about topic.

### Links from reading: `links:`

Shared words are a weak guide. They can link two papers that both say "network" and miss a paper that
applies another one's method under a different name. If you can, list the
links yourself, from what the papers do, in a file next to `papers.yaml`:

```yaml
# links.yaml: [paper, paper, what connects them], and strong for the closest ones
- [placeholder2025weighting, placeholder2024nonresponse, whether weighting removes nonresponse bias, strong]
- [placeholder2018reminders, placeholder2016local, raising turnout in local elections]
```

Then put `links: links.yaml` in `themes.yaml`. Those are the only links on the map, and each paper's card
lists the papers linked to it with the reasons, the strong ones first. `cut:`, `add:` and `ignore_words:` no longer apply.
[examples/links.yaml](examples/links.yaml) has the links of the example papers.

An AI assistant that can read files can write the first draft. Give it the full papers, not only the
abstracts, and your research statement if you have one, since it says how you connect your own work:

> Here are my papers in full, my research statement, and papers.yaml. Read every paper. Then list the pairs that are
> connected in substance: one extends, corrects or replaces the other's method or argument; one uses a method, a measure
> or data that the other introduced; one reruns or tests the other; both answer the same specific question; both rest on
> the same data or case; or they solve the same problem in two ways. A citation, a shared coauthor, a shared country or field, or a shared
> common word is not a connection. For each pair, quote the sentence in each paper that shows it, and
> give the reason in at most nine plain words that a reader would understand. Mark a pair strong if one
> cannot be explained well without the other. Answer in the format of links.yaml, with the quotes as comments.

Check the quotes, and delete what you would not say yourself. For a long list of papers, a second
opinion helps: in a new conversation, ask for a rating from 0 to 3 of every pair, with some random pairs
mixed in and no word on where the pairs came from. Look again at the pairs where the two disagree.

## Build it on your computer

```bash
pip install pyyaml
python3 build.py
```

Then open `site/index.html` in a browser. `build.py` writes `site/research-map.js` (the map) and
`site/index.html` (a page that shows it). To change the colors or fonts of the map, edit
`src/map.css`; to change the page around it, edit `src/page.html`.

## Versions

`python3 build.py --version` prints the version you have, and the first line of `site/research-map.js`
names it too. [CHANGELOG.md](CHANGELOG.md) lists what each version changed; each one is also a
[release](https://github.com/xuyiqing/research-map/releases). To update, copy the new `build.py` and
`src/` into your copy (or `git pull`), keep your `papers.yaml` and `themes.yaml`, and build again.

## Credits

Made by [Yiqing Xu](https://yiqingxu.org), from the map on his homepage. The overlapping circles,
the side-by-side view and the working-paper years on the timeline come from [Shengqiao Lin](https://shengqiaolin.com)'s
version of the map on his website. The hubs and spokes and the Where buttons come from
[Tiago Ventura](https://venturatiago.com)'s version on his. The partition layout is
[Jonathan Libgober](https://jonlib.com)'s design and method, from the map on his website, used with his permission;
`open: themes` and the sketches are additions to it.
MIT license.
