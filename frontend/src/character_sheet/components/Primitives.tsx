import type { ReactNode } from 'react'

import { useSheet } from '../sheet/SheetContext'
import type { BooleanFieldName, NumberFieldName, TextFieldName } from '../sheet/types'

/* variant picks a body layout in character_sheet.css:
- stats: large boxed numbers side by side (AC, hit points)
- banner: a row of "value over label" lines, like the top of the paper sheet */
export function Panel({ title, variant, children }: { title: string; variant?: 'stats' | 'banner'; children: ReactNode }) {
	return (
		<div className={variant ? `panel panel--${variant}` : 'panel'}>
			<div className="panel-header" title="Drag to move"><span>{title}</span></div>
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
	return <CountField label={label} value={sheet.fields[name]} max={max} onChange={(value) => edits.setField(name, value)} />
}

// --- Count inputs: whole numbers kept between min and max (blank or invalid typing counts as min) ---

interface CountProps {
	value: number
	min?: number
	max?: number
	onChange: (value: number) => void
}

export function CountInput({ value, min = 0, max = Infinity, onChange }: CountProps) {
	const { edits } = useSheet()
	return (
		<input
			type="number"
			min={min}
			max={Number.isFinite(max) ? max : undefined}
			value={value}
			onChange={(e) => onChange(Math.min(max, Math.max(min, Number.parseInt(e.target.value, 10) || min)))}
			onBlur={edits.flush}
		/>
	)
}

export function CountField({ label, ...props }: CountProps & { label: ReactNode }) {
	return (
		<label className="field">
			<span>{label}</span>
			<CountInput {...props} />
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
