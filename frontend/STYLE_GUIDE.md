# Frontend Style Guide

The app is styled like a pen-and-paper D&D character sheet: inked parchment cards on a dark tabletop, with engraved capitals for headings and a book serif for text. This guide covers the design tokens, the reusable patterns, and the conventions to follow when adding or changing UI.

## Where styles live

| File | Scope |
| --- | --- |
| [src/index.css](src/index.css) | Design tokens, base typography, base controls (inputs, buttons), title bar, page backdrop, parchment cards |
| [src/common/forms.css](src/common/forms.css) | Form fields, fieldsets, legends, player choices, form actions |
| [src/character_sheet/character_sheet.css](src/character_sheet/character_sheet.css) | Sheet header, grid panels and every sheet component, the short rest dialog, the level up page |
| [src/login/login.css](src/login/login.css), [src/character_list/character_list.css](src/character_list/character_list.css), [src/character_creation/character_creation.css](src/character_creation/character_creation.css) | Page-specific layout only; the card itself comes from `index.css` |

Fonts are loaded from Google Fonts in [src/root.tsx](src/root.tsx).

**Rule of thumb:** put shared look-and-feel in `index.css` or `forms.css`. Page stylesheets should only lay out their own page.

## Design tokens

All tokens are CSS custom properties on `:root` in `index.css`. Use them instead of hard-coded values.

### Color

| Token | Value | Use |
| --- | --- | --- |
| `--ink` | `#2b1d10` | Body text, values, filled marks |
| `--ink-soft` | `#5b4531` | Labels, secondary text, box borders |
| `--ink-faint` | `rgba(43,29,16,.22)` | Ruled lines in text areas, faint inner rules |
| `--rule` | `rgba(91,69,49,.55)` | Hairline borders, input underlines, dotted row separators |
| `--parchment` | `#efdfbb` | Base paper color |
| `--parchment-light` | `#f8eed6` | Highlights on paper, text on dark backgrounds |
| `--parchment-dark` | `#dcc597` | Muted text on dark backgrounds |
| `--crimson` | `#7d1d17` | Headings, panel titles, primary buttons, focus, warnings |
| `--crimson-bright` | `#a12a1f` | Hover and error states |
| `--gold` | `#b48a3c` | Button trim, ornaments, title bar border |
| `--gold-light` | `#dcbc72` | Titles and outlined buttons on dark backgrounds |
| `--leather` / `--leather-light` | `#24170e` / `#3a2617` | Title bar and page backdrop |

There are two surfaces, and each has its own text colors:

- **On parchment:** `--ink`, `--ink-soft` and `--crimson`.
- **On the dark table (title bar, sheet header, actions bar):** `--gold-light`, `--parchment` and `--parchment-dark`.

Never put `--ink` on leather or `--gold-light` on parchment; neither is readable.

Older token names (`--text`, `--text-h`, `--bg`, `--border`, `--accent`, `--accent-border`, `--code-bg`) are kept as aliases of the tokens above. Prefer the new names in new code.

### Typography

| Token | Fonts | Use |
| --- | --- | --- |
| `--body` | EB Garamond → Palatino → Georgia | All body text and input text |
| `--heading` | Cinzel → Palatino → Georgia | Headings, buttons, panel titles, small uppercase labels |
| `--display` | Cinzel Decorative → Cinzel | Only the app title and the character name |

- The base size is `18px` (`16px` under 1024px wide). The sheet sets `15px` on `.sheet`, so use `em` inside panels.
- Cinzel has no lowercase letters, so `--heading` text always reads as capitals.
- Small labels use `--heading` at `0.58–0.72rem` with `letter-spacing: 0.08–0.16em` and `text-transform: uppercase`.
- Inline row labels use `font-variant: small-caps` in `--body` and `--ink-soft`.
- Use italics for notes, empty states, the save status and hints.

### Surfaces and shadows

| Token | What it is |
| --- | --- |
| `--paper` | A full parchment background: grain, stains, browned edges, then `--parchment`. Use it as `background: var(--paper)`. |
| `--paper-grain` | Just the fine grain layer; also used on the leather title bar |
| `--paper-stain` | Just the large, soft stain layer |
| `--shadow` | The drop shadow for floating cards and dialogs |

The textures are SVG noise in data URIs, so there are no image files. `--page-background` is the photo behind the tabletop; `.page` tints and vignettes it (see [Page backdrop vignette](#page-backdrop-vignette)). The photo is by [Johannes Plenio on Pexels](https://www.pexels.com/@jplenio/), and the site footer in [root.tsx](src/root.tsx) credits him. If you change the background image, update that credit too.

## Patterns

### Parchment card

This is the container for standalone pages and dialogs: `.card`, `.login`, `.characters`, `.character-creation`, `.level-up` and `.rest-dialog`.

```css
background: var(--paper);
border: 1px solid #8a6a43;
border-radius: 4px;
outline: 1px solid var(--rule);
outline-offset: -7px;          /* the inner hairline, like a printed double border */
box-shadow: inset 0 0 40px rgba(120, 80, 30, 0.25), var(--shadow);
```

For a new page, use `className="card"` and set only `max-width` in the page's stylesheet. The first `h2` in a card gets a centered crimson rule underneath it.

### Page backdrop vignette

`.page` in `index.css` darkens the background photo toward the edges, as if lamplight falls on the middle of the table. This keeps the photo from competing with the cards and keeps the `--gold-light` and `--parchment` text readable wherever it lands. It uses three stacked background layers, listed top first:

```css
.page {
  background-color: var(--leather);          /* shows while the photo loads, or if it fails */
  background-image:
    /* 1. Vignette: lightly tinted in the middle, almost black at the edges */
    radial-gradient(ellipse at center, rgba(30, 18, 8, 0.35) 30%, rgba(0, 0, 0, 0.85) 100%),
    /* 2. Even warm-brown tint over the whole photo */
    linear-gradient(rgba(40, 24, 10, 0.45), rgba(40, 24, 10, 0.45)),
    /* 3. The photo */
    var(--page-background);
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  background-attachment: fixed;              /* the table stays put while the page scrolls */
}
```

- **Why two overlays:** the flat tint (layer 2) sets the overall warmth and darkness. The vignette (layer 1) adds falloff on top of it. Even the center of the vignette is 35% tinted, so the middle of the photo is never at full brightness.
- **`ellipse at center`** follows the viewport's shape, so the falloff is even on wide and tall screens. With `background-attachment: fixed`, the gradient is sized to the viewport rather than the page height, so the vignette stays framed around the screen on long pages.
- **Changing the photo:** replace only `--page-background` and leave the overlays alone. Then check that the title bar, the sheet header and the footer credit are still readable over the brightest part of the new photo. If they aren't, raise the alpha of layer 2 rather than adding another layer. Update the photo credit as noted in [Surfaces and shadows](#surfaces-and-shadows).
- **Keep the colors in the family:** both overlays use dark leather browns (`rgb(30, 18, 8)`, `rgb(40, 24, 10)`) and black. A gray or colored overlay would make the photo look washed out instead of lamplit.
- **The paper uses the same idea, reversed:** `--paper` has a vignette layer, `radial-gradient(ellipse at center, transparent 50%, rgba(140, 95, 40, 0.28) 100%)`, that browns the edges of the card. Use that layer for a new paper surface, not the page's dark one.

### Buttons

| Kind | How | Look |
| --- | --- | --- |
| Primary | Any `<button>` or `.button` | Crimson gradient, gold border, Cinzel |
| Secondary | `className="secondary"`; also automatic for `type="button"` and `.button` inside `.form-actions` | Ink outline on paper |
| On dark | Automatic inside `header`; `.secondary` inside `.sheet-header` | Gold outline, transparent background |
| In a panel | Automatic inside `.panel` | Small ink-outline button |
| Remove | `title="Remove …"` inside `.panel` | Bare `✕` that turns red on hover |
| Text link | `className="link"` (login page) | Italic crimson underline |

Use one primary action per group. Give a remove button a `title` that starts with "Remove", because the styling keys off it.

### Form controls

- **Outside the sheet:** inputs, selects and text areas are light boxes with a `--rule` border. On focus the border turns `--crimson` and an outline appears.
- **Inside `.panel`:** controls look like writing on a printed line, with no box: only a `--rule` underline, which turns crimson on focus.
- **Labels in `.form-field`:** a label or a leading `span` is styled as small engraved capitals.
- **Checkboxes and radios:** these use `accent-color: var(--crimson)`. The sheet's proficiency and death-save checkboxes are custom bubbles (see below).
- **Errors:** use `.form-error`, a crimson left bar on a faint red background.

## Character sheet

### Panels

Every grid item contains one `Panel` from [Primitives.tsx](src/character_sheet/components/Primitives.tsx):

```tsx
<Panel title="Hit Points" variant="stats">…</Panel>
```

- `.panel` is a parchment card with a 4px inner rule. It always fills its grid cell (`height: 100%`).
- `.panel-header` holds the title between two crimson rules. It is also the drag handle (`dragConfig.handle`), so don't put controls in it.
- `.panel-body` is a vertical flex column that scrolls when its contents don't fit.

The `variant` prop changes how the body lays out its fields:

| Variant | Layout | Used by |
| --- | --- | --- |
| *(none)* | One field per row: label left, value right | Most panels |
| `stats` | Large boxed numbers side by side, label under each number | Combat, Hit Points |
| `banner` | A row of values written over a line, with a tiny label underneath | Character Info, Character Details, Spellcasting |

To add a variant, extend the `variant` type in `Panel` and add `.panel--<name>` rules in `character_sheet.css`.

### Field primitives

| Component | Markup | Look |
| --- | --- | --- |
| `ReadOnlyValue` | `div.field.read-only > span + output` | Small-caps label, bold ink value |
| `Field`, `NumberField`, `CountField` | `label.field > span + input` | The input sits on a printed line |
| `CheckboxField` | `label.field > span + input[checkbox]` | Crimson checkbox |
| `TextArea`, `TextPanel` | `label.field > [span] + textarea` | Ruled, lined paper that grows to fill the panel |

Text areas share the panel's free height equally. A panel with four text areas (Personality) splits its height four ways.

### Sheet-specific pieces

| Class | Description |
| --- | --- |
| `.ability` / `.ability-name` / `.ability-mod` / `.ability-score` | The classic ability block: name, large modifier, and the score in an oval overlapping the bottom edge |
| `.prof-row` | Grid of bubble, bonus and label. A checked bubble also bolds the label. |
| `.death-saves` | Label and three bubbles. The second `.death-saves` (failures) fills crimson. |
| `.attack-row` | Four columns: name, bonus, damage, remove. `.computed` rows (from equipped weapons) are italic. |
| `.inventory` | Table with crimson small-caps headings and dotted row separators |
| `.spell-row` | Prepared bubble and spell select. An empty "Add a spell…" select is italic. |
| `.warning`, `.note`, `.empty` | Red-barred callout, italic soft note, and italic empty state |
| `.save-status[data-status]` | Status text with a dot: green when `saved`, gold when `pending` or `saving`, red on `error` |

### Grid

React Grid Layout's defaults are overridden in `character_sheet.css`:

- **Drop placeholder:** a dashed `--gold-light` outline with a faint gold fill.
- **Resize handle:** a crimson corner mark in the bottom right, shown on hover.
- **Dragging:** the panel tilts `-0.6deg`, scales up slightly and casts a bigger shadow.

The tilt is applied to the `.panel` inside the grid item, not to the `.react-grid-item` itself, because the library positions items with `transform`.

The grid is 12 columns with 30px rows and a 10px gap, so a panel `h` rows tall is `40h - 10` px. Before you add a panel to [layout.ts](src/character_sheet/layout.ts), make sure its content fits that height:

- The panel title takes about 22px.
- A field row takes about 22px.
- A stat box takes about 60px.

## Conventions

1. **Use tokens.** No new hex colors or font stacks in component CSS. If you need a new color, add a token to `:root` with a comment that says what it is for.
2. **Keep the metaphor.** Things on paper are ink: underlines, rules, outlines, filled circles. Avoid solid colored fills, pill shapes, bright colors, and sans-serif fonts.
3. **Use crimson sparingly.** It marks titles, the primary action, focus, and danger. Don't use it for ordinary text.
4. **Style by class, not by element.** The exceptions are the base controls in `index.css` and the `.panel` control overrides.
5. **Keep focus visible.** Every control gets a crimson `:focus-visible` outline or underline. Don't remove one without adding a replacement.
6. **Use `em` inside the sheet** so panels scale with `.sheet { font-size }`.
7. **Check both surfaces.** If a component can appear on the dark table and on parchment, give it styles for both.

## Checking changes visually

The sheet needs a signed-in session and the API running (see the [root README](../README.md)). To check layout without the backend, you can render a static HTML file that links the built CSS and copies the panel markup (`div.react-grid-item > div.panel > div.panel-header + div.panel-body`). Then screenshot it, for example with headless Chrome:

```sh
chrome --headless=new --window-size=1440,1100 --screenshot=sheet.png file:///path/to/sheet.html
```
