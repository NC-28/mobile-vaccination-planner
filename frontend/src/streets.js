// openstreetmap's streets in gray, since only the data has color. without leaflet, so that the home
// page can use them too
export const STREETS_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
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
