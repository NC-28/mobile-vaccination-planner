import { Component } from 'react'
import { Link } from 'react-router-dom'
import { MAP } from '../pages.js'
import Title from './Title.jsx'

export const BROKEN_TITLE = 'This page broke'
export const RELOAD_BUTTON = 'Reload the page'

export function BrokenPage({ as }) {
  return (
    <div className="text-page">
      <Title as={as} tab="Something broke">{BROKEN_TITLE}</Title>
      <p>Reloading it usually helps. What you saved is still there. What you were typing may be lost.</p>
      <p className="actions">
        <button type="button" className="main" onClick={() => window.location.reload()}>{RELOAD_BUTTON}</button>
        <Link to={MAP.path}>Open the map</Link>
      </p>
    </div>
  )
}

// shows this in place of a page that failed. react only tells a class about it
class ErrorPage extends Component {
  state = { broken: false }

  static getDerivedStateFromError() {
    return { broken: true }
  }

  render() {
    return this.state.broken ? <BrokenPage /> : this.props.children
  }
}

export default ErrorPage
