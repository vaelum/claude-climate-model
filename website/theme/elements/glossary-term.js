// <glossary-term>: a link to the glossary that shows the term's meaning in place.
//
// The page builder (docs_sections.py) puts it around each link to docs/GLOSSARY.md, and
// adds the glossary's text for the term to the page in <template id="term-...">.
// A click, a tap, Enter or the space bar opens the meaning. It is the browser's own
// 'popover', which closes on Escape or a click elsewhere, and is never cut off by the
// table or box the word is in. Opening the link in a new tab still works, and without
// JavaScript it is a plain link.
import { make } from './parts.js'

let count = 0

class GlossaryTerm extends HTMLElement {
  connectedCallback() {
    const meaning = document.getElementById(`term-${this.getAttribute('term')}`)
    const link = this.querySelector('a')
    if (!meaning || !link || this.card) return
    this.card = make('span', {class: 'meaning', id: `meaning-${++count}`, popover: 'auto'})
    this.card.append(meaning.content.cloneNode(true),
                     make('p', {}, make('a', {href: link.getAttribute('href')}, 'In the glossary')))
    this.append(this.card)
    link.setAttribute('role', 'button')
    link.setAttribute('aria-controls', this.card.id)
    link.setAttribute('aria-expanded', 'false')
    this.card.addEventListener('toggle', event => link.setAttribute('aria-expanded', event.newState === 'open'))

    // (pressing the mouse on the word already closes an open meaning, as a click
    // elsewhere does; remembering that it was open keeps the click from opening it again)
    let wasOpen = false
    link.addEventListener('pointerdown', () => { wasOpen = this.card.matches(':popover-open') })
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey) return
      event.preventDefault()
      if (this.card.matches(':popover-open')) this.card.hidePopover()
      else if (!wasOpen) this.show(link)
      wasOpen = false
    })
    link.addEventListener('keydown', event => {
      if (event.key !== ' ') return
      event.preventDefault()
      link.click()
    })
  }

  // opens the meaning under the word (above it if there is no room), inside the edges of the text
  show(link) {
    this.card.showPopover()
    const word = link.getClientRects()[0]
    const text = this.closest('main').getBoundingClientRect()
    const left = Math.max(text.left, Math.min(word.left, text.right - this.card.offsetWidth))
    this.card.style.left = `${left + scrollX}px`
    const height = this.card.offsetHeight
    const fitsBelow = word.bottom + 6 + height <= innerHeight || word.top < height + 6
    this.card.style.top = `${(fitsBelow ? word.bottom + 6 : word.top - 6 - height) + scrollY}px`
  }
}

customElements.define('glossary-term', GlossaryTerm)
