// <sigma-layers>: a slice through the air over a mountain, cut into the model's layers.
//
// Sigma is the pressure as a fraction of the pressure at the ground, so the layers follow
// the ground. The drawing turns sigma into height in the way the model does.
import { make, draw, slider, frame, place } from './parts.js'

// from model/claude_constants.py
const GRAVITY = 9.81                 // m s^-2
const GAS_CONSTANT = 287             // SPEC_GAS_CONST, for dry air: J kg^-1 K^-1

// The air in the drawing: the standard atmosphere, as in model/check_model.py's test of
// air at rest over mountains. (The model starts simpler, at 273 K everywhere. Layers are
// as thick as their air is warm, so then they would be equally thick over the mountain.)
const SEA_LEVEL_TEMP = 288           // K
const COOLING = 0.0065               // K colder with each metre up...
const COLDEST = 216.65               // ...until this temperature, about 11 km up
const EXPONENT = GAS_CONSTANT * COOLING / GRAVITY

const DRAWING_TOP = 20000            // m: the highest layer has no top, so stop somewhere
const PIXELS_HIGH = 380
const MARGIN = {left: 30, right: 58, top: 24, bottom: 10}
const TEXT_SIZE = 12

// The heights (m) of the interfaces between the layers over ground at groundHeight, from
// the ground up. The highest layer's top is left out: there sigma is 0, infinitely high.
export function interfaceHeights(layerCount, groundHeight) {
  // the pressure at this ground, as a fraction of the pressure at sea level
  const groundPressure = (1 - COOLING * groundHeight / SEA_LEVEL_TEMP) ** (1 / EXPONENT)
  const heights = [groundHeight]
  for (let layer = 0; layer < layerCount - 1; layer++) {
    // evenly spaced in sigma: model/grid.py, level_interfaces
    const below = 1 - layer / layerCount
    const above = 1 - (layer + 1) / layerCount
    const logRatio = Math.log(below / above)
    // the middle of the layer, where its temperature is held: model/grid.py, vertical_grid
    const alpha = 1 - above / (below - above) * logRatio
    const middle = below * Math.exp(-alpha)
    const temperature = Math.max(COLDEST, SEA_LEVEL_TEMP * (middle * groundPressure) ** EXPONENT)
    // hydrostatic balance: model/dynamics.py, update_geopotential (divided by gravity)
    heights.push(heights[layer] + GAS_CONSTANT * temperature * logRatio / GRAVITY)
  }
  return heights
}

// the ground's height, with the mountain in the middle; across runs from 0 to 1
const groundAt = (across, summit) => summit * Math.exp(-(((across - 0.5) / 0.15) ** 2))

const metres = height => `${Math.round(height)} m`
const kilometres = height => `${(height / 1000).toFixed(1)} km`

class SigmaLayers extends HTMLElement {
  connectedCallback() {
    if (this.drawing) return
    this.drawing = draw('svg', {role: 'img', height: PIXELS_HIGH})
    const redraw = () => this.redraw()
    this.layers = slider({label: 'Number of layers', min: 5, max: 40, step: 1, value: 20, change: redraw})
    this.mountain = slider({label: 'Height of the mountain', min: 0, max: 5, step: 0.1, value: 3,
                            show: height => `${height.toFixed(1)} km`, change: redraw})
    const {figure, say} = frame(this.drawing, [this.layers.element, this.mountain.element])
    this.say = say
    figure.append(make('p', {style: 'margin: .6rem 0 0; font-size: .85rem; color: var(--quiet)'},
      'Drawn for typical air: 15 °C at sea level, and 6.5 °C colder with each kilometre up to about 11 km. '
      + 'In metres, the layers over a mountain are only a little thinner. But the air is thinner there too, '
      + 'so they hold much less of it.'))
    place(this, figure)
    // (drawn at its real width, so the text keeps its size on a narrow screen)
    new ResizeObserver(redraw).observe(this.drawing)
  }

  redraw() {
    const width = this.drawing.clientWidth
    if (!width) return
    const layerCount = this.layers.value
    const summit = this.mountain.value * 1000
    const right = width - MARGIN.right
    const bottom = PIXELS_HIGH - MARGIN.bottom
    const toX = across => MARGIN.left + across * (right - MARGIN.left)
    const toY = height => bottom - height / DRAWING_TOP * (bottom - MARGIN.top)
    const text = (x, y, words, more = {}) => draw('text', {x, y, 'font-size': TEXT_SIZE, ...more}, words)

    // the interfaces' heights in columns of air from left to right
    const columns = Array.from({length: 101}, (_, index) => {
      const across = index / 100
      return {x: toX(across), heights: interfaceHeights(layerCount, groundAt(across, summit))}
    })
    const line = number => columns.map(({x, heights}) => `${x.toFixed(1)},${toY(heights[number]).toFixed(1)}`)
    const area = (lower, upper) => `M${lower.join('L')}L${upper.reverse().join('L')}Z`

    // the numbers over flat land and over the summit, and the layers with their top in the drawing
    const flat = interfaceHeights(layerCount, 0)
    const overSummit = interfaceHeights(layerCount, summit)
    const shown = flat.filter(height => height <= DRAWING_TOP).length - 1
    const thicknessFlat = metres(flat[1])
    const thicknessSummit = metres(overSummit[1] - overSummit[0])

    // over the mountain the highest lines can leave the drawing, so cut them off at its top
    const air = draw('g', {'clip-path': 'url(#sigma-layers-air)'})
    for (let layer = 0; layer < shown; layer++) {
      const fill = layer === 0 ? 'var(--accent)' : 'var(--cool-soft)'
      const strength = layer === 0 ? 0.55 : layer % 2 ? 0.3 : 0.8
      air.append(draw('path', {d: area(line(layer), line(layer + 1)), fill, 'fill-opacity': strength}))
    }
    for (let number = 1; number <= shown; number++) {
      air.append(draw('path', {d: `M${line(number).join('L')}`, fill: 'none', stroke: 'var(--cool)'}))
    }
    const seaLevel = [`${toX(0)},${bottom + MARGIN.bottom}`, `${right},${bottom + MARGIN.bottom}`]
    const ground = draw('path', {d: area(line(0), seaLevel), fill: 'var(--land)'})

    // the height on the left, and sigma on the right for a few of the interfaces
    const scales = draw('g', {}, text(0, TEXT_SIZE, 'Height, km'),
                        text(width, TEXT_SIZE, 'Sigma, σ', {'text-anchor': 'end'}))
    for (let height = 0; height <= DRAWING_TOP; height += 5000) {
      scales.append(text(MARGIN.left - 9, toY(height) + 4, height / 1000, {'text-anchor': 'end'}),
                    draw('path', {d: `M${MARGIN.left - 5},${toY(height)}h5`, stroke: 'var(--quiet)'}))
    }
    const labelled = new Set([0, 0.25, 0.5, 0.75].map(share => Math.round(share * layerCount)).concat(shown))
    for (const number of labelled) {
      if (number > shown) continue
      const sigma = Number((1 - number / layerCount).toFixed(3))
      scales.append(draw('path', {d: `M${right},${toY(flat[number])}h5`, stroke: 'var(--quiet)'}),
                    text(right + 9, toY(flat[number]) + 4, sigma))
    }

    // the lowest layer's thickness, written over it (with an edge, to be readable on the lines)
    const readable = {'text-anchor': 'middle', 'font-weight': 600, 'paint-order': 'stroke', stroke: 'var(--raised)',
                      'stroke-width': 5, 'stroke-linejoin': 'round', style: 'fill: var(--ink)'}
    const labels = draw('g', {}, text(toX(0.13), toY(flat[1]) - 7, thicknessFlat, readable))
    if (summit) labels.append(text(toX(0.5), toY(overSummit[1]) - 7, thicknessSummit, readable))

    const clip = draw('clipPath', {id: 'sigma-layers-air'},
      draw('rect', {x: toX(0), y: MARGIN.top, width: right - toX(0), height: PIXELS_HIGH}))
    this.drawing.setAttribute('viewBox', `0 0 ${width} ${PIXELS_HIGH}`)
    this.drawing.setAttribute('aria-label', `A slice through the lowest ${DRAWING_TOP / 1000} km of the air, cut into `
      + `layers that are thin near the ground and thicker higher up${summit ? ', and that rise over a mountain' : ''}.`)
    this.drawing.replaceChildren(clip, air, ground, scales, labels)

    const above = layerCount - shown
    this.say(`The lowest of the ${layerCount} layers is ${thicknessFlat} thick`
      + (summit ? ` over flat land and ${thicknessSummit} over the summit` : '')
      + `, while the highest one drawn is ${kilometres(flat[shown] - flat[shown - 1])} thick, with its top at `
      + `${kilometres(flat[shown])}${summit ? ' over flat land' : ''}; the air above it is `
      + (above === 1 ? 'the last layer, which has no top.' : `${above} more layers, and the last has no top.`))
  }
}

customElements.define('sigma-layers', SigmaLayers)
