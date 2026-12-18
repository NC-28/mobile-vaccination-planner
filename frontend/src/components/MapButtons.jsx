import Icon from './Icon.jsx'

const SIDES = { north: 0, east: 90, south: 180, west: 270 }

// what moves and zooms a map without dragging. view is what CountyMap sees of it: whole says that the
// county is in view, and more has the sides beyond which there's more of it
function MapButtons({ view, label, onZoom, onWhole, onMove }) {
  return (
    <>
      <div className="zoom">
        <button type="button" aria-label="Zoom in" disabled={!view.closer} onClick={() => onZoom(1)}>
          <Icon name="plus" size={20} />
        </button>
        <button type="button" aria-label="Zoom out" disabled={!view.farther} onClick={() => onZoom(-1)}>
          <Icon name="minus" size={20} />
        </button>
        {!view.whole && <button type="button" className="whole" onClick={onWhole}>{`Show all of ${label}`}</button>}
      </div>
      {Object.entries(SIDES).map(([side, turn]) => view.more[side] && (
        <button key={side} type="button" className={`move ${side}`} aria-label={`Move the map ${side}`} onClick={() => onMove(side)}>
          <Icon name="arrow" size={20} turn={turn} />
        </button>
      ))}
    </>
  )
}

export default MapButtons
