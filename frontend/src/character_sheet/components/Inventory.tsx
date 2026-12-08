import { CountInput, Panel, NumberField, TextArea, TextPanel } from './Primitives'
import { CURRENCIES, removeAt, replaceAt } from '../constants'
import { useSheet, type ItemOption } from '../sheet/SheetContext'
import type { SheetItem } from '../sheet/types'

const MAX_ATTUNED = 3
const NEW_ITEM: SheetItem = { item_id: 0, quantity: 1, equipped: false, attuned: false, notes: '' }
const EQUIPPABLE = new Set<ItemOption['category']>(['weapon', 'armor', 'shield'])

export function Equipment() {
	return (
		<Panel title="Equipment">
			{CURRENCIES.map((c) => (
				<NumberField key={c.name} label={c.label} name={c.name} />
			))}
			<TextArea name="equipment" />
		</Panel>
	)
}

export function Treasure() {
	return <TextPanel title="Treasure" name="treasure" />
}

// Catalogued items. Equipped armor, shields and weapons decide AC and the computed attacks.
export function Inventory() {
	const { sheet, edits, itemOptions } = useSheet()

	if (itemOptions === null) {
		return <Panel title="Inventory"><p>Loading items…</p></Panel>
	}
	const byId = new Map(itemOptions.map((option) => [option.id, option]))
	const attunedCount = sheet.items.filter((item) => item.attuned).length
	const { carried_weight, carrying_capacity } = sheet.computed

	function update(index: number, changes: Partial<SheetItem>) {
		let items = replaceAt(sheet.items, index, { ...sheet.items[index], ...changes })
		// Only one suit of armor and one shield can be equipped: equipping one takes off the other.
		const category = byId.get(items[index].item_id)?.category
		if (changes.equipped && (category === 'armor' || category === 'shield')) {
			items = items.map((item, n) => (
				n !== index && byId.get(item.item_id)?.category === category ? { ...item, equipped: false } : item
			))
		}
		edits.setItems(items)
	}

	return (
		<Panel title="Inventory">
			<table className="inventory">
				<thead>
					<tr><th>Item</th><th>Qty</th><th>Equipped</th><th>Attuned</th><th /></tr>
				</thead>
				<tbody>
					{sheet.items.map((item, n) => {
						const option = byId.get(item.item_id)
						return (
							<tr key={n}>
								<td>{option?.name ?? 'Unknown item'}</td>
								<td>
									<CountInput min={1} value={item.quantity} onChange={(quantity) => update(n, { quantity })} />
								</td>
								<td>
									{option && EQUIPPABLE.has(option.category) && (
										<input type="checkbox" checked={item.equipped} onChange={(e) => update(n, { equipped: e.target.checked })} />
									)}
								</td>
								<td>
									{option?.requires_attunement && (
										<input
											type="checkbox"
											checked={item.attuned}
											disabled={!item.attuned && attunedCount >= MAX_ATTUNED}
											title={!item.attuned && attunedCount >= MAX_ATTUNED ? `You can attune to at most ${MAX_ATTUNED} items.` : undefined}
											onChange={(e) => update(n, { attuned: e.target.checked })}
										/>
									)}
								</td>
								<td><button type="button" title="Remove item" onClick={() => edits.setItems(removeAt(sheet.items, n))}>✕</button></td>
							</tr>
						)
					})}
				</tbody>
			</table>
			<select value="" onChange={(e) => e.target.value && edits.setItems([...sheet.items, { ...NEW_ITEM, item_id: Number(e.target.value) }])}>
				<option value="">Add an item…</option>
				{itemOptions.map((option) => (
					<option key={option.id} value={option.id}>{option.name}</option>
				))}
			</select>
			<p className="carried-weight">Carrying {carried_weight} / {carrying_capacity} lb.</p>
		</Panel>
	)
}
