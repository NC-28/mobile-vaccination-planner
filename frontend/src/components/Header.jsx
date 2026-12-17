import { useRef, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { setAccount, useAccount } from '../account.js'
import { CAMPAIGNS, HOME, LOGIN, MAP, SIGNUP, SITES, SITE_NAME, UNITS } from '../pages.js'
import Icon from './Icon.jsx'
import Logo from './Logo.jsx'

export const LOG_OUT = 'Log out'
export const MENU_BUTTON = 'Menu'
const SKIP_LINK = 'Skip to content'
// the id of <main>
export const CONTENT = 'content'

// the name of the site, the menu, and who is logged in. on a phone, the button opens the menu, which
// is the same one
function Header() {
  const account = useAccount()
  const { key } = useLocation()
  // where the menu was opened, so that it's closed after any link and on the way back
  const [openAt, setOpenAt] = useState(null)
  const open = openAt === key
  const button = useRef(null)

  function onKeyDown(event) {
    if (open && event.key === 'Escape') {
      setOpenAt(null)
      button.current.focus()
    }
  }

  return (
    <header onKeyDown={onKeyDown}>
      <a className="button skip" href={`#${CONTENT}`}>{SKIP_LINK}</a>
      <div className="bar">
        <Link className="site-name" to={HOME.path}>
          <Logo />
          {SITE_NAME}
        </Link>
        <button
          ref={button}
          type="button"
          className="menu-button"
          aria-expanded={open}
          aria-controls="menu"
          onClick={() => setOpenAt(open ? null : key)}
        >
          {MENU_BUTTON}
          <Icon name="chevron" turn={open ? 180 : 0} />
        </button>
        <div id="menu" className={open ? 'menu open' : 'menu'}>
          <nav aria-label="Main">
            {(account ? [CAMPAIGNS, UNITS, MAP, SITES] : [MAP, SITES]).map(({ path, title }) => (
              <NavLink key={path} to={path}>{title}</NavLink>
            ))}
          </nav>
          {account ? (
            <div className="who">
              <span className="username" title={account.username}>{account.username}</span>
              <button type="button" className="quiet" onClick={() => setAccount(null)}>{LOG_OUT}</button>
            </div>
          ) : (
            <div className="who">
              <NavLink to={LOGIN.path}>{LOGIN.title}</NavLink>
              <NavLink className={({ isActive }) => (isActive ? 'button active' : 'button')} to={SIGNUP.path}>{SIGNUP.title}</NavLink>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}

export default Header
