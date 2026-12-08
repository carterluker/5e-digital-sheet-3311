import type { Layout } from 'react-grid-layout'

/* Default layout, based on the paper 5e character sheet.

Layout Items
- i (string): item ID
- x : column
- y : row
- w : width, in columns
- h : height, in rows
Grid is 12 columns. Sheet pages are stacked vertically: page 1 (y 0-37),
page 2 (y 38-60), page 3 (y 61+).
Keep it compact (no empty rows above an item): react-grid-layout compacts it anyway, and a
default that changes on load would be autosaved as a user edit.
*/
export const defaultLayout: Layout = [
	// --- Page 1 ---
	{ i: 'character-info', x: 0, y: 0, w: 12, h: 3 },
	{ i: 'ability-scores', x: 0, y: 3, w: 2, h: 19 },
	{ i: 'bonuses', x: 2, y: 3, w: 3, h: 3 },
	{ i: 'saving-throws', x: 2, y: 6, w: 3, h: 5 },
	{ i: 'skills', x: 2, y: 11, w: 3, h: 11 },
	{ i: 'combat-stats', x: 5, y: 3, w: 4, h: 3 },
	{ i: 'hit-points', x: 5, y: 6, w: 4, h: 5 },
	{ i: 'hit-dice-death-saves', x: 5, y: 11, w: 4, h: 3 },
	{ i: 'attacks', x: 5, y: 14, w: 4, h: 8 },
	{ i: 'personality', x: 9, y: 3, w: 3, h: 9 },
	{ i: 'features-traits', x: 9, y: 12, w: 3, h: 16 },
	{ i: 'proficiencies', x: 0, y: 22, w: 5, h: 6 },
	{ i: 'equipment', x: 5, y: 22, w: 4, h: 6 },
	{ i: 'resources', x: 0, y: 28, w: 4, h: 6 },
	{ i: 'inventory', x: 4, y: 28, w: 8, h: 10 },

	// --- Page 2 ---
	{ i: 'appearance-info', x: 0, y: 38, w: 12, h: 3 },
	{ i: 'appearance', x: 0, y: 41, w: 4, h: 8 },
	{ i: 'allies', x: 4, y: 41, w: 8, h: 8 },
	{ i: 'backstory', x: 0, y: 49, w: 4, h: 12 },
	{ i: 'additional-features', x: 4, y: 49, w: 8, h: 8 },
	{ i: 'treasure', x: 4, y: 57, w: 8, h: 4 },

	// --- Page 3 ---
	{ i: 'spellcasting-info', x: 0, y: 61, w: 12, h: 3 },
	{ i: 'cantrips', x: 0, y: 64, w: 4, h: 6 },
	{ i: 'spells-1', x: 0, y: 70, w: 4, h: 8 },
	{ i: 'spells-2', x: 0, y: 78, w: 4, h: 8 },
	{ i: 'spells-3', x: 4, y: 64, w: 4, h: 8 },
	{ i: 'spells-4', x: 4, y: 72, w: 4, h: 8 },
	{ i: 'spells-5', x: 4, y: 80, w: 4, h: 8 },
	{ i: 'spells-6', x: 8, y: 64, w: 4, h: 7 },
	{ i: 'spells-7', x: 8, y: 71, w: 4, h: 7 },
	{ i: 'spells-8', x: 8, y: 78, w: 4, h: 6 },
	{ i: 'spells-9', x: 8, y: 84, w: 4, h: 6 },
]

/** The saved layout, or the default. Panels added since the layout was saved get their default size, placed
below everything else, so an old saved layout still shows every panel. */
export function resolveLayout(saved: Layout | null): Layout {
	if (saved === null) {
		return defaultLayout
	}
	const savedIds = new Set(saved.map((item) => item.i))
	let bottom = Math.max(0, ...saved.map((item) => item.y + item.h))
	const missing = defaultLayout
		.filter((item) => !savedIds.has(item.i))
		.map((item) => {
			const placed = { ...item, y: bottom }
			bottom += item.h
			return placed
		})
	return [...saved, ...missing]
}
