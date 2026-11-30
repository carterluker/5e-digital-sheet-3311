import type { ReactNode } from 'react'

export function Panel({ title, children }: { title: string; children: ReactNode }) {
	return (
		<div className="panel">
			<div className="panel-header">{title}</div>
			<div className="panel-body">{children}</div>
		</div>
	)
}

export function Field({ label, type = 'text' }: { label: string; type?: string }) {
	return (
		<label className="field">
			<span>{label}</span>
			<input type={type} />
		</label>
	)
}

export function TextArea({ label }: { label?: string }) {
	return (
		<label className="field">
			{label && <span>{label}</span>}
			<textarea />
		</label>
	)
}

// A panel containing a single free-text area.
export function TextPanel({ title }: { title: string }) {
	return (
		<Panel title={title}>
			<TextArea />
		</Panel>
	)
}
