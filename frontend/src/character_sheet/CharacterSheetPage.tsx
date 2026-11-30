import ReactGridLayout, { useContainerWidth, type Layout } from 'react-grid-layout'
import 'react-grid-layout/css/styles.css'

import './character_sheet.css'





function CharacterSheetPage() {
	const { width, containerRef, mounted } = useContainerWidth()

	/* Layout Items
	- i (string): item ID
	- x : column
	- y : row
	- w : width, in columns
	- h : height, in rows
	*/
	const layout: Layout = [
		{},
		{}
	];

	return (
		<div ref={containerRef} className="sheet">
			<ReactGridLayout layout={layout} width={width}>

			</ReactGridLayout>
		</div>
	)
}

export default CharacterSheetPage
