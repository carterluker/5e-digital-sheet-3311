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
			{CURRENCIES.map((currency) => (
				<NumberField key={currency.name} label={currency.label} name={currency.name} />
			))}
			<TextArea name="equipment" />
		</Panel>
	)
}

export function Treasure() {
	return <TextPanel title="Treasure" name="treasure" />
}

// Catalogued items, whose equipped armor, shields and weapons decide AC and the computed attacks.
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
			items = items.map((item, otherIndex) => (
				otherIndex !== index && byId.get(item.item_id)?.category === category ? { ...item, equipped: false } : item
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
					{sheet.items.map((item, index) => {
						const option = byId.get(item.item_id)
						return (
							<tr key={index}>
								<td>{option?.name ?? 'Unknown item'}</td>
								<td>
									<CountInput min={1} value={item.quantity} onChange={(quantity) => update(index, { quantity })} />
								</td>
								<td>
									{option && EQUIPPABLE.has(option.category) && (
										<input type="checkbox" checked={item.equipped} onChange={(e) => update(index, { equipped: e.target.checked })} />
									)}
								</td>
								<td>
									{option?.requires_attunement && (
										<input
											type="checkbox"
											checked={item.attuned}
											disabled={!item.attuned && attunedCount >= MAX_ATTUNED}
											title={!item.attuned && attunedCount >= MAX_ATTUNED ? `You can attune to at most ${MAX_ATTUNED} items.` : undefined}
											onChange={(e) => update(index, { attuned: e.target.checked })}
										/>
									)}
								</td>
								<td><button type="button" title="Remove item" onClick={() => edits.setItems(removeAt(sheet.items, index))}>✕</button></td>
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
