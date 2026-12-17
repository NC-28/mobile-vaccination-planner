import { useRef, useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { setAccount, useAccount } from '../account.js'
import { CAMPAIGNS, LOGIN, MAP, SIGNUP, SITES, SITE_NAME, UNITS } from '../pages.js'
import Icon from './Icon.jsx'
import Logo from './Logo.jsx'

export const LOG_OUT = 'Log out'
export const MENU_BUTTON = 'Menu'
export const SKIP_LINK = 'Skip to content'
// the id of <main>
export const CONTENT = 'content'

// the name of the site, the menu, and who is logged in. on a phone, the button opens the menu, which
// is the same one
function Header() {
  const account = useAccount()
  const [open, setOpen] = useState(false)
  const button = useRef(null)

  function onKeyDown(event) {
    if (open && event.key === 'Escape') {
      setOpen(false)
      button.current.focus()
    }
  }

  return (
    <header onKeyDown={onKeyDown}>
      <a className="button skip" href={`#${CONTENT}`}>{SKIP_LINK}</a>
      <div className="bar">
        <Link className="site-name" to="/">
          <Logo />
          {SITE_NAME}
        </Link>
        <button
          ref={button}
          type="button"
          className="menu-button"
          aria-expanded={open}
          aria-controls="menu"
          onClick={() => setOpen(!open)}
        >
          {MENU_BUTTON}
          <Icon name="chevron" turn={open ? 180 : 0} />
        </button>
        {/* a press on any of its links closes it */}
        <div id="menu" className={open ? 'menu open' : 'menu'} onClick={() => setOpen(false)}>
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
              <Link to={LOGIN.path}>{LOGIN.title}</Link>
              <Link className="button" to={SIGNUP.path}>{SIGNUP.title}</Link>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}

export default Header
