import L from 'leaflet'
import { drawGray } from './streets.js'

// leaflet shows a label when its mark gets the focus too. but for chrome, an svg shape that listens for the
// focus is a stop for the tab key, so a map would have hundreds
L.Layer.include({ _addFocusListeners() {} })

// openstreetmap's pictures, drawn in gray
export const GrayStreets = L.TileLayer.extend({
  createTile(coords, done) {
    const { x, y } = this.getTileSize()
    const tile = Object.assign(document.createElement('canvas'), { width: x, height: y })
    const image = L.TileLayer.prototype.createTile.call(this, coords, (error) => {
      if (!error) drawGray(tile, image)
      // what leaflet asks a picture, or it takes the canvas away during a zoom
      tile.complete = true
      done(error, tile)
    })
    return tile
  },
})

// people are circles, places are squares. it's still a circle marker for leaflet
export const Square = L.CircleMarker.extend({
  _updatePath() {
    const { x, y } = this._point
    const r = this._radius
    this._renderer._setPath(this, this._empty() ? 'M0 0' : `M${x - r} ${y - r}h${2 * r}v${2 * r}h${-2 * r}z`)
  },
})
