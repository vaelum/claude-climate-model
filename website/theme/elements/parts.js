// What the interactive elements share: sliders, drawings and the frame around them.
// An element wraps around text from the documentation. It adds a figure and leaves
// the text as it is, so without JavaScript only the figure is missing.

const SVG = 'http://www.w3.org/2000/svg'

// an HTML element: make('p', {class: 'caption'}, 'Some text', another)
export function make(tag, attributes = {}, ...children) {
  return fill(document.createElement(tag), attributes, children)
}

// the same for the parts of a drawing: draw('circle', {cx: 5, cy: 5, r: 2})
export function draw(tag, attributes = {}, ...children) {
  return fill(document.createElementNS(SVG, tag), attributes, children)
}

function fill(element, attributes, children) {
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value)
  element.append(...children)
  return element
}

// A slider with its label and its value in words. show(value) gives those words;
// change(value) is called whenever it moves. It is the browser's own slider, so it
// works with the mouse, the arrow keys, touch and a screen reader.
//   slider({label: 'Layers', min: 5, max: 40, step: 1, value: 20, show: n => `${n} layers`, change: redraw})
// Returns {element, value (read it at any time), set(value)}
export function slider({label, min, max, step, value, show = String, change}) {
  const input = make('input', {type: 'range', min, max, step, value})
  const output = make('output')
  const update = () => {
    output.textContent = show(input.valueAsNumber)
    input.setAttribute('aria-valuetext', output.textContent)
  }
  input.addEventListener('input', () => { update(); change(input.valueAsNumber) })
  update()
  return {
    element: make('label', {class: 'slider'}, make('span', {}, label), output, input),
    get value() { return input.valueAsNumber },
    set(number) { input.value = number; update(); change(input.valueAsNumber) },
  }
}

// The figure an element shows: the drawing, the controls under it, and a sentence that
// says what can be seen now (read out when it changes). Put the result in the page
// yourself, usually after the heading: place(this, figure)
//   const {figure, say} = frame(drawing, [one.element, two.element])
export function frame(drawing, controls) {
  const words = make('figcaption', {'aria-live': 'polite'})
  const figure = make('figure', {class: 'interactive'}, drawing, make('div', {class: 'controls'}, ...controls), words)
  let timer
  // (the sentence waits until the slider rests, so a screen reader isn't flooded)
  const say = text => {
    clearTimeout(timer)
    if (!words.textContent) words.textContent = text
    else timer = setTimeout(() => { words.textContent = text }, 250)
  }
  return {figure, say}
}

// puts the figure into the text an element wraps: after its first paragraph
export function place(element, figure) {
  const paragraph = element.querySelector('section.from-docs > p:not(.source)')
  if (paragraph) paragraph.after(figure)
  else element.append(figure)
}
