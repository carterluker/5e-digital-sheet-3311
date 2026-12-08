import { Link, useNavigate } from 'react-router'

import { useSession } from '../../login/SessionContext.tsx'

function Header() {
    const { status, username, logout } = useSession()
    const navigate = useNavigate()

    async function handleLogout() {
        await logout()
        navigate('/login')
    }

    return(
        <header>
            <h1><Link to="/">5.5e Digital Character Sheet</Link></h1>
            {status === 'authenticated' && (
                <p className="session">
                    <span>Signed in as <strong>{username}</strong></span>
                    <button type="button" onClick={handleLogout}>Log out</button>
                </p>
            )}
        </header>
    )
}

export default Header
