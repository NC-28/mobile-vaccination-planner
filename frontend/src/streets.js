// openstreetmap's streets in gray, since only the data has color. without leaflet, so that the home
// page can use them too
export const STREETS_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
// their credit leads here
export const COPYRIGHT = 'https://www.openstreetmap.org/copyright'
const METERS = 156543.03 // a pixel at the equator at zoom 0
const rad = Math.PI / 180
const GROUND = 'rgb(243 244 242 / 20%)' // --land, only a thin layer, or nobody sees the map

// drawn once on a canvas: a css filter would be worked out again for every frame while the map moves
export function drawGray(tile, image) {
  const pen = tile.getContext('2d')
  pen.drawImage(image, 0, 0)
  pen.globalCompositeOperation = 'saturation'
  pen.fillStyle = 'gray'
  pen.fillRect(0, 0, tile.width, tile.height)
  pen.globalCompositeOperation = 'source-over'
  pen.fillStyle = GROUND
  pen.fillRect(0, 0, tile.width, tile.height)
}

// the pictures behind a county that's width x height pixels big, with squares of this many pixels. the
// grid's first square starts at left, top. each picture has its address and its place
export function tilesFor(grid, { square, left, top, width, height }) {
  // the zoom whose pictures come closest to their own size
  const zoom = Math.round(Math.log2(METERS * Math.cos(grid.north * rad) / (grid.step * 1000 / square)))
  const count = 2 ** zoom
  const column = (lon) => (lon + 180) / 360 * count
  const row = (lat) => (1 - Math.asinh(Math.tan(lat * rad)) / Math.PI) / 2 * count
  const toX = (x) => left + (x / count * 360 - 180 - grid.west) / grid.width * square
  const toY = (y) => top + (grid.north - Math.atan(Math.sinh(Math.PI * (1 - 2 * y / count))) / rad) / grid.height * square
  const lonAt = (x) => grid.west + (x - left) / square * grid.width
  const latAt = (y) => grid.north - (y - top) / square * grid.height
  const tiles = []
  for (let x = Math.floor(column(lonAt(0))); x <= column(lonAt(width)); x += 1) {
    for (let y = Math.floor(row(latAt(0))); y <= row(latAt(height)); y += 1) {
      tiles.push({
        url: STREETS_URL.replace('{z}', zoom).replace('{x}', x).replace('{y}', y),
        left: toX(x), top: toY(y), width: toX(x + 1) - toX(x), height: toY(y + 1) - toY(y),
      })
    }
  }
  return tiles
}
