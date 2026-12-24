// Loads each interactive element a page uses, and no other.
// To add one: write <name>.js here, and add its name to this list.
const names = ['glossary-term', 'sigma-layers', 'sun-angle', 'pixel-globe']

for (const name of names) {
  if (document.querySelector(name)) import(`./${name}.js`)
}
