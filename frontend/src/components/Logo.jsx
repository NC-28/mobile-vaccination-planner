// a place inside the circle of an area, like public/favicon.svg. hidden from screen readers, since
// the name is next to it
function Logo() {
  return (
    <svg className="logo" viewBox="5 5 22 22" width="28" height="28" aria-hidden="true">
      <circle cx="16" cy="16" r="9.5" />
      <path d="M13 13h6v6h-6z" fill="currentColor" stroke="none" />
    </svg>
  )
}

export default Logo
