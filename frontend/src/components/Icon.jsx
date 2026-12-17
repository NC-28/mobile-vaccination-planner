// lines on a square of 20. the arrow points up, turn is in degrees
const LINES = {
  chevron: 'M4.5 7.5 10 13l5.5-5.5',
  check: 'M3.5 10.5 8 15l8.5-10',
  alert: 'M10 2.5 18.5 17.5h-17zM10 8v4M10 14.6v.4',
  plus: 'M10 3.5v13M3.5 10h13',
  minus: 'M3.5 10h13',
  arrow: 'M10 16.5v-13M4.5 9 10 3.5 15.5 9',
}

// hidden from screen readers, so the control it's in has the name
function Icon({ name, size = 16, turn = 0 }) {
  return (
    <svg className="icon" viewBox="0 0 20 20" width={size} height={size} aria-hidden="true">
      <path d={LINES[name]} transform={turn ? `rotate(${turn} 10 10)` : undefined} />
    </svg>
  )
}

export default Icon
