import type { ReactNode } from 'react'

import { useSheet } from '../sheet/SheetContext'
import type { BooleanFieldName, NumberFieldName, TextFieldName } from '../sheet/types'

export function Panel({ title, children }: { title: string; children: ReactNode }) {
	return (
		<div className="panel">
			<div className="panel-header">{title}</div>
			<div className="panel-body">{children}</div>
		</div>
	)
}

// --- Saved inputs: each is bound to one character field and saves through edits.setField ---

export function Field({ label, name }: { label: string; name: TextFieldName }) {
	const { sheet, edits } = useSheet()
	return (
		<label className="field">
			<span>{label}</span>
			<input
				type="text"
				value={sheet.fields[name] ?? ''}
				onChange={(e) => edits.setField(name, e.target.value)}
				onBlur={edits.flush}
			/>
		</label>
	)
}

export function NumberField({ label, name, max }: { label: string; name: NumberFieldName; max?: number }) {
	const { sheet, edits } = useSheet()
	return (
		<label className="field">
			<span>{label}</span>
			<input
				type="number"
				min={0}
				max={max}
				value={sheet.fields[name]}
				onChange={(e) => {
					const value = e.target.value === '' ? 0 : Number.parseInt(e.target.value, 10)
					if (Number.isInteger(value) && value >= 0) {
						edits.setField(name, max === undefined ? value : Math.min(value, max))
					}
				}}
				onBlur={edits.flush}
			/>
		</label>
	)
}

export function CheckboxField({ label, name }: { label: string; name: BooleanFieldName }) {
	const { sheet, edits } = useSheet()
	return (
		<label className="field">
			<span>{label}</span>
			<input
				type="checkbox"
				checked={sheet.fields[name]}
				onChange={(e) => edits.setField(name, e.target.checked)}
			/>
		</label>
	)
}

export function TextArea({ label, name }: { label?: string; name: TextFieldName }) {
	const { sheet, edits } = useSheet()
	return (
		<label className="field">
			{label && <span>{label}</span>}
			<textarea
				value={sheet.fields[name] ?? ''}
				onChange={(e) => edits.setField(name, e.target.value)}
				onBlur={edits.flush}
			/>
		</label>
	)
}

// A panel containing a single saved free-text area.
export function TextPanel({ title, name }: { title: string; name: TextFieldName }) {
	return (
		<Panel title={title}>
			<TextArea name={name} />
		</Panel>
	)
}

// --- Display only: computed or set elsewhere, never saved from the sheet ---

export function ReadOnlyValue({ label, value }: { label: string; value?: ReactNode }) {
	return (
		<div className="field read-only">
			<span>{label}</span>
			<output>{value ?? '—'}</output>
		</div>
	)
}
