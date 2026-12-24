// Shows the pages of the bundle (see bundle.py) one at a time, and searches them.
(() => {
  const pages = [...document.querySelectorAll('.bundled')]
  const results = document.getElementById('mkdocs-search-results')
  const SEARCH = '#search:'           // the address of a search is #search:its words
  const MOST_RESULTS = 40
  let saving

  // shows the page the address names, at the heading it names
  function show() {
    clearTimeout(saving)
    const searching = location.hash.startsWith(SEARCH)
    const name = decodeURIComponent(location.hash.slice(1))
    const target = document.getElementById(searching ? 'search' : name) || pages[0]
    const page = target.closest('.bundled') || pages[0]
    for (const other of pages) other.classList.toggle('shown', other === page)
    document.title = new DOMParser().parseFromString(page.dataset.title, 'text/html').body.textContent
    if (searching) search(name.slice(SEARCH.length - 1), page)
    // (going back returns to the place on the page, which was kept with the address)
    if (history.state?.y !== undefined) scrollTo(0, history.state.y)
    else if (target === page) scrollTo(0, 0)
    else target.scrollIntoView()
  }

  history.scrollRestoration = 'manual'
  addEventListener('hashchange', show)
  addEventListener('scroll', () => {
    clearTimeout(saving)
    saving = setTimeout(() => history.replaceState({y: scrollY}, ''), 150)
  })

  // ---- the search: the sections that have all the words, best first ----

  let index
  function search(query, page) {
    index ??= JSON.parse(document.getElementById('search-index').textContent)
      .map(entry => ({...entry, words: `${entry.title}\n${entry.text}`.toLowerCase()}))
    for (const input of page.querySelectorAll('input[type=search]')) input.value = query
    const words = query.toLowerCase().split(/\s+/).filter(Boolean)
    const found = words.length ? index.filter(entry => words.every(word => entry.words.includes(word))) : []
    const score = entry => words.reduce((sum, word) => sum + Math.min(5, entry.words.split(word).length - 1)
      + (entry.title.toLowerCase().includes(word) ? 20 : 0), 0) - (entry.link.startsWith('#documents') ? 3 : 0)
    // (a page and the document it shows have the same text: only the better placed is listed)
    const seen = new Set()
    const places = found.map(entry => [score(entry), entry]).sort((one, two) => two[0] - one[0])
      .filter(([, entry]) => !seen.has(entry.words) && seen.add(entry.words))
    const best = places.slice(0, MOST_RESULTS)

    const count = document.createElement('p')
    count.textContent = !best.length ? 'Nothing found.'
      : places.length > best.length ? `The best ${best.length} of ${places.length} places:`
      : `Found in ${best.length} ${best.length === 1 ? 'place' : 'places'}:`
    results.replaceChildren(count, ...best.map(([, entry]) => result(entry, words[0])))
  }

  function result(entry, word) {
    const article = document.createElement('article')
    const heading = article.appendChild(document.createElement('h3'))
    const link = heading.appendChild(document.createElement('a'))
    link.href = entry.link
    link.textContent = entry.title
    const start = Math.max(0, entry.text.toLowerCase().indexOf(word) - 80)
    const words = entry.text.slice(start, start + 240)
    article.appendChild(document.createElement('p')).textContent =
      (start ? '… ' + words.replace(/^\S*\s/, '') : words) + (start + 240 < entry.text.length ? ' …' : '')
    return article
  }

  addEventListener('submit', event => {
    event.preventDefault()
    const query = event.target.querySelector('input[type=search]').value.trim()
    location.hash = SEARCH + encodeURIComponent(query)
  })

  show()
})()
