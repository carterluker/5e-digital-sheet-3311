import { Links, Meta, Outlet, Scripts, ScrollRestoration } from "react-router"

import Header from './common/components/Header.tsx'
import { SessionProvider } from './login/SessionContext.tsx'

import './index.css'
import './common/forms.css'

export function Layout({ children }: { children: React.ReactNode }) {
	return(
		<html lang="en">
			<head>
				<meta charSet="UTF-8" />
				<link rel="icon" type="image/svg+xml" href="/favicon.svg" />
				<meta name="viewport" content="width=device-width, initial-scale=1.0" />
				<link rel="preconnect" href="https://fonts.googleapis.com" />
				<link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
				<link
					rel="stylesheet"
					href="https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&family=Cinzel+Decorative:wght@700&family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&display=swap"
				/>
				<title>5e Digital Character Sheet</title>
				<Meta />
				<Links />
			</head>
			<body>
				{children}
				<ScrollRestoration />
				<Scripts />
			</body>
		</html>
	)
}

export default function Root() {
	return(
		<SessionProvider>
			<div className="app">
				<Header></Header>
				<main className="page">
					{/* Placeholder(?) for routes */}
					<Outlet /> 
				</main>
				<footer>
					Background photo by{' '}
					<a href="https://www.pexels.com/@jplenio/" target="_blank" rel="noreferrer">Johannes Plenio</a>
					{' '}on{' '}
					<a href="https://www.pexels.com/" target="_blank" rel="noreferrer">Pexels</a>
				</footer>
			</div>
		</SessionProvider>
	)
}
