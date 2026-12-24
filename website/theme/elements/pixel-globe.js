// <pixel-globe>: a globe that turns, divided into the model's own pixels, to see how
// large 150, 1,200 or 4,800 of them are.
import {make, slider, frame, place} from './parts.js'

const PLANETARY_RADIUS = 6.4e6 // m, as in the model
const TURN = Math.PI / 30 // how fast the globe turns by itself: radians per second
const GAP = 0.6 // the width of the lines between the pixels, on the screen
const KEY_STEP = Math.PI / 24 // how far one press of an arrow key turns it

// The slider moves through this list, so that every step makes the pixels about
// 9% wider or narrower, at both ends
const COUNTS = [150, 180, 210, 250, 300, 360, 420, 500, 600, 700, 850, 1000, 1200,
  1400, 1700, 2000, 2400, 2800, 3400, 4000, 4800]

// Distances to compare a pixel with, in km (great circles between the cities)
const DISTANCES = [
  [343, 'from London to Paris'], [396, 'from Tokyo to Osaka'], [463, 'from London to Dublin'],
  [503, 'from Lisbon to Madrid'], [560, 'from San Francisco to Los Angeles'],
  [660, 'from Paris to Marseille'], [713, 'from Sydney to Melbourne'],
  [777, 'from London to Zurich'], [877, 'from Paris to Berlin'], [1053, 'from Paris to Madrid'],
  [1106, 'from Paris to Rome'], [1263, 'from London to Madrid'], [1434, 'from London to Rome'],
  [1585, 'from London to Lisbon'], [1758, 'from New York to Miami'], [1869, 'from Madrid to Berlin'],
]

// Where Earth's land is: the model's own map (model/maps/earth_land.png), made coarser.
// One bit for every 2 by 2 degrees, row by row from the north pole, each from 180° west
const LAND_COLUMNS = 180
const LAND = Uint8Array.from(atob('AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAL+AAAAAAAAAAAAAAAAAAAAAAAAv/////+AAAAAAAAAAAAAAAAAAAAAAA/8P///wAA+AAAAAAwAAAAAAAAAAAABHw////wAAIAAAAAADAAAAAAAAAAAeEfgA///wAAAAABgAH/4ADAAAAAAAHhFl4Af//gAAAAAGAB///GAAAAAAAAE/hP+AP//gAAAAAEDv////f+AAAf/n+/zznwH/+AAAH+AAbv///////3g///////B4H/gAAAf/6//v////////5///9//+D0H8A+AA+/P///////////AP/////yB4D4AIAD9/////////////A////v/AOABwAAAP5///////////18AfQf///APgAAAAAH4///////////CAACAH///gH8AAAAGAx/////////+AOAAAAD///8H+AAAAGDh/////////8AcAAAAA////P/gAAAbD//////////+AYAAAAAf///v/wAAATv///////////gAAAAAAf////wwAAAA///////////+gAAAAAAH//z/44AAAD///////////+AAAAAAAH////8AAAAB//5fnf/////8AAAAAAAH//7/gAAAAB9vwPP//////4gAAAAAAH////AAAAAfgzxHn//////AAAAAAAAH///8AAAAAfCLf/n/////uBAAAAAAAH///4AAAAAfABP/n/////CBAAAAAAAD///4AAAAAA+AA///////jGAAAAAAAA///wAAAAAP+AA///////g4AAAAAAAAf//gAAAAAf/zA///////wgAAAAAAAAX/7gAAAAAf//////////wAAAAAAAAAP+AgAAAAA/////v/////gAAAAAAAAAD8AgAAAAB///+/h/////gAAAAAAAAAB8AAAAAAD////f+D////QAAAAAAAAAA8AQAAAAH////P/B///8AAAAAAAAAAA+MEAAAAD////v+Afx/AAAAAAAAAAAAf4BAAAAD////n+Afg/AQAAAAAAAAAAD4AAAAAD////z4AeA/gQAAAAAAAAAAAfAAAAAH////7gAOAPgQAAAAAAAAAAACAAAAAD////8AAOALgAAAAAAAAAAAADD0AAAB/////wAEABAIAAAAAAAAAAAAv+AAAB/////gAAAIAEAAAAAAAAAAAAH/gAAA/////gAAAEBEAAAAAAAAAAAAH/8AAAAH///AAAAUDAAAAAAAAAAAAAP/8AAAAB//+AAAAOHAAAAAAAAAAAAAf/+AAAAB//8AAAAOfAAAAAAAAAAAAAf//gAAAB/94AAAAGOQQAAAAAAAAAAAf//8AAAB//wAAAADCwfgAAAAAAAAAAf///AAAA//wAAAABAADwAAAAAAAAAAf///AAAA//wAAAAAsAD4AAAAAAAAAAP///AAAAf/wAAAAAAAAEAAAAAAAAAAH//+AAAAf/4AAAAAAAAAAAAAAAAAAAH//8AAAA//4AAAAAAA4gAAAAAAAAAAD//8AAAA//4gAAAAAH4wAAAAAAAAAAB//8AAAA//zgAAAAAP/wAAAAAAAAAAA//8AAAA//DgAAAAAP/4AAAAAAAAAAA//4AAAAf/DAAAAAB//8AAAAAAAAAAA//wAAAAf/DAAAAAD//+AAAAAAAAAAA//AAAAAf+DAAAAAD///AAAAAAAAAAA/+AAAAAP+AAAAAAD///AAAAAAAAAAA/+AAAAAP8AAAAAAD///AAAAAAAAAAA/8AAAAAH4AAAAAAD///AAAAAAAAAAA/4AAAAAHwAAAAAAB4P+AAAAAAAAAAB/wAAAAAAAAAAAAABAD+AAAAAAAAAAB/gAAAAAAAAAAAAAAAB8AAAAAAAAAAB/AAAAAAAAAAAAAAAAAAABAAAAAAAAD8AAAAAAAAAAAAAAAAAAABAAAAAAAAB4AAAAAAAAAAAAAAAAAIAEAAAAAAAAD4AAAAAAAAAAAAAAAAAAAYAAAAAAAADwAAAAAAAAAAAAAAAAAAAQAAAAAAAADwAAAAAAAAAAAAAAAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAOAAAPMA8AAAAAAAAAAAAIAAAAAAAAH/+D/////8AAAAAAAAAAB8AAAAACIP//+f//////8AAAAAAAAAAuAAAA///////////////wAAAACAH//+AAAf///////////////AAAD//////wAAD///////////////+AAD//////IgDA////////////////+AAAf/////4AHgP///////////////4AAA///////gH/////////////////8AAA////////////////////////////////////////////////////////////////////////////////////////'), letter => letter.charCodeAt(0))

// ---- the pixels ----

// The pixel centres, as points on a sphere of radius 1: fibonacci() in
// model/fibonacci_spiral.py. The spiral runs along the y axis, but the planet turns
// around the z axis (colatitude = acos(z), longitude = atan2(y, x)), so the two ends
// of the spiral lie on the equator, at 90° east and west
export function pixelCentres(count) {
  const goldenAngle = Math.PI * (3 - Math.sqrt(5))
  return Array.from({length: count}, (_, index) => {
    const y = 1 - (index + 0.5) / count * 2 // (the half is the 'offset')
    const radius = Math.sqrt(1 - y * y)
    return [Math.cos(goldenAngle * index) * radius, y, Math.sin(goldenAngle * index) * radius]
  })
}

// The Voronoi cells: for each centre, the corners of the area that is closer to it than
// to any other. The model gets them from scipy's SphericalVoronoi (build_atmosphere() in
// model/grid.py); this gives the same cells. Around each centre lies a flat map, on which
// the line halfway to a neighbour is straight. A cell starts as a large square, and each
// neighbour cuts off the part that is closer to itself
export function voronoiCells(centres) {
  const spacing = Math.sqrt(4 * Math.PI / centres.length)
  const reach = 2.4 * spacing // only centres this close can cut anything off
  // Along the spiral y changes evenly, so near centres have near places in the list
  const window = Math.ceil(reach * centres.length / 2)

  return centres.map((centre, index) => {
    const east = unit(cross([0, 0, 1], centre))
    const north = cross(centre, east)
    const size = 2 * spacing
    let corners = [[-size, -size], [size, -size], [size, size], [-size, size]]

    const last = Math.min(centres.length - 1, index + window)
    for (let other = Math.max(0, index - window); other <= last; other++) {
      const neighbour = centres[other]
      const closeness = dot(centre, neighbour) // (the cosine of the angle between them)
      if (other === index || 2 - 2 * closeness > reach * reach) continue
      corners = cutOff(corners, dot(east, neighbour), dot(north, neighbour), 1 - closeness)
    }
    // from the flat map back onto the sphere
    return corners.map(([x, y]) => unit(centre.map((part, axis) => part + x * east[axis] + y * north[axis])))
  })
}

// the part of a shape where x * alongX + y * alongY is at most the limit
function cutOff(corners, alongX, alongY, limit) {
  const beyond = corners.map(([x, y]) => x * alongX + y * alongY - limit)
  if (beyond.every(distance => distance <= 0)) return corners
  const kept = []
  corners.forEach((corner, index) => {
    const next = (index + 1) % corners.length
    if (beyond[index] <= 0) kept.push(corner)
    if (beyond[index] <= 0 !== beyond[next] <= 0) { // the edge to the next corner is cut
      const share = beyond[index] / (beyond[index] - beyond[next])
      kept.push(corner.map((part, axis) => part + share * (corners[next][axis] - part)))
    }
  })
  return kept
}

const dot = (one, two) => one[0] * two[0] + one[1] * two[1] + one[2] * two[2]
const cross = (one, two) => [
  one[1] * two[2] - one[2] * two[1], one[2] * two[0] - one[0] * two[2], one[0] * two[1] - one[1] * two[0]]
const unit = vector => {
  const length = Math.hypot(...vector)
  return vector.map(part => part / length)
}

function isLand([x, y, z]) {
  const row = Math.floor(Math.acos(z) / Math.PI * LAND_COLUMNS / 2)
  const column = Math.floor((Math.atan2(y, x) / Math.PI + 1) / 2 * LAND_COLUMNS) % LAND_COLUMNS
  const place = row * LAND_COLUMNS + column
  return (LAND[place >> 3] >> (7 - place % 8) & 1) === 1
}

// ---- the words ----

// How far apart the pixels are, in km: the width of a square with a pixel's average
// area, rounded as in the table in docs/PERFORMANCE.md
export function pixelWidth(count) {
  const width = Math.sqrt(4 * Math.PI / count) * PLANETARY_RADIUS / 1000
  const step = width < 1000 ? 10 : 50
  return Math.round(width / step) * step
}

// from docs/PERFORMANCE.md, "What you will and won't see"
function whatItShows(count) {
  if (count < 1200) {
    return 'That shows the broad picture, such as the warm equator and the cold poles. '
      + 'The travelling highs and lows that bring changing weather come late and stay weak.'
  }
  if (count < 2400) {
    return 'That is just enough for the travelling highs and lows that bring changing weather, '
      + 'though each is only a few pixels across.'
  }
  return 'The travelling highs and lows that bring changing weather are stronger and better defined. '
    + 'A hurricane would still be too small to show.'
}

function sentence(count) {
  const width = pixelWidth(count)
  const mismatch = ([distance]) => Math.abs(Math.log(distance / width))
  const [, journey] = DISTANCES.reduce((best, next) => mismatch(next) < mismatch(best) ? next : best)
  return `Neighbouring pixels are about ${width.toLocaleString('en-GB')} km apart, roughly as far as ${journey}. `
    + `${whatItShows(count)} (Brown: land at the pixel’s centre. Blue: sea.)`
}

// ---- the globe ----

customElements.define('pixel-globe', class extends HTMLElement {
  connectedCallback() {
    if (this.canvas) return
    this.longitude = 0.3 // what the globe shows in the middle, in radians
    this.latitude = 0.4
    this.canvas = make('canvas', {tabindex: 0, role: 'application', 'aria-roledescription': 'globe'})
    // (pan-y: a finger moving sideways turns the globe, up and down scrolls the page)
    this.canvas.style.cssText = 'touch-action: pan-y; cursor: grab'
    this.button = make('button', {type: 'button'})
    this.button.style.cssText = 'min-height: 2.75rem; padding: 0 1rem; align-self: end; justify-self: start; '
      + 'font: inherit; color: var(--ink); background: none; border: 1px solid var(--quiet); border-radius: .3rem; cursor: pointer'

    const pixels = slider({
      label: 'Number of pixels', min: 0, max: COUNTS.length - 1, step: 1, value: COUNTS.indexOf(1200),
      show: step => COUNTS[step].toLocaleString('en-GB'), change: step => this.divide(COUNTS[step]),
    })
    const {figure, say} = frame(this.canvas, [pixels.element, this.button])
    this.say = say
    place(this, figure)

    this.button.addEventListener('click', () => this.turnByItself(!this.turning))
    this.listenForTurning()
    new ResizeObserver(() => this.redraw()).observe(this.canvas)
    new IntersectionObserver(([entry]) => {
      this.onScreen = entry.isIntersecting
      this.redraw()
    }).observe(this.canvas)
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => this.redraw())

    this.divide(COUNTS[pixels.value])
    this.turnByItself(!matchMedia('(prefers-reduced-motion: reduce)').matches)
  }

  // divides the globe into this many pixels
  divide(count) {
    const centres = pixelCentres(count)
    const cells = voronoiCells(centres)
    // Land and sea each come in three shades, so that single pixels stand out. The
    // shade means nothing: it only follows the pixel's place in the spiral
    this.groups = ['--cool-soft', '--land'].flatMap((colour, land) => [0, 1, 2].map(shade => ({
      colour, shade,
      cells: cells.filter((_, index) => isLand(centres[index]) === Boolean(land) && index % 3 === shade),
    })))
    this.canvas.setAttribute('aria-label',
      `A globe divided into ${count.toLocaleString('en-GB')} pixels, irregular cells of about the same size. `
      + 'The arrow keys turn it.')
    this.say(sentence(count))
    this.redraw()
  }

  // starts or stops the slow turning
  turnByItself(turning) {
    this.turning = turning
    this.button.textContent = turning ? 'Stop turning' : 'Turn the globe'
    this.redraw()
  }

  turnBy(eastwards, northwards) {
    this.longitude += eastwards
    this.latitude = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, this.latitude + northwards))
    this.redraw()
  }

  listenForTurning() {
    const canvas = this.canvas
    let last // where the finger or the mouse was, while it drags
    canvas.addEventListener('pointerdown', event => {
      if (event.button !== 0) return
      last = event
      canvas.setPointerCapture(event.pointerId)
      this.turnByItself(false)
    })
    canvas.addEventListener('pointermove', event => {
      if (!last || event.pointerId !== last.pointerId) return
      this.turnBy((last.clientX - event.clientX) / this.radius, (event.clientY - last.clientY) / this.radius)
      last = event
    })
    // (this also comes when the browser takes over, to scroll the page)
    canvas.addEventListener('lostpointercapture', () => { last = undefined })

    const keys = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1]}
    canvas.addEventListener('keydown', event => {
      if (!keys[event.key] || event.ctrlKey || event.altKey || event.metaKey) return
      event.preventDefault() // (or the page would scroll too)
      this.turnByItself(false)
      this.turnBy(...keys[event.key].map(steps => steps * KEY_STEP))
    })
  }

  // Asks for one drawing, however much has changed since the last one. While the globe
  // turns by itself and can be seen, each drawing asks for the next
  redraw() {
    this.request ??= requestAnimationFrame(now => {
      this.request = undefined
      const moving = this.turning && this.onScreen
      // (at most a tenth of a second, so it doesn't jump after a pause)
      if (moving && this.lastTurn) this.longitude -= TURN * Math.min((now - this.lastTurn) / 1000, 0.1)
      this.lastTurn = moving ? now : undefined
      this.drawGlobe()
      if (moving) this.redraw()
    })
  }

  drawGlobe() {
    const canvas = this.canvas
    const width = canvas.clientWidth
    if (!width) return
    const height = Math.min(width, 440)
    const sharpness = devicePixelRatio
    if (canvas.width !== Math.round(width * sharpness) || canvas.height !== Math.round(height * sharpness)) {
      canvas.width = Math.round(width * sharpness)
      canvas.height = Math.round(height * sharpness)
      canvas.style.height = `${height}px`
    }
    const radius = this.radius = height / 2 - 2
    const context = canvas.getContext('2d')
    context.setTransform(sharpness, 0, 0, sharpness, canvas.width / 2, canvas.height / 2)
    context.clearRect(-width, -height, 2 * width, 2 * height)

    // Under the cells lies a disc in the colour of the lines. Each cell is drawn a little
    // too small, so the disc shows between them (drawing real lines takes far longer)
    const style = getComputedStyle(this)
    context.fillStyle = style.getPropertyValue('--ink')
    context.beginPath()
    context.arc(0, 0, radius + 1, 0, 2 * Math.PI)
    context.fill()
    for (const {colour, shade, cells} of this.groups) {
      context.fillStyle = style.getPropertyValue(colour)
      context.globalAlpha = 1 - 0.07 * shade // (the disc shines through a little)
      for (const cell of cells) this.drawCell(context, cell, radius)
    }
    context.globalAlpha = 1
  }

  // Draws a cell as seen from far away (an orthographic projection), unless it is on the
  // far side. Of a cell on the edge, the corners behind it are moved onto the edge
  drawCell(context, cell, radius) {
    const [cosLongitude, sinLongitude] = [Math.cos(this.longitude), Math.sin(this.longitude)]
    const [cosLatitude, sinLatitude] = [Math.cos(this.latitude), Math.sin(this.latitude)]
    let visible = false
    const corners = cell.map(([x, y, z]) => {
      const outwards = x * cosLongitude + y * sinLongitude // (away from the planet's axis)
      const right = y * cosLongitude - x * sinLongitude
      const up = z * cosLatitude - outwards * sinLatitude
      const inFront = z * sinLatitude + outwards * cosLatitude > 0
      visible ||= inFront
      const scale = inFront ? radius : radius / Math.hypot(right, up)
      return [right * scale, -up * scale]
    })
    if (!visible) return
    const middle = [0, 1].map(axis => corners.reduce((sum, corner) => sum + corner[axis], 0) / corners.length)
    context.beginPath()
    for (const [x, y] of corners) {
      const distance = Math.hypot(x - middle[0], y - middle[1])
      const smaller = Math.max(0, 1 - GAP / 2 / distance)
      context.lineTo(middle[0] + (x - middle[0]) * smaller, middle[1] + (y - middle[1]) * smaller)
    }
    context.fill()
  }
})
