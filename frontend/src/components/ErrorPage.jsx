import { Component } from 'react'
import { MAP } from '../pages.js'
import Title from './Title.jsx'

export const BROKEN_TITLE = 'This page broke'
export const RELOAD_BUTTON = 'Reload the page'
export const MAP_LINK = 'Open the map'

export function BrokenPage({ as }) {
  return (
    <div className="text-page">
      <Title as={as} tab="Something broke">{BROKEN_TITLE}</Title>
      <p>Reloading it usually helps. What you saved is still there. What you were typing may be lost.</p>
      <p className="actions">
        <button type="button" className="main" onClick={() => window.location.reload()}>{RELOAD_BUTTON}</button>
        {/* not a <Link>: if the map is what broke, it has to start again */}
        <a href={MAP.path}>{MAP_LINK}</a>
      </p>
    </div>
  )
}

// shows this in place of a page that failed, or of a part of it what instead says. react only tells a
// class about it
class ErrorPage extends Component {
  state = { broken: false }

  static getDerivedStateFromError() {
    return { broken: true }
  }

  render() {
    return this.state.broken ? this.props.instead ?? <BrokenPage /> : this.props.children
  }
}

export default ErrorPage
