// <sun-angle>: how much sunlight each latitude gets over a day, and how the tilt of the
// planet's axis and the time of year change it. A globe seen from the side, lit by the
// sun, next to a chart of the sunlight at each latitude.
//
// The formulas are those of update_temp in model/thermodynamics.py. The model works out
// the sun's angle at each moment; here its mean over a whole day is written as one formula.
import { make, draw, slider, frame, place } from './parts.js'

const LUMINOSITY = 1361       // sunlight where the sun is overhead (W/m²): claude_constants.py
const AXIAL_TILT = 23.5       // Earth's (degrees): claude_constants.py
const WEEKS = 52              // the steps of the time slider: a quarter of a year is a whole number of them
const CHART_MAXIMUM = 1400    // the chart's scale never changes, so any two settings can be compared
const LATITUDES = Array.from({length: 181}, (_, index) => index - 90)

const radians = degrees => degrees * Math.PI / 180

// The latitude where the sun is overhead (degrees), as in update_temp. Time is a fraction
// of the year, from the northern spring equinox.
export function declination(tilt, time) {
  return tilt * Math.sin(2 * Math.PI * time)
}

// The mean over a day of LUMINOSITY × max(0, cos_sun_angle) in update_temp (W/m²), where
//   cos_sun_angle = sin(latitude) sin(declination) + cos(latitude) cos(declination) cos(hour angle)
// and the hour angle turns through a full circle in a day. The sun is up while
// cos_sun_angle is positive: from -sunset to +sunset.
export function dailyMean(latitude, sunLatitude) {
  const [here, sun] = [radians(latitude), radians(sunLatitude)]
  // (below -1 the sun never sets, above 1 it never rises)
  const cosSunset = Math.min(1, Math.max(-1, -Math.tan(here) * Math.tan(sun)))
  const sunset = Math.acos(cosSunset)
  return LUMINOSITY / Math.PI * (sunset * Math.sin(here) * Math.sin(sun)
                                 + Math.sin(sunset) * Math.cos(here) * Math.cos(sun))
}

// the mean of that over a year, from days spread evenly through it
export function yearlyMean(latitude, tilt, days = 180) {
  let sum = 0
  for (let day = 0; day < days; day++) sum += dailyMean(latitude, declination(tilt, (day + 0.5) / days))
  return sum / days
}

// ---- words ----

const watts = value => `${Math.round(value)} W/m²`

function latitudeInWords(latitude) {
  const degrees = Math.round(Math.abs(latitude) * 10) / 10
  if (degrees === 0) return 'the equator'
  if (degrees === 90) return latitude > 0 ? 'the North Pole' : 'the South Pole'
  return `${degrees}° ${latitude > 0 ? 'N' : 'S'}`
}

// (north is 'northern ' for the sentence, or nothing where the label has already said it)
function timeInWords(week, north = '') {
  const quarter = Math.floor(week / 13) % 4
  const weeks = week % 13
  if (weeks === 0) return north + ['spring equinox', 'midsummer', 'autumn equinox', 'midwinter'][quarter]
  const [direction, season] = [['into', 'spring'], ['after', 'midsummer'], ['into', 'autumn'], ['after', 'midwinter']][quarter]
  return `${weeks} ${weeks === 1 ? 'week' : 'weeks'} ${direction} ${north}${season}`
}

function describe(tilt, week, today, year) {
  const sunLatitude = declination(tilt, week / WEEKS)
  const equator = LATITUDES.indexOf(0)
  const brightest = today.indexOf(Math.max(...today))
  const moment = timeInWords(week, 'northern ')
  const when = week % 13 ? moment : `At ${week % 26 ? '' : 'the '}${moment}`
  const sentences = []

  let first = `${when}, the sun is overhead at ${latitudeInWords(sunLatitude)}. `
    + `The most sunlight falls at ${latitudeInWords(LATITUDES[brightest])}: ${watts(today[brightest])} on average over the day`
  if (brightest !== equator) first += `, against ${Math.round(today[equator])} at the equator`
  sentences.push(`${first}.`)

  // where the sun is overhead 20° north, it circles above the horizon all day within 20° of the North Pole
  const reach = Math.round(Math.abs(sunLatitude) * 10) / 10
  const [light, dark] = sunLatitude > 0 ? ['North', 'South'] : ['South', 'North']
  if (reach === 90) {
    sentences.push(`The sun never sets in the ${light.toLowerCase()}ern half of the planet, and never rises in the other.`)
  } else if (reach >= 0.5) {
    sentences.push(`Within ${reach}° of the ${light} Pole the sun never sets, and within ${reach}° of the ${dark} Pole it never rises.`)
  }
  if (tilt === 0) sentences.push('Without a tilt there are no seasons: every day of the year is the same.')
  if (year[0] > year[equator]) {
    sentences.push(`With this tilt, the poles get more sunlight over the whole year than the equator: ${watts(year[0])} against ${Math.round(year[equator])}.`)
  }
  return sentences.join(' ')
}

// ---- the drawing ----

// text with an outline in the background's colour, so it can be read across a line
const label = (x, y, words, attributes = {}) => draw('text', {
  x, y, 'font-size': 12.5, stroke: 'var(--raised)', 'stroke-width': 4, 'stroke-linejoin': 'round', 'paint-order': 'stroke', ...attributes,
}, words)

const line = (x1, y1, x2, y2, attributes = {}) => draw('line', {x1, y1, x2, y2, stroke: 'var(--quiet)', ...attributes})

// the mark for 'the sun is overhead here', the same on the globe and on the chart
const sunMark = (x, y) => draw('circle', {cx: x, cy: y, r: 5, fill: 'var(--accent)', stroke: 'var(--raised)', 'stroke-width': 1.5})

// The globe, seen so that the sunlight comes from the left and the axis leans in the plane
// of the drawing. The axis then leans by the declination, and each circle of latitude is a
// straight line; the part of it in the light is where it is day.
function globe(centreX, centreY, radius, sunLatitude) {
  const group = draw('g')
  const half = sweep => `M ${centreX} ${centreY - radius} A ${radius} ${radius} 0 0 ${sweep} ${centreX} ${centreY + radius} Z`
  group.append(draw('path', {d: half(0), fill: 'var(--accent-soft)'}),
               draw('path', {d: half(1), fill: 'var(--cool-soft)'}))

  const leaning = draw('g', {transform: `rotate(${-sunLatitude} ${centreX} ${centreY})`})
  for (const latitude of [-60, -30, 0, 30, 60]) {
    const [halfWidth, y] = [radius * Math.cos(radians(latitude)), centreY - radius * Math.sin(radians(latitude))]
    leaning.append(line(centreX - halfWidth, y, centreX + halfWidth, y, {'stroke-width': latitude ? 0.8 : 2}))
  }
  leaning.append(line(centreX, centreY - radius - 9, centreX, centreY + radius + 9, {stroke: 'var(--ink)', 'stroke-width': 2}))
  group.append(leaning, draw('circle', {cx: centreX, cy: centreY, r: radius, fill: 'none', stroke: 'var(--quiet)'}))

  for (const [words, side] of [['day', -1], ['night', 1]]) {
    group.append(label(centreX + side * radius * 0.5, centreY + radius * 0.3, words,
                       {'text-anchor': 'middle', stroke: side < 0 ? 'var(--accent-soft)' : 'var(--cool-soft)', style: 'fill: var(--ink)'}))
  }

  // the light, arriving in parallel rays; the middle one meets the ground at a right angle
  for (const height of [-0.7, 0, 0.7]) {
    const y = centreY + height * radius
    const tip = centreX - radius * Math.sqrt(1 - height * height) - 7
    group.append(draw('path', {d: `M ${centreX - radius - 84} ${y} H ${tip} m -6 -4 l 6 4 l -6 4`,
                               fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.8}))
  }
  group.append(label(centreX - radius - 84, centreY - 0.7 * radius - 8, 'sunlight'),
               label(centreX - radius - 84, centreY - 8, 'overhead'),
               sunMark(centreX - radius, centreY))

  // the letters at the poles stay upright, beside the axis, so that they don't cover the
  // middle ray when a pole points at the sun
  const lean = radians(sunLatitude)
  for (const [letter, side] of [['N', 1], ['S', -1]]) {
    const [along, beside] = [side * (radius + 8), side * 13]
    group.append(label(centreX - along * Math.sin(lean) + beside * Math.cos(lean),
                       centreY - along * Math.cos(lean) - beside * Math.sin(lean) + 4.5,
                       letter, {'text-anchor': 'middle', 'font-weight': 700}))
  }
  return group
}

// The chart: latitude upwards, sunlight to the right
function chart(left, top, width, height, sunLatitude, today, year) {
  const group = draw('g')
  const toX = value => left + width * value / CHART_MAXIMUM
  const toY = latitude => top + height * (90 - latitude) / 180
  const curve = values => 'M ' + values.map((value, index) => `${toX(value).toFixed(1)} ${toY(LATITUDES[index]).toFixed(1)}`).join(' L ')

  for (const latitude of [90, 60, 30, 0, -30, -60, -90]) {
    const words = latitude ? `${Math.abs(latitude)}° ${latitude > 0 ? 'N' : 'S'}` : 'equator'
    group.append(line(left, toY(latitude), left + width, toY(latitude), {stroke: 'var(--line)'}),
                 label(left - 10, toY(latitude) + 4.5, words, {'text-anchor': 'end'}))
  }
  for (const value of [0, 500, 1000]) {
    group.append(line(toX(value), top, toX(value), top + height + 4, {stroke: value ? 'var(--line)' : 'var(--quiet)'}),
                 label(toX(value), top + height + 18, value, {'text-anchor': 'middle'}))
  }
  group.append(label(left + width, top + height + 36, 'sunlight, daily mean (W/m²)', {'text-anchor': 'end'}))

  const styles = {
    year: {stroke: 'var(--quiet)', 'stroke-width': 1.8, 'stroke-dasharray': '5 4'},
    today: {stroke: 'var(--accent)', 'stroke-width': 3},
  }
  group.append(draw('path', {d: curve(year), fill: 'none', ...styles.year}),
               draw('path', {d: curve(today), fill: 'none', ...styles.today}))

  // Each line's name, with a piece of the line. The day's goes in the summer half, where that
  // line is the further right; the year's in the winter half, for the same reason.
  const summer = sunLatitude < 0 ? -1 : 1
  for (const [words, latitude, style] of [['this day', 45 * summer, styles.today], ['yearly mean', -45 * summer, styles.year]]) {
    const wide = words.length * 6.5 + 24
    const at = degrees => LATITUDES.indexOf(degrees)
    let x = toX(Math.max(today[at(latitude)], year[at(latitude)])) + 12
    let y = toY(latitude * 0.87)      // (a little towards the equator, clear of a line that slopes)
    if (x + wide > left + width) {    // no room on the right: between the two lines, where they are further apart
      x = toX(today[at(60 * summer)]) - wide - 16
      y = toY(60 * summer)
    }
    group.append(line(x, y, x + 18, y, style), label(x + 24, y + 4.5, words, {style: 'fill: var(--ink)'}))
  }
  group.append(sunMark(left, toY(sunLatitude)))
  return group
}

class SunAngle extends HTMLElement {
  connectedCallback() {
    if (this.drawing) return
    this.drawing = draw('svg', {role: 'img'})
    // (the yearly mean only depends on the tilt, so it is kept while the time changes)
    const update = () => this.redraw()
    const updateYear = () => { this.year = LATITUDES.map(latitude => yearlyMean(latitude, this.tilt.value)); update() }
    this.tilt = slider({label: 'Axial tilt', min: 0, max: 90, step: 0.5, value: AXIAL_TILT, show: tilt => `${tilt}°`, change: updateYear})
    // (starting at midsummer, when the tilt shows most: at the equinox it makes no difference to the day)
    this.week = slider({label: 'Time of year in the north', min: 0, max: WEEKS, step: 1, value: 13, show: week => timeInWords(week), change: update})
    const {figure, say} = frame(this.drawing, [this.tilt.element, this.week.element])
    this.say = say
    // one slider under the other: the time in words needs the whole width, and on a
    // narrow screen a line of its own, so that the slider stays still as the words change
    figure.prepend(make('style', {}, `
      sun-angle .controls { grid-template-columns: 1fr; }
      @media (max-width: 25rem) { sun-angle .slider:last-child { grid-template-columns: 1fr; } }`))
    place(this, figure)
    updateYear()
    // drawn at its real size, so the words are as large on a phone as on a wide screen
    new ResizeObserver(() => { if (this.drawing.clientWidth !== this.drawnWidth) this.redraw() }).observe(this.drawing)
  }

  redraw() {
    const width = this.drawnWidth = this.drawing.clientWidth
    if (!width) return
    const sunLatitude = declination(this.tilt.value, this.week.value / WEEKS)
    const today = LATITUDES.map(latitude => dailyMean(latitude, sunLatitude))
    const margin = 30         // for the letters at the poles
    let height
    if (width >= 480) {
      // side by side: the chart is as high as the globe, so their poles and equators line up
      const radius = Math.min(110, width * 0.18)
      height = 2 * radius + margin + 44
      const chartLeft = 86 + 2 * radius + 88
      this.drawing.replaceChildren(globe(86 + radius, margin + radius, radius, sunLatitude),
                                   chart(chartLeft, margin, width - chartLeft - 4, 2 * radius, sunLatitude, today, this.year))
    } else {
      const radius = 70
      const chartTop = 2 * radius + 2 * margin + 14
      height = chartTop + 200 + 44
      this.drawing.replaceChildren(globe(width / 2 + 30, margin + radius, radius, sunLatitude),
                                   chart(58, chartTop, width - 62, 200, sunLatitude, today, this.year))
    }
    this.drawing.setAttribute('viewBox', `0 0 ${width} ${height}`)
    this.drawing.setAttribute('aria-label', `A globe lit from the left, its axis leaning ${Math.abs(sunLatitude).toFixed(1)}° `
      + `${sunLatitude < 0 ? 'away from' : 'towards'} the sun at the North Pole, and a chart of the sunlight at each latitude, `
      + `on this day and as a yearly mean. On this day: ${Math.round(today[180])} W/m² at the North Pole, `
      + `${Math.round(today[90])} at the equator, ${Math.round(today[0])} at the South Pole. `
      + `Yearly mean: ${Math.round(this.year[90])} at the equator, ${Math.round(this.year[0])} at the poles.`)
    this.say(describe(this.tilt.value, this.week.value, today, this.year))
  }
}

customElements.define('sun-angle', SunAngle)
